"""Ponte para o núcleo em Rust (search-rs/).

O Python pré-calcula tudo que depende do jogo (ganho de ABI, bônus de nível máximo,
treino exigido e skills aprendidas por nível) e o binário Rust faz a busca.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from contextvars import ContextVar
from pathlib import Path

from digimon_optimizer.core.search import Result, Search, game_cache

ROOT = Path(__file__).resolve().parents[3]
# Modo batalhas: minimiza batalhas, depois trocas de espécie, depois EXP (ordem lexicográfica).
# Entre trocas e EXP entra ainda "menos espécies diferentes", que não cabe no custo (search-rs/src/simplify.rs).
BATTLE_WEIGHT = 10**12  # 1 batalha pesa mais que qualquer número de trocas
TRADE_WEIGHT = 10**7  # 1 troca pesa mais que qualquer diferença de EXP


# Prazo (time.monotonic()) da busca atual, definido pela web: as chamadas ao binário dividem o tempo que sobra.
# Sem prazo (None), roda sem limite (CLI, testes).
DEADLINE: ContextVar[float | None] = ContextVar("DEADLINE", default=None)


class SearchTimeout(RuntimeError):
    """A busca passou do prazo (o processo do Rust é encerrado)."""


def find_binary() -> str | None:
    env = os.environ.get("DBO_SEARCH_BIN")
    if env:
        return env
    for p in (ROOT / "search-rs/target/release/dbo-search", ROOT / "search-rs/target/release/dbo-search.exe"):
        if p.exists():
            return str(p)
    return shutil.which("dbo-search")


def build_problem(search: Search) -> tuple[dict, list[str]]:
    """Monta o JSON que vai pelo stdin para o dbo-search (struct Problem em search-rs/src/main.rs).

    Espécies viram índices; devolve também a lista de ids para traduzir a resposta. Contrato campo a
    campo em docs/busca.md: campo novo aqui precisa existir no Rust (ou ter #[serde(default)] lá).
    """
    search.prepare()
    r, d, q = search.r, search.d, search.q
    ids = list(d.species)
    index = {sid: i for i, sid in enumerate(ids)}
    cap = r.level_cap
    # os vetores por nível se repetem muito (poucas curvas de EXP, ganhos por par de estágios): cada um vai
    # uma vez só em `tables` e o resto guarda a posição
    tables: list = []
    positions: dict[tuple, int] = {}

    def table(values: tuple) -> int:
        i = positions.get(values)
        if i is None:
            i = positions[values] = len(tables)
            tables.append(values)
        return i

    exp_table = {}
    for name, curve in d.exp_curves.items():
        exp = [0, *curve[:cap]]
        if q.exp_per_battle:
            exp = [battles(e, q.exp_per_battle) * BATTLE_WEIGHT + e for e in exp]
        exp_table[name] = table(tuple(exp))

    def edge(sp, tgt, evo, min_level, abi_req):
        train, abi_gain, extra_gain = _edge_vectors(search, sp, tgt, evo, min_level)
        return [index[tgt.id], evo, min_level, abi_req, table(train), table(abi_gain), table(extra_gain)]

    species = []
    for sid in ids:
        sp = d.species[sid]
        edges = []
        for tgt, l0, _train, abi_req in search.evo_edges[sid]:
            edges.append(edge(sp, tgt, True, l0, abi_req))
        for t in sp.evolves_from:
            edges.append(edge(sp, d.species[t], False, 1, 0))
        species.append({
            "exp": exp_table[sp.exp_curve],
            "base_max": sp.max_level,
            "mask_at": table(tuple(search.mask_at[sid])),
            "skill_levels": sorted({sp.skills[k] for k in search.skill_bit if k in sp.skills}),
            "edges": edges,
        })
    starts = q.start or tuple(s.id for s in d.species.values() if s.stage == d.stages[0])
    problem = {
        "tables": tables,
        "species": species,
        "target": index[q.target],
        "full": search.full,
        "target_abi": q.target_abi,
        "abi_max": search.abi_ceiling,
        "max_extra": r.max_extra,
        "level_cap": cap,
        "free_target": q.free_target_leveling,
        "step_cost": q.step_cost + (TRADE_WEIGHT if q.exp_per_battle else 0),
        "weight": q.weight,
        "starts": [[index[s], min(q.start_abi, search.abi_ceiling)] for s in starts],
        "training_points": [r.training_points(a) for a in range(search.abi_ceiling + 1)],
        "max_expansions": q.max_expansions,
        # 1 = heurística exata sem nível máximo (o A* quase não expande estados)
        "abi_bucket": 1,
        # > 0 = entre os caminhos com o mínimo de batalhas e trocas, prefere menos espécies diferentes
        "battle_unit": BATTLE_WEIGHT if q.exp_per_battle else 0,
    }
    return problem, ids


def battles(exp: int, per_battle: int) -> int:
    return -(-exp // per_battle) if exp > 0 else 0


def _edge_vectors(search: Search, sp, tgt, evo: bool, min_level: int) -> tuple[tuple, tuple, tuple]:
    """Treino exigido, ganho de ABI e bônus de nível máximo por nível de uma aresta. Só dependem do jogo,
    então ficam guardados entre as buscas: montar tudo de novo a cada pedido custava mais que a própria busca."""
    r = search.r
    cache = game_cache(r, "rust_edges")
    key = (sp.id, tgt.id, evo, min_level)
    e = cache.get(key)
    if e is None:
        cap = r.level_cap
        train = [0] * (cap + 1)
        if evo:
            for L in range(min_level, cap + 1):
                deficit = search.training_deficit(sp, tgt, L)
                train[L] = sum(r.training_cost(k, v) for k, v in deficit.items())
        levels = range(1, cap + 1)
        e = cache[key] = (tuple(train), (0, *(r.abi_gain(sp, tgt, L, evo) for L in levels)),
                          (0, *(r.extra_max_level_gain(sp, tgt, L, evo) for L in levels)))
    return e


def run_rust(search: Search, binary: str) -> Result | None:
    problem, ids = build_problem(search)
    deadline = DEADLINE.get()
    timeout = None if deadline is None else max(0.1, deadline - time.monotonic())
    try:
        out = subprocess.run([binary], input=json.dumps(problem), capture_output=True, text=True, check=True,
                             timeout=timeout)
    except subprocess.TimeoutExpired:  # subprocess.run já mata o processo
        raise SearchTimeout("Busca demorou demais") from None
    res = json.loads(out.stdout)
    if not res["found"]:
        return None
    moves = [(ids[m["species"]], m["level"], ids[m["to"]] if m["to"] is not None else None, m["action"])
             for m in res["moves"]]
    result = search.build_result(moves, res["cost"], res["expansions"])
    result.timing_ms = {"heuristic": res["heuristic_ms"], "search": res["search_ms"],
                        "simplify": res.get("simplify_ms", 0)}
    if search.q.exp_per_battle:
        result.battles = sum(battles(s.exp, search.q.exp_per_battle) for s in result.steps)
    return result
