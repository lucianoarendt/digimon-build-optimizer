"""Recomendação de skills herdáveis por papel do Digimon.

Os presets são listas em ordem de prioridade. A lista final de um Digimon é
`todos` + a lista do papel dele; as primeiras que cabem nos espaços de equipar
(6 menos as signatures) são as recomendadas, o resto fica como reserva.
Em suportes, Physical Drain e Spirit Drain ficam só se batem com o lado do
Digimon (ATK ou INT maior no nível máximo).
"""
from __future__ import annotations

from digimon_optimizer.games import load_rules

ROLES = ("fisico", "magico", "suporte")
EQUIP_SLOTS = 6  # inclui as signatures (regras do Cyber Sleuth)

DEFAULT_PRESETS: dict[str, list[str]] = {
    "todos": ["Character Reversal"],
    "fisico": ["Acceleration Boost", "Attack Charge Field", "Physical Drain", "Mach Rush III", "Heavy Strike III"],
    "magico": ["Acceleration Boost", "Spirit Drain", "Mental Charge Field", "Power Energy III"],
    "suporte": ["Final Aura", "Perfect Revival", "Physical Drain", "Spirit Drain", "Status Barrier",
                "Safety Guard", "Mental Charge Field", "Attack Charge Field", "Dispel"],
}
SIDE_ONLY = {"Physical Drain": "fisico", "Spirit Drain": "magico"}  # só em suportes


def _side(rules, species) -> tuple[str, dict[str, int]]:
    st = rules.stats_at(species, species.max_level)
    return ("fisico" if st["atk"] >= st["int"] else "magico"), st


def skill_sources(game: str) -> dict[str, list[dict]]:
    """Para cada skill: quem a ensina, do estágio mais baixo e nível mais baixo para cima."""
    d = load_rules(game).data
    out: dict[str, list[dict]] = {}
    for s in d.species.values():
        if not (s.evolves_to or s.evolves_from):
            continue
        for sid, lv in s.skills.items():
            out.setdefault(d.skills.get(sid, sid), []).append({"name": s.name, "stage": s.stage, "level": lv})
    for v in out.values():
        v.sort(key=lambda x: (d.stage_index(x["stage"]), x["level"], x["name"]))
    return out


def recommend(game: str, digimon: str, role: str = "auto", side: str = "auto",
              presets: dict[str, list[str]] | None = None, max_sources: int = 6) -> dict:
    rules = load_rules(game)
    d = rules.data
    s = d.by_name(digimon)  # KeyError com mensagem pronta
    presets = {**DEFAULT_PRESETS, **(presets or {})}
    for lst in presets.values():
        for name in lst:
            d.skill_id(name)  # valida

    guessed, stats = _side(rules, s)
    if role not in ROLES:
        role = guessed
    if side not in ("fisico", "magico"):
        side = guessed

    wanted: list[str] = []
    for name in presets.get("todos", []) + presets.get(role, []):
        if role == "suporte" and SIDE_ONLY.get(name, side) != side:
            continue
        if name not in wanted:
            wanted.append(name)

    slots = max(EQUIP_SLOTS - s.signature_skills, 0)
    own = {d.skills.get(k, k): lv for k, lv in s.skills.items()}
    sources = skill_sources(game)
    items = []
    for i, name in enumerate(wanted):
        items.append({
            "skill": name,
            "equip": i < slots,
            "own_level": own.get(name),  # o próprio Digimon aprende: sai de graça ao upar
            "sources": [x for x in sources.get(name, []) if x["name"] != s.name][:max_sources],
            "source_count": len(sources.get(name, [])),
        })
    return {
        "digimon": s.name, "stage": s.stage, "role": role, "guessed_role": guessed, "side": side,
        "atk": stats["atk"], "int": stats["int"], "max_level": s.max_level,
        "signature_skills": s.signature_skills, "slots": slots, "skills": items,
    }
