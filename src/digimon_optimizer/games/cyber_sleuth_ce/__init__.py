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

# O que cada requisito especial ("Other" nas tabelas do jogo) pede. Fontes: abas Digivolution e
# Field Guide da mesma planilha e tamerdex.com/digimon-story-cyber-sleuth/digivolution.
# DNA: os dois Digimons de onde a espécie vem, ambos com CAM 100% (sai de evolves_from).
CLEARED_HM = ("Arcadiamon In-Tr.", "Arcadiamon Rookie", "Arcadiamon Champion", "Arcadiamon Ultimate",
              "Arcadiamon Mega", "Arcadiamon Ultra", "Hudiemon")
SPIRITS = {  # item: Espírito, capítulo do Hacker's Memory em que ele vem
    "Agunimon": ("Human Spirit of Flame", 7),
    "Lobomon": ("Human Spirit of Light", 7),
    "BurningGreymon": ("Beast Spirit of Flame", 13),
    "KendoGarurumon": ("Beast Spirit of Light", 13),
}
DNA = ("Dinobeemon", "Paildramon", "Silphymon", "Shakkoumon", "Mastemon", "Omnimon", "Omnimon Zwart",
       "Susanomon", "Chaosmon", "Chaosmon VA", "Examon", "Alphamon Ouryuken")
# Mode Change: troca de forma sem requisitos. Nas formas de "volta" o Other do jogo vale só para
# quem vem da outra forma; vindo de outro Digimon contam só os números.
MODE_CHANGE = {
    "Imperialdramon FM": "Imperialdramon DM", "Imperialdramon DM": "Imperialdramon FM",
    "Leopardmon LM": "Leopardmon", "Leopardmon": "Leopardmon LM",
    "Belphemon RM": "Belphemon SM", "Belphemon SM": "Belphemon RM",
    "MagnaGarurumon (SV)": "MagnaGarurumon", "MagnaGarurumon": "MagnaGarurumon (SV)",
}


def _special(species: dict[str, Species]) -> dict[str, list[dict]]:
    by_name = {s.name: sid for sid, s in species.items()}
    out: dict[str, list[dict]] = {}
    for n in CLEARED_HM:
        out.setdefault(by_name[n], []).append({"kind": "hm"})
    for n, (item, ch) in SPIRITS.items():
        out.setdefault(by_name[n], []).append({"kind": "item", "item": item, "hm_chapter": ch})
    for n in DNA:
        sid = by_name[n]
        out.setdefault(sid, []).append({"kind": "dna", "with": list(species[sid].evolves_from)})
    for n, other in MODE_CHANGE.items():
        out.setdefault(by_name[n], []).append({"kind": "mode", "from": by_name[other]})
    return out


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
        special=_special(species),
        support_skills=raw.get("support_skills", {}),
        signature_moves=raw.get("signature_moves", {}),
        own_skills={sid: {"support": s.get("support_skill"), "signature": list(s.get("signature_moves", {}))}
                    for sid, s in raw["species"].items()},
    )


def make_rules(data: GameData | None = None):
    from digimon_optimizer.games.cyber_sleuth_ce.rules import CyberSleuthRules

    return CyberSleuthRules(data or load())
