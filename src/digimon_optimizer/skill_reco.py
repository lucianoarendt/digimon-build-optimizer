"""Recomendação de skills herdáveis por papel do Digimon.

Um preset é uma lista de skills em ordem de prioridade. As primeiras que cabem
nos espaços de equipar (6 menos as signatures) são as recomendadas, o resto fica
como reserva. No modo automático o preset vem do lado do Digimon (ATK ou INT
maior no nível máximo): um padrão para ATK e outro para INT. Num preset com
Physical Drain e Spirit Drain, fica só o dreno do lado do Digimon.
"""
from __future__ import annotations

from digimon_optimizer.games import load_rules

EQUIP_SLOTS = 6  # inclui as signatures (regras do Cyber Sleuth)

# Presets padrão: listas completas em ordem de prioridade. O usuário cria, edita e
# apaga os dele no navegador; estes só voltam com "Restaurar padrão".
DEFAULT_PRESETS: list[dict] = [
    {"id": "fisico", "name": "Atacante físico",
     "skills": ["Character Reversal", "Acceleration Boost", "Attack Charge Field", "Physical Drain",
                "Mach Rush III", "Heavy Strike III"]},
    {"id": "magico", "name": "Atacante mágico",
     "skills": ["Character Reversal", "Acceleration Boost", "Spirit Drain", "Mental Charge Field",
                "Power Energy III"]},
    {"id": "suporte", "name": "Suporte",
     "skills": ["Character Reversal", "Final Aura", "Perfect Revival", "Physical Drain", "Spirit Drain",
                "Status Barrier", "Safety Guard", "Mental Charge Field", "Attack Charge Field", "Dispel"]},
]
# nome dos presets padrão em cada idioma (os de DEFAULT_PRESETS são os em português)
PRESET_NAMES = {
    "fisico": {"pt": "Atacante físico", "en": "Physical attacker"},
    "magico": {"pt": "Atacante mágico", "en": "Magic attacker"},
    "suporte": {"pt": "Suporte", "en": "Support"},
}
DEFAULT_ATK = "fisico"  # preset do papel automático quando ATK >= INT
DEFAULT_INT = "magico"  # e quando INT > ATK
# Se um preset tem os dois drenos, fica só o do lado do Digimon.
SIDE_DRAIN = {"fisico": "Physical Drain", "magico": "Spirit Drain"}


def default_presets(lang: str = "pt") -> list[dict]:
    return [{**p, "name": PRESET_NAMES[p["id"]].get(lang, p["name"])} for p in DEFAULT_PRESETS]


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


def recommend(game: str, digimon: str, preset: str = "auto", side: str = "auto",
              presets: list[dict] | None = None, default_atk: str = DEFAULT_ATK, default_int: str = DEFAULT_INT,
              max_sources: int = 6) -> dict:
    """`preset` = id de um preset ou "auto" (padrão de ATK ou de INT, pelo stat maior no nível máximo)."""
    rules = load_rules(game)
    d = rules.data
    s = d.by_name(digimon)  # KeyError com mensagem pronta
    presets = presets or DEFAULT_PRESETS
    if not presets:
        raise ValueError("Nenhum preset")
    by_id = {p["id"]: p for p in presets}
    for p in presets:
        for name in p["skills"]:
            d.skill_id(name)  # valida

    guessed, stats = _side(rules, s)
    auto = preset not in by_id
    if auto:
        preset = default_atk if guessed == "fisico" else default_int
        if preset not in by_id:
            preset = presets[0]["id"]
    chosen = by_id[preset]
    if side not in SIDE_DRAIN:
        side = guessed

    drains = set(SIDE_DRAIN.values())
    both = drains <= set(chosen["skills"])
    wanted: list[str] = []
    for name in chosen["skills"]:
        if both and name in drains and name != SIDE_DRAIN[side]:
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
        "digimon": s.name, "stage": s.stage, "preset": chosen["id"], "preset_name": chosen["name"], "auto": auto,
        "guessed_side": guessed, "side": side, "drain_by_side": both,
        "atk": stats["atk"], "int": stats["int"], "max_level": s.max_level,
        "signature_skills": s.signature_skills, "slots": slots, "skills": items,
    }
