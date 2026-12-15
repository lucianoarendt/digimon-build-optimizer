"""Digimon Story Cyber Sleuth: Complete Edition."""
from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from digimon_optimizer.core.models import GameData, Species

DATA = Path(__file__).parent / "data" / "game_data.json"


@cache
def load() -> GameData:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    species = {
        sid: Species(
            id=sid,
            name=s["name"],
            stage=s["stage"],
            max_level=s["max_level"],
            exp_curve=s["exp_curve"],
            memory=s["memory"],
            requirements=s["requirements"],
            special_requirement=s["special_requirement"],
            evolves_to=tuple(s["evolves_to"]),
            evolves_from=tuple(s["evolves_from"]),
            skills=s["skills"],
            base_stats=tuple(s["base_stats"]),
            growth_type=s["growth_type"],
            signature_skills=s["signature_skills"],
            attribute=s.get("attribute", ""),
            type=s.get("type", ""),
        )
        for sid, s in raw["species"].items()
    }
    return GameData(
        game=raw["game"],
        title=raw["title"],
        stages=raw["stages"],
        exp_curves=raw["exp_curves"],
        skills=raw["skills"],
        species=species,
        growth=raw["growth"],
        skill_kinds=raw.get("skill_kinds", {}),
    )


def make_rules():
    from digimon_optimizer.games.cyber_sleuth_ce.rules import CyberSleuthRules

    return CyberSleuthRules(load())
