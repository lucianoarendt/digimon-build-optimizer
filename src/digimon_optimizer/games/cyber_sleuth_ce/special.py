"""Evoluções especiais: o que cada uma pede além dos números, como conseguir e de onde veio a informação.

Quem precisa de quê sai da tabela evolution_condition_para do jogo: condição 11 = item, 12 = DNA (os dois Digimon),
13 = Mode Change, 15 = ter completado o Hacker's Memory. Onde achar cada item vem dos guias em SOURCES, e o site
mostra os links na página do Digimon. Textos em pares (português, inglês).
"""
from __future__ import annotations

from digimon_optimizer.core.models import Species

SOURCES = {
    "eggs_wiki": ("Digimon Wiki", "https://digimon.fandom.com/wiki/Digi-Egg_(Armor)"),
    "eggs_kept": ("GameFAQs", "https://gamefaqs.gamespot.com/vita/757436-digimon-story-cyber-sleuth/answers/"
                              "413151-is-the-digiegg-for-flamedramon-consumed"),
    "courage_cs": ("NightlyGamingBinge", "https://nightlygamingbinge.com/digimon-story-cyber-sleuth-chapter-7-walkthrough/"),
    "great_challenge": ("NightlyGamingBinge",
                        "https://nightlygamingbinge.com/digimon-story-cyber-sleuth-great-challenge-case-guide/"),
    "unlockables_hm": ("Game Rant", "https://gamerant.com/"
                                    "digimon-story-cyber-sleuth-hackers-memory-all-unlockable-digivolutions/"),
    "human_spirits": ("Gamers Heroes", "https://www.gamersheroes.com/game-guides/"
                                       "get-human-spirit-flame-light-digimon-story-cyber-sleuth-hackers-memory/"),
    "spirits_kept": ("GameFAQs", "https://gamefaqs.gamespot.com/ps4/207680-digimon-story-cyber-sleuth-hackers-memory/"
                                 "answers/484165-are-the-spirit-items-consumable"),
    "only_hm": ("Steam", "https://steamcommunity.com/app/1042550/discussions/0/1608274347722978998"),
    "requirements": ("TamerDex", "https://tamerdex.com/digimon-story-cyber-sleuth/digivolution"),
    "dna": ("Steam", "https://steamcommunity.com/app/1042550/discussions/0/1608274347738461511"),
    "abi_guide": ("Karyu Endan (ABI Guide)",
                  "https://docs.google.com/document/d/1MuXfIknTn0ukGDXIPQ8ombRNIK1ioPgRkR4abKAwqtY/preview"),
    "mode_change": ("GameFAQs", "https://gamefaqs.gamespot.com/boards/177629-digimon-story-cyber-sleuth/73415692"),
}

_CS_COURAGE = ("no cap. 7, vença o hacker com um Flamedramon em Kowloon Lv. 4 (luta opcional).",
               "in ch. 7, beat the hacker with a Flamedramon in Kowloon Lv. 4 (optional fight).")
_HM_COURAGE = ("vença a Gold Cup do Coliseu offline, a partir do cap. 6.",
               "win the Gold Cup in the offline Colosseum, from ch. 6 on.")
_CS_GREAT = ("no cap. 19, complete o caso Great Challenge 1, da Mirei (vença Magnamon e Rapidmon Armor).",
             "in ch. 19, clear Mirei's Great Challenge 1 case (beat Magnamon and Rapidmon Armor).")
_HM_KAZUYOSHI = ("complete o caso Beat Aloof Hacker Kazuyoshi, a partir do cap. 15. Ele aparece quando os Digimon da "
                 "DigiFarm investigam.",
                 "clear the Beat Aloof Hacker Kazuyoshi case, from ch. 15 on. It shows up when your DigiFarm Digimon "
                 "investigate.")
_CS_SPIRIT = ("não dá para pegar aqui: o item vem do Hacker's Memory.",
              "can't be found here: the item comes from Hacker's Memory.")
_HM_HUMAN = ("na história do cap. 8, vença Agunimon e Lobomon no servidor da polícia, no EDEN.",
             "in the ch. 8 story, beat Agunimon and Lobomon in the police server, in EDEN.")
_HM_BEAST = ("complete o caso opcional Territory Capture: Dinosaurists, a partir do cap. 13.",
             "clear the optional Territory Capture: Dinosaurists case, from ch. 13 on.")

_GOLD = ("great_challenge", "unlockables_hm", "eggs_wiki", "eggs_kept", "requirements")
_HUMAN = ("unlockables_hm", "human_spirits", "only_hm", "spirits_kept", "requirements")
_BEAST = ("unlockables_hm", "only_hm", "spirits_kept", "requirements")
# espécie: (item, como conseguir no Cyber Sleuth, no Hacker's Memory, fontes)
ITEMS = {
    "Flamedramon": ("Digi-Egg of Courage", _CS_COURAGE, _HM_COURAGE,
                    ("courage_cs", "unlockables_hm", "eggs_wiki", "eggs_kept", "requirements")),
    "Magnamon": ("Digi-Egg of Miracles", _CS_GREAT, _HM_KAZUYOSHI, _GOLD),
    "Rapidmon (Armor)": ("Digi-Egg of Destiny", _CS_GREAT, _HM_KAZUYOSHI, _GOLD),
    "Agunimon": ("Human Spirit of Flame", _CS_SPIRIT, _HM_HUMAN, _HUMAN),
    "Lobomon": ("Human Spirit of Light", _CS_SPIRIT, _HM_HUMAN, _HUMAN),
    "BurningGreymon": ("Beast Spirit of Flame", _CS_SPIRIT, _HM_BEAST, _BEAST),
    "KendoGarurumon": ("Beast Spirit of Light", _CS_SPIRIT, _HM_BEAST, _BEAST),
}
CLEARED_HM = ("Arcadiamon In-Tr.", "Arcadiamon Rookie", "Arcadiamon Champion", "Arcadiamon Ultimate",
              "Arcadiamon Mega", "Arcadiamon Ultra", "Hudiemon")
# DNA: os dois Digimons de onde a espécie vem, ambos com CAM 100% (sai de evolves_from).
DNA = ("Dinobeemon", "Paildramon", "Silphymon", "Shakkoumon", "Mastemon", "Omnimon", "Omnimon Zwart",
       "Susanomon", "Chaosmon", "Chaosmon VA", "Examon", "Alphamon Ouryuken")
# Mode Change: troca de forma sem requisitos. Nas formas de "volta" a condição do jogo vale só para
# quem vem da outra forma; vindo de outro Digimon contam só os números.
MODE_CHANGE = {
    "Imperialdramon FM": "Imperialdramon DM", "Imperialdramon DM": "Imperialdramon FM",
    "Leopardmon LM": "Leopardmon", "Leopardmon": "Leopardmon LM",
    "Belphemon RM": "Belphemon SM", "Belphemon SM": "Belphemon RM",
    "MagnaGarurumon (SV)": "MagnaGarurumon", "MagnaGarurumon": "MagnaGarurumon (SV)",
}


def _sources(*keys: str) -> list[dict]:
    return [{"name": SOURCES[k][0], "url": SOURCES[k][1]} for k in keys]


def special_details(species: dict[str, Species]) -> dict[str, list[dict]]:
    """id -> o que o requisito especial pede (formato em GameData.special)."""
    by_name = {s.name: sid for sid, s in species.items()}
    out: dict[str, list[dict]] = {}
    for n in CLEARED_HM:
        out.setdefault(by_name[n], []).append(
            {"kind": "hm", "sources": _sources("unlockables_hm", "requirements")})
    for n, (item, cs, hm, sources) in ITEMS.items():
        out.setdefault(by_name[n], []).append({
            "kind": "item", "item": item, "sources": _sources(*sources),
            "where": [{"game": "Cyber Sleuth", "pt": cs[0], "en": cs[1]},
                      {"game": "Hacker's Memory", "pt": hm[0], "en": hm[1]}]})
    for n in DNA:
        sid = by_name[n]
        out.setdefault(sid, []).append({"kind": "dna", "with": list(species[sid].evolves_from),
                                        "sources": _sources("requirements", "dna", "abi_guide")})
    for n, other in MODE_CHANGE.items():
        out.setdefault(by_name[n], []).append({"kind": "mode", "from": by_name[other],
                                               "sources": _sources("mode_change", "requirements")})
    return out
