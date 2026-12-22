"""Field Guide: para cada Digimon que falta, o jeito mais fácil de conseguir.

Entrada: o que o jogador já tem (lido do save no navegador, `games/cyber_sleuth_ce/save.py` explica o formato).
Saída, por Digimon que falta, a primeira opção que vale:
  convert  scan de 100% ou mais: digiconverter já;
  path     dá para chegar digievoluindo/devolvendo a partir de um Digimon que ele tem (caminho mais barato em EXP);
  hm       só existe depois do Hacker's Memory (se ele não marcou que já completou);
  special  só por DNA ou item, sem caminho pelos Digimon que ele tem;
  scan     nada acima: precisa achar e scanear (mostra o % atual).

O caminho é uma estimativa (Dijkstra a partir de todos os Digimon dele, começando no nível 1): conta a EXP para
chegar ao nível e aos stats de cada digievolução e ignora ABI e CAM, que só aparecem como requisito. O caminho
exato sai do otimizador, com o Digimon de origem e o alvo (o site manda para lá).
As 5 Agumon de DLC (mesmo nome da Agumon normal) ficam de fora da contagem.
"""
from __future__ import annotations

import heapq
from functools import lru_cache

from digimon_optimizer.core.models import Species
from digimon_optimizer.core.rules import STATS
from digimon_optimizer.games import load_game, load_rules

STEP_COST = 1000  # mesmo custo por troca do otimizador: entre caminhos de EXP parecida, o mais curto


def _evolution_level(rules, sp, tgt):
    """Menor nível em que sp digievolui para tgt só upando; (nível, precisa de treino). Mesma regra da busca."""
    req = tgt.requirements
    lvl = max(1, req.get("level", 1))
    cap = rules.level_cap
    if lvl > cap:
        return None
    for L in range(lvl, cap + 1):
        st = rules.stats_at(sp, L)
        if all(st[s] >= req.get(s, 0) for s in STATS):
            return L, False
    return lvl, True


@lru_cache(maxsize=4)
def _graph(game: str, hackers_memory: bool):
    """Arestas (destino, custo em EXP, nível, treino, evolui?) por espécie. Só depende do jogo e da trava."""
    rules = load_rules(game, () if hackers_memory else ("hackers_memory",))
    d = rules.data
    ok_kinds = {"mode"} | ({"hm", "item"} if hackers_memory else set())
    edges: dict[str, list[tuple]] = {}
    for sid, sp in d.species.items():
        out = []
        for t in sp.evolves_to:
            tgt = d.species[t]
            if tgt.special_requirement:
                kinds = {k["kind"] for k in d.special.get(t, ())}
                if not kinds or not kinds <= ok_kinds:
                    continue
            ev = _evolution_level(rules, sp, tgt)
            if ev is None:
                continue
            out.append((t, d.exp_to_level(sp, ev[0]) + STEP_COST, ev[0], ev[1], True))
        for t in sp.evolves_from:  # devolver não pede nada e volta ao nível 1
            out.append((t, STEP_COST, 1, False, False))
        edges[sid] = out
    return rules, edges


def _paths(game: str, owned: set[str], hackers_memory: bool):
    rules, edges = _graph(game, hackers_memory)
    dist: dict[str, int] = {}
    prev: dict[str, tuple] = {}
    heap = [(0, s) for s in owned if s in edges]
    for _, s in heap:
        dist[s] = 0
    heapq.heapify(heap)
    while heap:
        c, s = heapq.heappop(heap)
        if c > dist[s]:
            continue
        for t, w, lvl, train, evolve in edges[s]:
            nc = c + w
            if nc < dist.get(t, 1 << 62):
                dist[t] = nc
                prev[t] = (s, lvl, train, evolve)
                heapq.heappush(heap, (nc, t))
    return rules, dist, prev


def _entries(d) -> list[dict]:
    """Entradas do Field Guide na ordem do jogo. Sem tabela do jogo: as espécies, uma por nome (as 5 Agumon
    de DLC têm o nome da Agumon normal e não contam como espécies novas)."""
    if d.field_guide:
        return d.field_guide
    first: dict[str, Species] = {}
    for s in d.species.values():
        first.setdefault(s.name, s)
    return [{"no": i, "id": s.id, "name": s.name, "stage": s.stage} for i, s in enumerate(first.values(), 1)]


def plan(game: str, obtained: set[str], scan: dict[str, int], owned: set[str], hackers_memory: bool = False,
         seen: set[str] | None = None) -> dict:
    d = load_game(game)
    rules, dist, prev = _paths(game, owned, hackers_memory)
    hm_ids = set(d.locks.get("hackers_memory", ()))
    entries = _entries(d)
    names = {e["id"]: e["name"] for e in entries} | {sid: s.name for sid, s in d.species.items()}
    missing = {e["id"] for e in entries if e["id"] not in obtained}
    items = []
    for e in entries:
        sid = e["id"]
        if sid not in missing:
            continue
        sp = d.species.get(sid)
        item: dict = {"id": sid, "name": e["name"], "stage": e["stage"], "scan": scan.get(sid, 0)}
        if scan.get(sid, 0) >= 100:
            item["how"] = "convert"
        elif sp is not None and sp.stage == "armor":
            # Armor: Digi-Egg (não é gasto) + um dos Digimon de origem (que ele tem, ou o mais barato de alcançar).
            # Vem antes de "path" porque o ovo existe nos dois jogos, e a trava de item do grafo é a dos Espíritos.
            it = next(k for k in d.special.get(sid, ()) if k["kind"] == "item")
            srcs = sorted(sp.evolves_from, key=lambda f: (f not in owned, dist.get(f, 1 << 62)))
            where = {w["game"]: {"pt": w["pt"], "en": w["en"]} for w in it["where"]}
            item.update(how="armor", egg=it["item"], req=dict(sp.requirements),
                        where={"cs": where["Cyber Sleuth"], "hm": where["Hacker's Memory"]},
                        sources=[{"id": f, "owned": f in owned, "reach": f in dist} for f in srcs])
        elif sid in dist:
            steps = []
            cur = sid
            while cur in prev:
                s, lvl, train, evolve = prev[cur]
                steps.append({"from": s, "to": cur, "level": lvl, "training": train, "evolve": evolve})
                cur = s
            steps.reverse()
            req = {"abi": 0, "cam": 0}
            for st in steps:
                if st["evolve"]:
                    r = d.species[st["to"]].requirements
                    req = {k: max(req[k], r.get(k, 0)) for k in req}
            item.update(how="path", origin=cur, steps=steps, exp=max(0, dist[sid] - STEP_COST * len(steps)),
                        training=any(st["training"] for st in steps), abi=req["abi"], cam=req["cam"],
                        also=[st["to"] for st in steps[:-1] if st["to"] in missing])
        elif sid in hm_ids and not hackers_memory:
            item["how"] = "hm"
        elif sp is not None and sp.special_requirement:
            item.update(how="special", special=d.special.get(sid, []))
        else:
            item["how"] = "scan"
        items.append(item)
    order = {"convert": 0, "path": 1, "armor": 2, "special": 3, "hm": 4, "scan": 5}
    items.sort(key=lambda x: (order[x["how"]], x.get("exp", 0), -x["scan"]))
    seen = seen or set()
    return {
        "total": len(entries),
        "obtained": len(entries) - len(missing),
        "missing": items,
        "names": names,
        # todas as entradas, na ordem do Field Guide do jogo, para a coleção
        "species": [
            {**e, "attribute": d.species[e["id"]].attribute if e["id"] in d.species else "",
             "type": d.species[e["id"]].type if e["id"] in d.species else "",
             "seen": e["id"] in seen or e["id"] in obtained}
            for e in entries],
    }
