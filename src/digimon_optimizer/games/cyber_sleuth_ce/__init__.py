"""Digimon Story Cyber Sleuth: Complete Edition."""
from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from digimon_optimizer.core.models import GameData, Species

DATA = Path(__file__).parent / "data" / "game_data.json"

# Só aparecem no lado Cyber Sleuth depois de jogar o Hacker's Memory (aba Field Guide da planilha
# github.com/Apoppiti93/dscsce_companion, coluna "Need To be unlocked in HM"): a linha Arcadiamon
# (HM cap. 15 e pós-jogo), os Espíritos Lendários de fogo e luz (HM cap. 7 e 13) e o que sai deles,
# e Hudiemon (zerar o HM).
HACKERS_MEMORY = (
    "Arcadiamon In-Tr.", "Arcadiamon Rookie", "Arcadiamon Champion", "Arcadiamon Ultimate",
    "Arcadiamon Mega", "Arcadiamon Ultra",
    "Agunimon", "BurningGreymon", "KaiserGreymon",
    "Lobomon", "KendoGarurumon", "MagnaGarurumon", "MagnaGarurumon (SV)",
    "Susanomon", "Hudiemon",
)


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
    by_name = {s.name: sid for sid, s in species.items()}
    return GameData(
        game=raw["game"],
        title=raw["title"],
        stages=raw["stages"],
        exp_curves=raw["exp_curves"],
        skills=raw["skills"],
        species=species,
        growth=raw["growth"],
        skill_kinds=raw.get("skill_kinds", {}),
        locks={"hackers_memory": tuple(by_name[n] for n in HACKERS_MEMORY)},
    )


def make_rules(data: GameData | None = None):
    from digimon_optimizer.games.cyber_sleuth_ce.rules import CyberSleuthRules

    return CyberSleuthRules(data or load())
