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

# Ordem e números do Field Guide do jogo (No. 001 a 341), da aba Field Guide da mesma planilha
# (lá "Breakdramon"; aqui o nome dos dados, Brakedramon; o nome mostrado é sempre o dos dados). As 5 Agumon de DLC não têm número próprio.
FIELD_GUIDE = (
    "Kuramon", "Pabumon", "Punimon", "Botamon", "Poyomon", "Arcadiamon In-Tr.", "Koromon", "Tanemon",
    "Tsunomon", "Tsumemon", "Tokomon", "Nyaromon", "Pagumon", "Yokomon", "Bukamon", "Motimon", "Wanyamon",
    "Agumon", "Agumon (Blk)", "Arcadiamon Rookie", "Armadillomon", "Impmon", "Elecmon", "Otamamon", "Gaomon",
    "Gazimon", "Gabumon", "Gabumon (Blk)", "Guilmon", "Kudamon", "Keramon", "Gotsumon", "Goblimon", "Gomamon",
    "Syakomon", "Zubamon", "Solarmon", "Chuumon", "Terriermon", "Tentomon", "ToyAgumon", "Dracmon", "Dracomon",
    "Dorumon", "Hagurumon", "Patamon", "Hackmon", "Palmon", "DemiDevimon", "Biyomon", "Falcomon", "FanBeemon",
    "Veemon", "Salamon", "Betamon", "Hawkmon", "Mushroomon", "Monodramon", "Lalamon", "Lucemon", "Lunamon",
    "Renamon", "Lopmon", "Wormmon", "IceDevimon", "Icemon", "Aquilamon", "Agunimon", "Arcadiamon Champion",
    "Ankylomon", "Ikkakumon", "Wizardmon", "Lobomon", "Woodmon", "Airdramon", "ExVeemon", "Angemon", "Ogremon",
    "Guardromon", "Guardromon (Gold)", "GaoGamon", "Kabuterimon", "ShellNumemon", "Gargomon", "Garurumon",
    "Garurumon (Blk)", "Kyubimon", "Growlmon", "Kurisarimon", "Greymon", "Greymon (Blue)", "Clockmon",
    "Kuwagamon", "Gekomon", "Geremon", "Coredramon (Blue)", "Coredramon (Green)", "GoldNumemon", "Golemon",
    "Cyclonemon", "Sangloupmon", "Sunflowmon", "Seadramon", "Coelamon", "GeoGreymon", "Sukamon", "Starmon",
    "Stingmon", "Strikedramon", "Zubaeagermon", "Socerimon", "Tankmon", "MudFrigimon", "Tyrannomon", "Gatomon",
    "Devimon", "Turuiemon", "Togemon", "Dorugamon", "Nanimon", "Numemon", "Birdramon", "BaoHuckmon", "Bakemon",
    "Veedramon", "Hudiemon", "PlatinumSukamon", "BlackGatomon", "Vegiemon", "Peckmon", "Meramon",
    "Monochromon", "Frigimon", "Unimon", "Raptordramon", "Raremon", "Leomon", "Lekismon", "Reppamon",
    "Waspmon", "MegaKabuterimon", "Arcadiamon Ultimate", "Antylamon", "Andromon", "Meteormon", "Infermon",
    "Myotismon", "Wingdramon", "BurningGreymon", "AeroVeedramon", "Etemon", "Angewomon", "Okuwamon",
    "Garudamon", "KendoGarurumon", "Gigadramon", "CatchMamemon", "CannonBeemon", "Groundramon", "GrapLeomon",
    "Grademon", "Crescemon", "Cyberdramon", "Shakkoumon", "Cherrymon", "Silphymon", "SuperStarmon",
    "SkullGreymon", "SkullSatamon", "Zudomon", "SaviorHuckmon", "Taomon", "Dragomon", "Chirinmon",
    "Dinobeemon", "Digitamamon", "SkullMeramon", "Duramon", "ShogunGekomon", "Triceramon", "DoruGreymon",
    "Knightmon", "Datamon", "Paildramon", "Panjyamon", "Pandamon", "Pumpkinmon", "Piximon", "HippoGryphonmon",
    "Phantomon", "BlackKingNumemon", "BlueMeramon", "Vademon", "Whamon", "MagnaAngemon", "Volcanomon",
    "Matadormon", "MachGaogamon", "Mamemon", "MegaSeadramon", "Megadramon", "WarGrowlmon", "MetalGreymon",
    "MetalGreymon (Blue)", "MetalTyrannomon", "MetalMamemon", "Monzaemon", "Crowmon", "RizeGreymon", "Lilamon",
    "Rapidmon", "Lillymon", "Lucemon FM", "LadyDevimon", "WereGarurumon", "WereGarurumon (Blk)", "Wisemon",
    "Arcadiamon Mega", "Alphamon", "UlforceVeedramon", "Ebemon", "Imperialdramon DM", "Imperialdramon FM",
    "Vikemon", "Valkyrimon", "Varodurumon", "VenomMyotismon", "WarGreymon", "Ophanimon", "Gaiomon",
    "KaiserGreymon", "ChaosGallantmon", "Chaosdramon", "Gankoomon", "KingEtemon", "Kuzuhamon", "GranKuwagamon",
    "GranDracmon", "GroundLocomon", "Gryphonmon", "Craniamon", "Kerpymon (Blk)", "Kerpymon (Good)",
    "Goldramon", "SaberLeomon", "Sakuyamon", "Jesmon", "ShineGreymon", "ShineGreymon BM", "Justimon",
    "Kentaurosmon", "Slayerdramon", "Seraphimon", "MegaGargomon", "Darkdramon", "TigerVespamon", "Titamon",
    "TyrantKabuterimon", "Dianamon", "Diaboromon", "Creepymon", "Gallantmon", "Dynasmon", "Durandamon",
    "Leopardmon", "Leopardmon LM", "Dorugoramon", "Neptunemon", "HiAndromon", "PileVolcamon", "Barbamon",
    "BanchoLeomon", "Piedmon", "Puppetmon", "PlatinumNumemon", "BlackWarGreymon", "PrinceMamemon",
    "Brakedramon", "Plesiomon", "HerculesKabuterimon", "Beelzemon", "Beelzemon BM", "Belphemon SM", "Hououmon",
    "Magnadramon", "Boltmon", "MagnaGarurumon", "MagnaGarurumon (SV)", "Mastemon", "MarineAngemon",
    "Minervamon", "MirageGaogamon", "MirageGaogamon BM", "Machinedramon", "Megidramon", "MetalEtemon",
    "MetalGarurumon", "MetalGarurumon (Blk)", "MetalSeadramon", "Merukimon", "RustTyranomon", "Leviamon",
    "Lilithmon", "Ravemon", "Ravemon BM", "Crusadermon", "Rosemon", "Rosemon BM", "Lotosmon", "Armageddemon",
    "Arcadiamon Ultra", "Alphamon Ouryuken", "Imperialdramon PM", "Examon", "Omnimon", "Omnimon Zwart",
    "Chaosmon", "Chaosmon VA", "Susanomon", "Gallantmon CM", "Belphemon RM", "Lucemon SM", "Flamedramon",
    "Magnamon", "Rapidmon (Armor)", "Shoutmon", "OmniShoutmon", "Ryudamon", "Ginryumon", "Hisyaryumon",
    "Ouryumon", "Apocalymon", "Sistermon Blanc", "Sistermon B (Awake.)", "Sistermon Ciel",
    "Sistermon C (Awake.)", "Alphamon NX", "Crusadermon NX", "Leopardmon NX", "Omnimon NX", "Gallantmon NX",
)
# Os 3 Armor ficam fora de species (o otimizador não os usa); só entram no Field Guide. Id = o do jogo.
ARMOR = {"Flamedramon": "716", "Magnamon": "382", "Rapidmon (Armor)": "751"}
# Como se chega a cada Armor: digievolução com um Digi-Egg (item), a partir de um destes Digimon, com estes
# requisitos. Dados do jogo via DigiPathFinder (game_data.json, digiData 716/382/751: neighBours.prev e
# conditions, com "Other" = o Digi-Egg). Armor devolve para as origens e não digievolui; o ovo não é gasto.
ARMOR_EVOLUTION = {
    "716": {"egg": "Digi-Egg of Courage", "from": ["114"],
            "req": {"level": 14, "atk": 40, "spd": 40, "cam": 25}},
    "382": {"egg": "Digi-Egg of Miracles", "from": ["114", "760"],
            "req": {"level": 60, "atk": 120, "def": 145, "abi": 80, "cam": 50}},
    "751": {"egg": "Digi-Egg of Destiny", "from": ["701", "760"],
            "req": {"level": 50, "atk": 100, "def": 120, "int": 120, "abi": 40, "cam": 50}},
}


def _field_guide(species: dict[str, Species]) -> list[dict]:
    by_name: dict[str, str] = {}
    for sid, s in species.items():
        by_name.setdefault(s.name.lower(), sid)  # a primeira Agumon é a normal (as de DLC vêm depois)
    out = []
    for no, name in enumerate(FIELD_GUIDE, 1):
        if name in ARMOR:
            out.append({"no": no, "id": ARMOR[name], "name": name, "stage": "armor", "armor": ARMOR_EVOLUTION[ARMOR[name]]})
        else:
            sid = by_name[name.lower()]  # a planilha às vezes muda maiúsculas (Zubaeagermon)
            out.append({"no": no, "id": sid, "name": species[sid].name, "stage": species[sid].stage})
    return out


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
        field_guide=_field_guide(species),
        support_skills=raw.get("support_skills", {}),
        signature_moves=raw.get("signature_moves", {}),
        own_skills={sid: {"support": s.get("support_skill"), "signature": list(s.get("signature_moves", {}))}
                    for sid, s in raw["species"].items()},
    )


def make_rules(data: GameData | None = None):
    from digimon_optimizer.games.cyber_sleuth_ce.rules import CyberSleuthRules

    return CyberSleuthRules(data or load())
