"""A* sobre o grafo de digievoluções, com custo = EXP total gasta.

Estado: (espécie, ABI, bônus de nível máximo acumulado, skills-alvo já aprendidas).
Toda troca de espécie volta o Digimon para o nível 1, então cada passo é:
"upar a espécie atual até o nível L" (custa a EXP da curva da espécie) e depois
digievoluir ou devolver. Independe de jogo: as mecânicas vêm de GameRules.
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field, replace

from digimon_optimizer.core.models import Species
from digimon_optimizer.core.rules import STATS, GameRules


@dataclass
class Query:
    target: str  # id da espécie alvo
    target_abi: int = 0
    skills: tuple[str, ...] = ()  # ids das skills desejadas
    cam_max: int = 100  # CAM máximo aceito nas digievoluções
    start: tuple[str, ...] = ()  # ids das espécies iniciais (vazio = todos os Baby)
    start_abi: int = 0
    allow_special: bool = False  # aceita toda evolução especial (item, DNA, Mode Change, Hacker's Memory)
    # aceita só as evoluções especiais destes tipos (os "kind" de GameData.special: item, dna, mode, hm).
    # Uma espécie com mais de um tipo precisa de todos liberados.
    special_kinds: frozenset[str] = frozenset()
    # Evita digievoluções que pedem treino no DigiFarm (stat que nem no nível máximo chega no exigido).
    # training_ok: stats cujo treino já está nos planos (ex.: a build vai treinar INT de qualquer jeito);
    # déficit só nesses stats continua aceito. Sem avoid_training, todo treino é aceito.
    avoid_training: bool = False
    training_ok: frozenset[str] = frozenset()
    # custo extra, em EXP, para cada digievolução/devolução. Evita caminhos com centenas de trocas
    # que economizam pouca EXP (ex.: farm de ABI Baby <-> In-Training). 0 = só EXP.
    step_cost: int = 0
    # A* ponderado: f = g + weight * h. 1.0 = ótimo garantido; 1.1 = no máximo 10% acima do ótimo,
    # bem mais rápido.
    weight: float = 1.0
    # Se > 0, minimiza o número de batalhas (cada uma dá essa EXP) e só depois a EXP.
    # Modela o late game: upar o máximo que uma batalha dá e já trocar. Só no motor Rust.
    exp_per_battle: int = 0
    # O alvo vai ser upado até o nível máximo de qualquer jeito: a EXP de upar o alvo no final
    # não conta, e as skills que ele aprende até o nível máximo saem de graça.
    free_target_leveling: bool = True
    max_expansions: int = 5_000_000


@dataclass
class Step:
    species: str
    level: int  # nível a atingir antes de trocar
    exp: int
    learned: list[str]
    action: str  # "evolve", "devolve" ou "finish"
    to: str | None
    abi_after: int
    max_level_after: int | None
    cam_required: int = 0
    training: dict[str, int] = field(default_factory=dict)  # stat -> déficit que precisa de treino


@dataclass
class Result:
    total_exp: int
    steps: list[Step]
    cam_used: int  # maior CAM exigido no caminho
    cam_limit: int  # limite efetivo (sobe se o pedido for impossível)
    expansions: int
    warnings: list[str] = field(default_factory=list)
    transformations: int = 0  # número de digievoluções + devoluções
    total_cost: int = 0  # EXP + step_cost * trocas (o que o A* minimiza)
    timing_ms: dict = field(default_factory=dict)
    battles: int | None = None  # batalhas estimadas, quando exp_per_battle > 0


def game_cache(rules, name: str) -> dict:
    """Cache de coisas que só dependem do jogo (não da consulta), guardado nos dados do jogo,
    que são carregados uma vez só: o servidor web reaproveita entre os pedidos."""
    return vars(rules.data).setdefault(f"_cache_{name}", {})


class Search:
    """Uma busca para um limite de CAM. `run()` é o A* em Python; `fast.run_rust()` usa os mesmos
    pré-cálculos (`prepare()`, `training_deficit()`) para montar o problema do motor Rust."""

    def __init__(self, rules: GameRules, q: Query, cam_limit: int):
        self.r = rules
        self.d = rules.data
        self.q = q
        self.cam_limit = cam_limit
        # stats que não podem ser cobertos com treino (vazio = todo treino é aceito)
        self.no_training = frozenset(STATS) - q.training_ok if q.avoid_training else frozenset()
        self.target = self.d.species[q.target]
        self.skill_bit = {s: 1 << i for i, s in enumerate(q.skills)}
        self.full = (1 << len(q.skills)) - 1
        # menor EXP possível para aprender cada skill (para a heurística)
        self.skill_floor: dict[str, int | None] = {}
        for s in q.skills:
            costs = [self.d.exp_to_level(sp, lv) for sp in self.d.species.values()
                     if (lv := sp.skills.get(s)) and self._reachable_species(sp)]
            self.skill_floor[s] = min(costs) if costs else None
        self.dist = self._distances_to_target()
        self._build_cover()
        self.relaxed: dict[tuple[str, int], int] | None = None  # calculado em run(), depois do prepare()
        # ABI acima do maior valor que ainda pode ser exigido não muda nada: corta o estado aí
        self.abi_ceiling = max([q.target_abi] + [sp.requirements.get("abi", 0) for sp in self.d.species.values()])

    def _distances_to_target(self) -> dict[str, int]:
        """Dijkstra reverso: EXP mínima de cada espécie até a alvo, ignorando ABI, CAM e nível máximo."""
        dist = {self.target.id: 0}
        heap = [(0, self.target.id)]
        while heap:
            c, t = heapq.heappop(heap)
            if c > dist.get(t, 1 << 60):
                continue
            tgt = self.d.species[t]
            # chegar em t digievoluindo de p: precisa upar p até o nível exigido
            for p in tgt.evolves_from:
                lvl = max(1, tgt.requirements.get("level", 1))
                nc = c + self.d.exp_to_level(self.d.species[p], lvl)
                if nc < dist.get(p, 1 << 60):
                    dist[p] = nc
                    heapq.heappush(heap, (nc, p))
            # chegar em t devolvendo de n: dá para fazer no nível 1, custo 0
            for n in tgt.evolves_to:
                if c < dist.get(n, 1 << 60):
                    dist[n] = c
                    heapq.heappush(heap, (c, n))
        return dist

    def _build_cover(self):
        """Heurística admissível: menor EXP para cobrir o que falta (skills + entrar na alvo).

        Cada item precisa ser conseguido upando alguma espécie até certo nível. Para cada
        subconjunto de itens, cover[subconjunto] é o custo mínimo de um conjunto de "grinds"
        (espécie, nível) que cobre todos. Como toda troca volta ao nível 1, grinds são
        independentes e somam: o valor nunca passa do custo real.
        """
        n = len(self.q.skills)
        self.enter_bit = 0 if self.target.evolves_to else 1 << n
        nbits = n + (1 if self.enter_bit else 0)
        # para cada espécie, o que ela cobre e a que nível
        offers = []
        for sp in self.d.species.values():
            if sp.id not in self.dist:
                continue
            items = []  # (nível, bit)
            for sk, bit in self.skill_bit.items():
                if sk in sp.skills:
                    items.append((sp.skills[sk], bit))
            if self.enter_bit and sp.id in self.target.evolves_from:
                items.append((max(1, self.target.requirements.get("level", 1)), self.enter_bit))
            if not items:
                continue
            curve = self.d.exp_curves[sp.exp_curve]
            # cada nível candidato cobre todos os itens até ele
            for L, _ in items:
                m = 0
                for L2, b in items:
                    if L2 <= L:
                        m |= b
                free = self.q.free_target_leveling and sp.id == self.target.id
                offers.append((m, 0 if free else curve[L - 1]))
        INF = 1 << 60
        size = 1 << nbits
        cover = [INF] * size
        cover[0] = 0
        for m in range(1, size):
            low = m & -m  # o item de menor índice precisa ser coberto por alguma oferta
            best = INF
            for om, c in offers:
                if om & low:
                    rest = cover[m & ~om]
                    if rest + c < best:
                        best = rest + c
            cover[m] = best
        self.cover = cover

        # Segundo limite: cada item, sozinho, custa no mínimo entrar numa espécie que o dá + upar lá.
        entry = self._entry_costs()
        self.item_floor = {}
        for sk, bit in self.skill_bit.items():
            vals = [entry[sp.id] + (0 if self.q.free_target_leveling and sp.id == self.target.id
                                    else self.d.exp_to_level(sp, sp.skills[sk]))
                    for sp in self.d.species.values() if sk in sp.skills and sp.id in entry and sp.id in self.dist]
            self.item_floor[bit] = min(vals) if vals else INF
        if self.enter_bit:
            self.item_floor[self.enter_bit] = entry.get(self.target.id, INF)

    def _relaxed_costs(self) -> dict[tuple[str, int], int]:
        """Heurística principal: custo exato do problema relaxado (sem ABI e sem nível máximo).

        Estado (espécie, skills aprendidas). Dijkstra de trás para frente a partir do objetivo.
        Como o problema real só tem restrições a mais, o valor nunca passa do custo real.
        """
        d, full = self.d, self.full
        step = self.q.step_cost
        INF = 1 << 60
        subsets: dict[int, list[int]] = {}

        def subs(m):  # todos os submasks de m
            r = subsets.get(m)
            if r is None:
                r, x = [], m
                while True:
                    r.append(x)
                    if x == 0:
                        break
                    x = (x - 1) & m
                subsets[m] = r
            return r

        # níveis relevantes por espécie: 1, níveis de skills-alvo e níveis exigidos pelas evoluções
        rel_levels = {}
        for sid, sp in d.species.items():
            lv = {1} | {sp.skills[k] for k in self.skill_bit if k in sp.skills}
            rel_levels[sid] = sorted(lv)
        dist: dict[tuple[str, int], int] = {}
        heap: list[tuple] = []
        tgt = self.target
        curve = self.exp[tgt.id]
        for m in range(full + 1):
            best = INF
            for L in [1] + rel_levels[tgt.id]:
                if m | self.mask_at[tgt.id][L] == full:
                    best = min(best, 0 if self.q.free_target_leveling else curve[L - 1])
            if best < INF:
                dist[(tgt.id, m)] = best
                heap.append((best, tgt.id, m))
        heapq.heapify(heap)
        while heap:
            c, t, m2 = heapq.heappop(heap)
            if c > dist.get((t, m2), INF):
                continue
            ts = d.species[t]
            # quem chega em t: quem digievolui para t (ts.evolves_from) ou quem devolve para t (ts.evolves_to)
            for sid, evo in [(p, True) for p in ts.evolves_from] + [(n, False) for n in ts.evolves_to]:
                if evo:
                    edge = next((e for e in self.evo_edges[sid] if e[0].id == t), None)
                    if edge is None:
                        continue
                    lmin = edge[1]
                else:
                    lmin = 1
                curve = self.exp[sid]
                levels = sorted({lmin} | {L for L in rel_levels[sid] if L > lmin})
                mask_at = self.mask_at[sid]
                for m in subs(m2):
                    for L in levels:
                        if m | mask_at[L] == m2:
                            nc = c + curve[L - 1] + step
                            if nc < dist.get((sid, m), INF):
                                dist[(sid, m)] = nc
                                heapq.heappush(heap, (nc, sid, m))
                            break  # níveis crescentes: o primeiro que serve é o mais barato
        return dist

    def _abi_costs(self) -> list[int]:
        """abi_cost[D] = custo mínimo para ganhar D de ABI, olhando só o ABI.

        Cada troca no nível L custa pelo menos EXP(L) + step_cost e dá no máximo o ganho daquela
        troca nesse nível. Mochila sem limite sobre esses "itens": nunca passa do custo real.
        """
        d, r, step = self.d, self.r, self.q.step_cost
        INF = 1 << 60
        top = max(1, self.q.target_abi)
        best_for_gain = [INF] * (top + 1)  # custo mínimo de uma troca que dá >= k de ABI
        for sp in d.species.values():
            if not (sp.evolves_to or sp.evolves_from):
                continue
            curve = d.exp_curves[sp.exp_curve]
            for t, evo in [(x, True) for x in sp.evolves_to] + [(x, False) for x in sp.evolves_from]:
                tgt = d.species[t]
                for L in range(1, r.level_cap + 1):
                    g = min(top, r.abi_gain(sp, tgt, L, evo))
                    c = curve[L - 1] + step
                    for k in range(1, g + 1):
                        if c < best_for_gain[k]:
                            best_for_gain[k] = c
        cost = [0] + [INF] * top
        for D in range(1, top + 1):
            cost[D] = min(best_for_gain[k] + cost[max(0, D - k)] for k in range(1, top + 1))
        return cost

    def _entry_costs(self) -> dict[str, int]:
        """EXP mínima para um Digimon (começando do nível 1 numa espécie inicial) estar na espécie X."""
        d = self.d
        starts = self.q.start or [s.id for s in d.species.values() if s.stage == d.stages[0]]
        cost = {s: 0 for s in starts}
        heap = [(0, s) for s in starts]
        while heap:
            c, sid = heapq.heappop(heap)
            if c > cost.get(sid, 1 << 60):
                continue
            sp = d.species[sid]
            for t in sp.evolves_to:
                tgt = d.species[t]
                nc = c + d.exp_to_level(sp, max(1, tgt.requirements.get("level", 1)))
                if nc < cost.get(t, 1 << 60):
                    cost[t] = nc
                    heapq.heappush(heap, (nc, t))
            for t in sp.evolves_from:
                if c < cost.get(t, 1 << 60):
                    cost[t] = c
                    heapq.heappush(heap, (c, t))
        return cost

    def _reachable_species(self, sp: Species) -> bool:
        return bool(sp.evolves_to or sp.evolves_from)

    def h(self, sid: str, mask: int) -> int:
        best = 0
        for s, bit in self.skill_bit.items():
            floor = self.skill_floor[s]
            if not mask & bit and floor is not None:
                best = max(best, floor)
        return max(best, self.dist.get(sid, 1 << 60))

    def learned_mask(self, sp: Species, level: int) -> int:
        m = 0
        for s, bit in self.skill_bit.items():
            lv = sp.skills.get(s)
            if lv is not None and lv <= level:
                m |= bit
        return m

    def evolution_level(self, sp: Species, tgt: Species, cap: int, no_training: frozenset[str] = frozenset()):
        """Menor nível em que sp pode digievoluir para tgt só upando.

        Retorna (nível, treino) onde treino é {} ou o déficit de stats que precisa de DigiFarm.
        Stats em `no_training` não podem ser treinados: o nível sobe até eles chegarem no exigido
        só upando (stats só crescem com o nível, então daí em diante continuam cobertos).
        None se impossível.
        """
        req = tgt.requirements
        lvl = max(1, req.get("level", 1))
        if lvl > cap:
            return None
        for L in range(lvl, cap + 1):
            st = self.r.stats_at(sp, L)
            if all(st[s] >= req.get(s, 0) for s in STATS):
                return L, {}
        # nem no nível máximo dá: digievolui no menor nível em que os stats que não podem ser
        # treinados já bastam e completa o resto com treino no DigiFarm
        for L in range(lvl, cap + 1):
            st = self.r.stats_at(sp, L)
            if all(st[s] >= req.get(s, 0) for s in no_training):
                return L, {s: req[s] - st[s] for s in STATS if req.get(s, 0) > st[s]}
        return None

    def _special_ok(self, sid: str) -> bool:
        """A evolução especial para `sid` está liberada pela consulta?"""
        if self.q.allow_special:
            return True
        kinds = {k["kind"] for k in self.r.data.special.get(sid, ())}
        return bool(kinds) and kinds <= self.q.special_kinds

    def _evolution_level_cached(self, sp: Species, tgt: Species):
        # só depende do jogo: guarda entre as buscas (o servidor web repete isso a cada pedido)
        cache = game_cache(self.r, "evolution_level")
        key = (sp.id, tgt.id, self.no_training)
        if key not in cache:
            cache[key] = self.evolution_level(sp, tgt, self.r.level_cap, self.no_training)
        return cache[key]

    def target_reachable(self) -> bool:
        """Teste barato antes da busca: dá para chegar no alvo pelo grafo de trocas, ignorando
        ABI e treino? Se nem assim, este limite de CAM é impossível e não vale montar a busca."""
        self.prepare()
        d = self.d
        starts = self.q.start or tuple(s.id for s in d.species.values() if s.stage == d.stages[0])
        seen = set(starts)
        stack = list(starts)
        while stack:
            sid = stack.pop()
            if sid == self.target.id:
                return True
            nxt = [e[0].id for e in self.evo_edges[sid]] + list(d.species[sid].evolves_from)
            for t in nxt:
                if t not in seen:
                    seen.add(t)
                    stack.append(t)
        return False

    def prepare(self):
        """Pré-calcula, por espécie, tudo que não depende do estado."""
        if getattr(self, "_prepared", False):
            return
        self._prepared = True
        d = self.d
        self.exp = {sid: d.exp_curves[sp.exp_curve] for sid, sp in d.species.items()}
        self.mask_at = {}
        for sid, sp in d.species.items():
            arr = [0] * (self.r.level_cap + 1)
            if any(k in sp.skills for k in self.skill_bit):
                for L in range(1, self.r.level_cap + 1):
                    arr[L] = self.learned_mask(sp, L)
            self.mask_at[sid] = arr
        self.skill_levels = {sid: sorted(set(sp.skills.values())) for sid, sp in d.species.items()}
        # arestas de evolução válidas: (destino, nível mínimo, precisa de treino?)
        self.evo_edges = {}
        for sid, sp in d.species.items():
            edges = []
            for t in sp.evolves_to:
                tgt = d.species[t]
                if tgt.cam_required > self.cam_limit:
                    continue
                if tgt.special_requirement and not self._special_ok(t):
                    continue
                ev = self._evolution_level_cached(sp, tgt)
                if ev is None:
                    continue
                cost = sum(self.r.training_cost(k, v) for k, v in ev[1].items())
                edges.append((tgt, ev[0], cost, tgt.requirements.get("abi", 0)))
            self.evo_edges[sid] = edges
        # o treino no DigiFarm também depende do ABI: o teto precisa cobrir o treino mais caro
        # (treinos que nem com ABI máximo dá para pagar ficam de fora: são impossíveis de qualquer jeito)
        top_points = self.r.training_points(self.r.abi_cap)
        max_train = max((e[2] for es in self.evo_edges.values() for e in es if e[2] <= top_points), default=0)
        abi_for_train = 0
        while abi_for_train < self.r.abi_cap and self.r.training_points(abi_for_train) < max_train:
            abi_for_train += 1
        self.abi_ceiling = min(self.r.abi_cap, max(self.abi_ceiling, abi_for_train))

    def run(self) -> Result | None:
        q, r, d = self.q, self.r, self.d
        self.prepare()
        starts = q.start or tuple(s.id for s in d.species.values() if s.stage == d.stages[0])
        counter = itertools.count()
        heap: list[tuple] = []
        pareto: dict[tuple[str, int], list[tuple[int, int, int]]] = {}
        parents = {}
        h_cache: dict[tuple, int] = {}
        INF = 1 << 60

        target_id = self.target.id
        cover = self.cover
        relaxed = self.relaxed = self._relaxed_costs()
        abi_cost = self._abi_costs()
        weight = q.weight
        target_abi = q.target_abi
        enter_bit = self.enter_bit

        def h(sid, mask):
            if sid == "__goal__":
                return 0
            key = (sid, mask)
            v = h_cache.get(key)
            if v is None:
                need = self.full & ~mask
                if sid != target_id:
                    need |= enter_bit
                v = max(cover[need], relaxed.get(key, INF))
                m = need
                while m:
                    low = m & -m
                    f = self.item_floor[low]
                    if f > v:
                        v = f
                    m &= m - 1
                h_cache[key] = v
            return v

        def push(g, sid, abi, extra, mask, parent, move):
            hv = h(sid, mask)
            if abi < target_abi and abi_cost[target_abi - abi] > hv:
                hv = abi_cost[target_abi - abi]
            if hv >= INF:
                return  # não chega no objetivo daqui
            key = (sid, mask)
            lst = pareto.get(key)
            if lst:
                for a, e, c in lst:
                    if a >= abi and e >= extra and c <= g:
                        return
                lst = [t for t in lst if not (abi >= t[0] and extra >= t[1] and g <= t[2])]
            else:
                lst = []
            lst.append((abi, extra, g))
            pareto[key] = lst
            node = next(counter)
            parents[node] = (parent, move)
            heapq.heappush(heap, (g + weight * hv, -g, node, sid, abi, extra, mask))

        for s0 in starts:
            push(0, s0, q.start_abi, 0, 0, None, None)

        target_id = self.target.id
        step = q.step_cost
        expansions = 0
        while heap:
            f, ng, node, sid, abi, extra, mask = heapq.heappop(heap)
            g = -ng
            if sid == "__goal__":
                return self._build(g, node, parents, expansions)
            if (abi, extra, g) not in pareto.get((sid, mask), ()):
                continue  # dominado depois de entrar na fila
            expansions += 1
            if expansions > q.max_expansions:
                return None
            sp = d.species[sid]
            cap = r.max_level(sp, extra)
            exp = self.exp[sid]
            mask_at = self.mask_at[sid]
            level_set = {1, cap}
            level_set.update(range(5, cap + 1, 5))
            level_set.update(L for L in self.skill_levels[sid] if L <= cap)
            levels = sorted(level_set)

            if sid == target_id and abi >= q.target_abi:
                for L in levels:
                    if mask | mask_at[L] == self.full:
                        fin = 0 if q.free_target_leveling else exp[L - 1]
                        push(g + fin, "__goal__", abi, 0, self.full, node, (sid, L, None, "finish"))
                        break

            for tgt, L0, train, abi_req in self.evo_edges[sid]:
                if abi_req > abi or L0 > cap:
                    continue
                if train and train > r.training_points(abi):
                    continue
                for L in levels:
                    if L < L0:
                        continue
                    gain = r.abi_gain(sp, tgt, L, True)
                    na = min(r.abi_cap, self.abi_ceiling, abi + gain)
                    ne = min(r.max_extra, extra + r.extra_max_level_gain(sp, tgt, L, True))
                    push(g + exp[L - 1] + step, tgt.id, na, ne, mask | mask_at[L], node, (sid, L, tgt.id, "evolve"))
                if L0 not in levels:
                    L = L0
                    gain = r.abi_gain(sp, tgt, L, True)
                    na = min(r.abi_cap, self.abi_ceiling, abi + gain)
                    ne = min(r.max_extra, extra + r.extra_max_level_gain(sp, tgt, L, True))
                    push(g + exp[L - 1] + step, tgt.id, na, ne, mask | mask_at[L], node, (sid, L, tgt.id, "evolve"))

            for t in sp.evolves_from:
                tgt = d.species[t]
                for L in levels:
                    gain = r.abi_gain(sp, tgt, L, False)
                    na = min(r.abi_cap, self.abi_ceiling, abi + gain)
                    ne = min(r.max_extra, extra + r.extra_max_level_gain(sp, tgt, L, False))
                    push(g + exp[L - 1] + step, t, na, ne, mask | mask_at[L], node, (sid, L, t, "devolve"))
        return None

    def training_deficit(self, sp: Species, tgt: Species, level: int) -> dict[str, int]:
        """Quanto falta em cada stat para sp digievoluir em tgt no nível `level` (só upando)."""
        st = self.r.stats_at(sp, level)
        return {s: tgt.requirements[s] - st[s] for s in STATS if tgt.requirements.get(s, 0) > st[s]}

    def _new_skills(self, old: int, new: int) -> list[str]:
        return [s for s, bit in self.skill_bit.items() if new & bit and not old & bit]

    def _build(self, g, node, parents, expansions) -> Result:
        moves = []
        while node is not None:
            parent, move = parents[node]
            if move:
                moves.append(move)
            node = parent
        moves.reverse()
        return self.build_result(moves, g, expansions)

    def build_result(self, moves, g, expansions) -> Result:
        """Monta os passos a partir de (espécie, nível, destino, ação)."""
        r, d = self.r, self.d
        steps = []
        abi, extra, mask = min(r.abi_cap, self.q.start_abi), 0, 0
        for sid, L, t, action in moves:
            sp = d.species[sid]
            new_mask = mask | self.mask_at[sid][L]
            learned = self._new_skills(mask, new_mask)
            mask = new_mask
            exp = d.exp_to_level(sp, L)
            if action == "finish":
                if self.q.free_target_leveling:
                    exp = 0
                steps.append(Step(sid, L, exp, learned, action, None, abi, r.max_level(sp, extra)))
                continue
            tgt = d.species[t]
            evo = action == "evolve"
            # o teto da busca só serve para podar estados; o ABI mostrado é o real (até o máximo do jogo)
            abi = min(r.abi_cap, abi + r.abi_gain(sp, tgt, L, evo))
            extra = min(r.max_extra, extra + r.extra_max_level_gain(sp, tgt, L, evo))
            training = self.training_deficit(sp, tgt, L) if evo else {}
            steps.append(Step(sid, L, exp, learned, action, t, abi, r.max_level(tgt, extra),
                              tgt.cam_required if evo else 0, training))
        cam_used = max((s.cam_required for s in steps), default=0)
        trans = sum(1 for s in steps if s.action != "finish")
        return Result(sum(s.exp for s in steps), steps, cam_used, self.cam_limit, expansions,
                      transformations=trans, total_cost=g)


def training_unlocks(rules: GameRules, q: Query) -> list[str]:
    """Sem caminho evitando treino: quais stats, liberados um de cada vez, já ligam o início ao alvo
    pelo grafo de trocas (teste barato, ignora ABI; a busca de verdade ainda pode não achar)."""
    if not q.avoid_training:
        return []
    return [s for s in STATS if s not in q.training_ok
            and Search(rules, replace(q, training_ok=q.training_ok | {s}), 100).target_reachable()]


def optimize(rules: GameRules, q: Query, engine: str = "auto") -> Result | None:
    """Roda o A*. Se for impossível com q.cam_max, sobe o limite para o menor CAM obrigatório."""
    warnings = []
    tgt = rules.data.species[q.target]
    for s in q.skills:
        if not any(s in sp.skills for sp in rules.data.species.values()):
            raise ValueError(f"Nenhum Digimon ensina a skill {rules.data.skills.get(s, s)}")
    if len(q.skills) + tgt.signature_skills > rules.max_learned_skills:
        raise ValueError(f"Mais de {rules.max_learned_skills} skills, contando as signatures")
    if len(q.skills) + tgt.signature_skills > rules.max_equipped_skills:
        warnings.append(f"{tgt.name} não consegue equipar todas: limite de {rules.max_equipped_skills} "
                        f"skills contando {tgt.signature_skills} signature(s)")
    cams = sorted({sp.cam_required for sp in rules.data.species.values()} | {q.cam_max})
    for limit in [c for c in cams if c >= q.cam_max]:
        search = Search(rules, q, limit)
        if not search.target_reachable():
            continue
        if engine in ("auto", "rust"):
            from digimon_optimizer.core.fast import find_binary, run_rust

            binary = find_binary()
            if binary:
                res = run_rust(search, binary)
            elif engine == "rust":
                raise RuntimeError("Binário dbo-search não encontrado: rode `cargo build --release` em search-rs/")
            else:
                res = search.run()
        else:
            if q.exp_per_battle:
                raise ValueError("exp_per_battle só funciona no motor Rust")
            res = search.run()
        if res:
            if limit > q.cam_max:
                warnings.append(f"Impossível com CAM até {q.cam_max}; o limite subiu para {limit}, o mínimo obrigatório")
            res.warnings = warnings + res.warnings
            return res
    return None
