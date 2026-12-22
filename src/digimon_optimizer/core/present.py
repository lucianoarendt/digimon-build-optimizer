"""Transforma um Result em algo fácil de mostrar: passos agrupados e o grafo do caminho."""
from __future__ import annotations

from digimon_optimizer.core.models import GameData
from digimon_optimizer.core.search import Result, Step


def _key(s: Step):
    return (s.species, s.level, s.action, s.to)


def _step(s: Step, d: GameData) -> dict:
    return {
        "species": d.species[s.species].name,
        "species_id": s.species,
        "level": s.level,
        "exp": s.exp,
        "learned": [d.skills[k] for k in s.learned],
        "action": s.action,
        "to": d.species[s.to].name if s.to else None,
        "to_id": s.to,
        "abi_after": s.abi_after,
        "max_level_after": s.max_level_after,
        "cam_required": s.cam_required,
        "training": s.training,
        "item": next((c["item"] for c in d.special.get(s.to or "", ()) if c["kind"] == "item"), None)
        if s.action == "evolve" else None,  # item que a digievolução pede (Digi-Egg, Espírito)
    }


def group_steps(res: Result, d: GameData) -> list[dict]:
    """Passos em ordem; ciclos de 2 passos repetidos viram um item "loop"."""
    steps, out, i = res.steps, [], 0
    while i < len(steps):
        j = i
        while j + 3 < len(steps) and _key(steps[j]) == _key(steps[j + 2]) and _key(steps[j + 1]) == _key(steps[j + 3]):
            j += 2
        if j > i:
            reps = (j - i) // 2 + 1
            out.append({
                "kind": "loop",
                "repeat": reps,
                "steps": [_step(steps[i], d), _step(steps[i + 1], d)],
                "exp": (steps[i].exp + steps[i + 1].exp) * reps,
                "abi_after": steps[j + 1].abi_after,
                "max_level_after": steps[j + 1].max_level_after,
            })
            i = j + 2
        else:
            out.append({"kind": "step", **_step(steps[i], d)})
            i += 1
    return out


def path_graph(res: Result, d: GameData) -> dict:
    """Nós = espécies visitadas; arestas = trocas, juntando ida e volta no mesmo par."""
    order: list[str] = []
    nodes: dict[str, dict] = {}
    for s in res.steps:
        for sid in (s.species, s.to):
            if sid and sid not in nodes:
                sp = d.species[sid]
                nodes[sid] = {"id": sid, "name": sp.name, "stage": sp.stage,
                              "stage_index": d.stage_index(sp.stage), "order": len(order)}
                order.append(sid)
    if res.steps:
        nodes[res.steps[0].species]["start"] = True
        nodes[res.steps[-1].species]["target"] = True
    for s in res.steps:
        if s.learned:
            nodes[s.species].setdefault("learned", []).extend(d.skills[k] for k in s.learned)
    edges: dict[tuple[str, str], dict] = {}
    for n, s in enumerate(res.steps):
        if not s.to:
            continue
        a, b = sorted((s.species, s.to))
        e = edges.setdefault((a, b), {"a": a, "b": b, "a_to_b": 0, "b_to_a": 0, "first_step": n,
                                      "levels_a_to_b": [], "levels_b_to_a": [],
                                      "cam_a_to_b": 0, "cam_b_to_a": 0})
        key = "a_to_b" if s.species == a else "b_to_a"
        e[key] += 1
        e["levels_" + key].append(s.level)  # nível a atingir antes de trocar
        e["cam_" + key] = max(e["cam_" + key], s.cam_required)
    if res.steps:
        nodes[res.steps[-1].species]["final_abi"] = res.steps[-1].abi_after
    return {"nodes": [nodes[sid] for sid in order], "edges": list(edges.values()), "stages": d.stages}
