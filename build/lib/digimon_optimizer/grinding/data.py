"""Locais de grind de Cyber Sleuth e Hacker's Memory, com o capítulo em que ficam acessíveis.

EXP é a EXP base que cada inimigo dá (sem USB nem PlatinumNumemon). O total de uma batalha é a soma dos
inimigos vezes (PlatinumNumemon + 1) x (Tactician USBs + 1); a dificuldade Hard não muda a EXP.

Fontes (consultadas em 13/12/2026):
- CS: Draken70, "Digimon Story Cyber Sleuth Guide and Walkthrough" v2.9, GameFAQs,
  https://gamefaqs.gamespot.com/ps4/177629-digimon-story-cyber-sleuth/faqs/71778
  (seção "Digimon Encounters": EXP por inimigo e fórmula; capítulo = onde o walkthrough entra na área).
- HM: Jadebell, "Hacker's Memory Walkthrough & Guide", GameFAQs,
  https://gamefaqs.gamespot.com/ps4/207680-digimon-story-cyber-sleuth-hackers-memory/faqs/76546
  (seções "Digimon Encounters List", "In-Game Locations List" com o capítulo de desbloqueio,
  "The Mechanics of Grinding in Hacker's Memory").
- HM: vreaper, "Hacker's Memory Walkthrough & Guide", GameFAQs,
  https://gamefaqs.gamespot.com/ps4/207680-digimon-story-cyber-sleuth-hackers-memory/faqs/75695
  (seção "Fast Money, Exp and easy Drops methods": Kowloon Lv. 5, 30-60 mil EXP por luta com 3 PlatinumNumemon + 9 USBs).
- Twinfinite, "How to Level Up Fast in Hacker's Memory",
  https://twinfinite.net/guides/digimon-hackers-memory-level-up-fast/ (Function Call Lv. 2 do Veemon força encontros).

Áreas só de história (Beginning in EDEN, memória do Makoto) e o Abyss Server (sem tabela de EXP) ficaram de fora.
"""
from __future__ import annotations

SOURCES = {
    "draken70": ("Draken70 · GameFAQs (CS)", "https://gamefaqs.gamespot.com/ps4/177629-digimon-story-cyber-sleuth/faqs/71778"),
    "jadebell": ("Jadebell · GameFAQs (HM)", "https://gamefaqs.gamespot.com/ps4/207680-digimon-story-cyber-sleuth-hackers-memory/faqs/76546"),
    "vreaper": ("vreaper · GameFAQs (HM)", "https://gamefaqs.gamespot.com/ps4/207680-digimon-story-cyber-sleuth-hackers-memory/faqs/75695"),
    "twinfinite": ("Twinfinite (HM)", "https://twinfinite.net/guides/digimon-hackers-memory-level-up-fast/"),
}

# estágio: B Baby, I In-Training, R Rookie, C Champion, U Ultimate, M Mega
# (nome, capítulo, "Inimigo:estágio:EXP, ...", nota)
_CS = [
    ("Digital Network I", 1, "Botamon:I:24, Punimon:I:24, Bukamon:I:28", ""),
    ("Digital Network II", 1, "Poyomon:B:24, Tanemon:I:28, Motimon:I:28", ""),
    ("Kowloon Lv. 1", 1, "Pabumon:B:14, Poyomon:B:14, Koromon:I:16, Tsunomon:I:16", ""),
    ("Kowloon Lv. 2", 2, "Wanyamon:I:46, Yokomon:I:46, Biyomon:R:74, Otamamon:R:74, Goblimon:R:74, Lalamon:R:74", ""),
    ("Digital Space 02", 2, "Botamon:I:24, Punimon:I:24, Koromon:I:28, Tsunomon:I:28, Keramon:I:44", "Espaço de caso; depois fica no Mirror Dungeon da DigiLab."),
    ("Digital Space 03", 2, "Botamon:I:24, Tokomon:I:28, Tentomon:R:44, Terriermon:R:44, Lopmon:R:44", "Espaço de caso; depois fica no Mirror Dungeon da DigiLab."),
    ("Kowloon Lv. 3", 3, "Tsunomon:I:64, Tokomon:I:64, Tentomon:R:104, ToyAgumon:R:104, Patamon:R:104, Betamon:R:104", ""),
    ("Digital Space 05", 4, "Greymon:C:548, Dorugamon:C:548, Peckmon:C:548, Knightmon:U:820, BlueMeramon:U:820",
     "Caso opcional do Hagurumon (capítulo 4). Ao entregar o caso a área fecha por um tempo e volta no capítulo 14 / Mirror Dungeon: upe antes de entregar."),
    ("Digital Space 10", 4, "Tsumemon:I:70, Pagumon:I:70, Impmon:R:114, GeoGreymon:C:180, Tyrannomon:C:180", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Network IV", 5, "Nyaromon:I:106, Bukamon:I:106, Gabumon:R:174", ""),
    ("Avalon Server", 5, "Gomamon:R:174, Falcomon:R:174, Wormmon:R:174, Hagurumon:R:174, Salamon:R:174, Starmon:C:468, GaoGamon:C:468, Gatomon:C:468, Gargomon:C:468, Kabuterimon:C:468, Waspmon:C:468, Stingmon:C:468", ""),
    ("Digital Space 06", 6, "Armadillomon:R:174, Gazimon:R:174, Goblimon:R:174, Dorumon:R:174, Veemon:R:174", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Space 11", 6, "Agumon:R:204, Gomamon:R:204, Tentomon:R:204, Patamon:R:204, Biyomon:R:204", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Space 12", 6, "Tanemon:I:106, Yokomon:I:106, Bukamon:I:106, Palmon:R:174, Wormmon:R:174", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Network X", 6, "Elecmon:R:214, Gekomon:C:340, Peckmon:C:340", ""),
    ("Kowloon Lv. 4", 7, "Impmon:R:234, Guilmon:R:234, ToyAgumon:R:234, Renamon:R:234, Kabuterimon:C:372, Gekomon:C:372, Sukamon:C:372, GoldNumemon:C:372",
     "Precisa de 4 Champions na equipe para o Wall Crack. GoldNumemon dá muitos ienes (3.184)."),
    ("Digital Space 07", 7, "Gaomon:R:204, Kudamon:R:204, Syakomon:R:204, DemiDevimon:R:204, Leomon:C:324", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Network III", 7, "Clockmon:C:388, Birdramon:C:388, Bakemon:C:388", ""),
    ("Digital Line", 8, "Elecmon:R:264, ShellNumemon:C:420, Clockmon:C:420, Seadramon:C:420, Tyrannomon:C:420, Nanimon:C:420, Bakemon:C:420", ""),
    ("Digital Space 09", 8, "Wizardmon:C:372, Woodmon:C:372, Kuwagamon:C:372, Birdramon:C:372, Reppamon:C:372", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Network V", 9, "Falcomon:R:294, Hawkmon:R:294, Nanimon:C:468, Veedramon:C:468", ""),
    ("Valhalla Server", 10, "Gargomon:C:516, Leomon:C:516, GaoGamon:C:516, Tankmon:C:516, Guardromon:C:516, Waspmon:C:516, Greymon:C:516, ExVeemon:C:516, Angemon:C:516, PlatinumSukamon:C:5012",
     "PlatinumSukamon aparece às vezes e vale ~10 inimigos comuns."),
    ("Nakano Underpass", 11, "Socerimon:C:564, Kyubimon:C:564, Peckmon:C:564, ShellNumemon:C:564, Seadramon:C:564, Ikkakumon:C:564, Garurumon:C:564, MegaKabuterimon:U:844", ""),
    ("Digital Space 01", 13, "Stingmon:C:596, ShogunGekomon:U:892, Pumpkinmon:U:892", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Network VI", 13, "Ogremon:C:580, Growlmon:C:580, Kurisarimon:C:580", ""),
    ("Shinjuku Digital Shift", 14, "Kuramon:I:74, Tsumemon:I:88, Gotsumon:R:144, Dorumon:R:144, Lopmon:R:144, Tankmon:C:644, Guardromon:C:644, Dorugamon:C:644, Ankylomon:C:644, Okuwamon:U:964, Andromon:U:964, MetalMamemon:U:964, Mamemon:U:964",
     "Na primeira visita os inimigos de mais EXP ainda não aparecem."),
    ("Shibuya Digital Shift", 15, "Ogremon:C:676, Aquilamon:C:676, Kurisarimon:C:676, Wizardmon:C:676, Crowmon:U:1012, Garudamon:U:1012, Gigadramon:U:1012, Megadramon:U:1012",
     "Na primeira visita os inimigos de mais EXP ainda não aparecem."),
    ("Asakusa Digital Shift", 15, "Gotsumon:R:264, Frigimon:C:420, Togemon:C:420, Sunflowmon:C:420, Woodmon:C:420, Kuwagamon:C:420, Cyclonemon:C:420, Panjyamon:U:1108, Piximon:U:1108, MegaKabuterimon:U:1108, Okuwamon:U:1108, Cherrymon:U:1108, Taomon:U:1108, Lilamon:U:1108, Lillymon:U:1108",
     "Na primeira visita os inimigos de mais EXP ainda não aparecem."),
    ("Ueno Digital Shift", 15, "Socerimon:C:708, Ikkakumon:C:708, WereGarurumon:U:1060, GrapLeomon:U:1060, ShogunGekomon:U:1060, Meteormon:U:1060, Zudomon:U:1060, MegaSeadramon:U:1060",
     "Na primeira visita os inimigos de mais EXP ainda não aparecem."),
    ("Digital Network VII", 15, "MegaSeadramon:U:1060, ShogunGekomon:U:1060, Whamon:U:1060", ""),
    ("Digital Network VIII", 15, "Datamon:U:1060, GrapLeomon:U:1060, RizeGreymon:U:1060", ""),
    ("Kowloon Lv. 5", 16, "Gekomon:C:804, Sukamon:C:804, Digitamamon:U:1204, Infermon:U:1204, Antylamon:U:1204, Cyberdramon:U:1204, SkullGreymon:U:1204",
     "Precisa de 4 Ultimates para o Wall Crack Lv. 4. Batalhas rápidas: bom lugar para ciclar com Function Call."),
    ("Odaiba Bay", 16, "Gigadramon:U:1156, CannonBeemon:U:1156, Megadramon:U:1156, WarGrowlmon:U:1156, DoruGreymon:U:1156, AeroVeedramon:U:1156, MetalTyrannomon:U:1156, MetalGreymon:U:1156, BlackKingNumemon:U:1156", ""),
    ("Digital Network IX", 16, "Gatomon:C:756, BlackGatomon:C:756, Monzaemon:U:1132", ""),
    ("Digital Space 04", 16, "Kyubimon:C:660, Andromon:U:988, Chirinmon:U:988, Vademon:U:988, Rapidmon:U:988", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Digital Space 08", 16, "Angemon:C:724, Garurumon:C:724, Antylamon:U:1084, Angewomon:U:1084, BlackKingNumemon:U:1084", "Espaço de caso; depois fica no Mirror Dungeon."),
    ("Akihabara Digital Shift", 17, "Pagumon:I:124, Armadillomon:R:204, Gaomon:R:204, Hawkmon:R:204, Numemon:C:324, Vegiemon:C:324, Etemon:U:1252, Monzaemon:U:1252, SuperStarmon:U:1252, MachGaogamon:U:1252, Shakkoumon:U:1252, Ebemon:M:1876, PrinceMamemon:M:1876",
     "Na primeira visita os inimigos de mais EXP ainda não aparecem."),
    ("Tokyo Metropolitan Office", 19, "MachGaogamon:U:1348, CannonBeemon:U:1348, MagnaAngemon:U:1396, DoruGreymon:U:1396, HiAndromon:M:2020, HerculesKabuterimon:M:2020, GranKuwagamon:M:2020, Justimon:M:2020, Rosemon:M:2020, SaberLeomon:M:2020, Ravemon:M:2092, Vikemon:M:2092, MetalEtemon:M:2092, Kuzuhamon:M:2092, Piedmon:M:2092, Puppetmon:M:2092, Machinedramon:M:2092, MetalSeadramon:M:2092, PlatinumNumemon:U:15088",
     "Andares altos. PlatinumNumemon aparece às vezes (15.088 EXP) e pode dropar Tactician USB."),
]

_HM = [
    ("Kowloon Lv. 1", 2, "Pabumon:B:14, Poyomon:B:14, Koromon:I:16, Tsunomon:I:16", ""),
    ("Financial Institution Server", 3, "Nyaromon:I:58, Pagumon:I:64, Kudamon:R:74, FanBeemon:R:74, Solarmon:R:94, Guardromon (Gold):C:196, GoldNumemon:C:3072",
     "GoldNumemon dá muita EXP e ienes quando aparece."),
    ("Kowloon Lv. 2", 3, "Yokomon:I:46, Wanyamon:I:46, Otamamon:R:74, Goblimon:R:74, Biyomon:R:74, Lalamon:R:74", ""),
    ("Under Kowloon Lv. 1", 3, "Pabumon:B:14, Punimon:B:14, Botamon:B:14, Koromon:I:16, Tsumemon:I:16", "Tsumemon daqui inicia a linha até PlatinumNumemon."),
    ("Under Kowloon Lv. 2", 3, "Tanemon:I:28, Tsumemon:I:28, Bukamon:I:28, Gabumon:R:44, Terriermon:R:44, Dracmon:R:44, Lalamon:R:44", ""),
    ("Kowloon Lv. 3", 4, "Agumon:R:194, Syakomon:R:194, Dorumon:R:194, Lopmon:R:194, Nanimon:C:308, BlackGatomon:C:308, Peckmon:C:308", ""),
    ("Digital Space 01", 4, "Agumon:R:94, Guilmon:R:94, Gotsumon:R:74, Goblimon:R:124, Solarmon:R:124, Dracomon:R:124, Veemon:R:94, Betamon:R:124",
     "Mirror Dungeon da DigiLab, depois do caso opcional \"Bugs?\"."),
    ("Under Kowloon Lv. 3", 6, "ToyAgumon:R:104, Mushroomon:R:104, Monodramon:R:104, Lunamon:R:104, MudFrigimon:C:148, Frigimon:C:148, Seadramon:C:164, Vegiemon:C:164", ""),
    ("Kowloon Lv. 4", 8, "Impmon:R:234, Guilmon:R:234, ToyAgumon:R:234, Renamon:R:234, Kabuterimon:C:372, Gekomon:C:372, Sukamon:C:372, GoldNumemon:C:3184", ""),
    ("Kowloon Lv. 5", 8, "Gekomon:C:804, Sukamon:C:804, Antylamon:U:1204, Infermon:U:1204, Cyberdramon:U:1204, SkullGreymon:U:1204, Digitamamon:U:1204",
     "Lugar de grind indicado pelos guias até o capítulo 14. Batalhas rápidas, mas há Pânico/Sono/Morte instantânea no late game."),
    ("Cyber Crimes Investigation Unit Server", 8, "Gaomon:R:264, Gazimon:R:264, Gabumon (Black):R:264, Gargomon:C:308, Starmon:C:308, Garurumon:C:404, Garurumon (Black):C:404, GaoGamon:C:420, Veedramon:C:420, Leomon:C:868", ""),
    ("Digital Space 05", 8, "Impmon:R:94, Guilmon:R:94, Keramon:R:94, Dracmon:R:94, Palmon:R:94, DemiDevimon:R:94", "Mirror Dungeon."),
    ("Hosaka's Server", 9, "DemiDevimon:R:244, IceDevimon:C:388, Kurisarimon:C:388, Bakemon:C:388, Meramon:C:388, Raptordramon:C:388", ""),
    ("Under Kowloon Lv. 4", 10, "Airdramon:C:372, Coredramon (Green):C:372, Golemon:C:372, Strikedramon:C:372, MudFrigimon:C:372, HippoGryphonmon:U:372, Chirinmon:U:412, Pandamon:U:556, GoldNumemon:C:3232", ""),
    ("Valhalla Server", 10, "Waspmon:C:372, Guardromon:C:436, ExVeemon:C:516, Angemon:C:516, Greymon:C:516, Stingmon:C:516, Tankmon:C:516, Monochromon:C:516, Leomon:C:516, PlatinumSukamon:C:312, MegaKabuterimon:U:556, WereGarurumon (Black):U:556", ""),
    ("Digital Space 02", 10, "Numemon:C:308, Ankylomon:C:436, ShellNumemon:C:436, Coredramon (Blue):C:436, Coelamon:C:436, Turuiemon:C:436, Peckmon:C:436, Mamemon:U:460", "Mirror Dungeon."),
    ("Avalon Server", 11, "Impmon:R:174, ToyAgumon:R:174, Falcomon:R:174, Renamon:R:174, Gekomon:C:276, GaoGamon:C:548, Kabuterimon:C:548, Gargomon:C:548, Starmon:C:548, Stingmon:C:548, Gatomon:C:548, Waspmon:C:548, SuperStarmon:U:580, Panjyamon:U:580, Lillymon:U:580, GoldNumemon:C:3152", ""),
    ("Digital Space 04", 11, "Otamamon:R:94, Gomamon:R:94, Syakomon:R:94, Betamon:R:94, Ikkakumon:C:388, Icemon:C:436, Socerimon:C:468, Frigimon:C:468, IceDevimon:C:868, Zudomon:U:580, Panjyamon:U:580, Pumpkinmon:U:652", "Mirror Dungeon."),
    ("Digital Space 09", 11, "Armadillomon:R:94, Elecmon:R:94, Otamamon:R:94, Patamon:R:94, Veemon:R:94, Hawkmon:R:94", "Mirror Dungeon."),
    ("Power Plant Server", 12, "Kabuterimon:C:388, Wizardmon:C:548, Guardromon:C:548, Raremon:C:548, Geremon:C:548, Volcanomon:U:388, SkullMeramon:U:580, MegaSeadramon:U:580, MetalTyrannomon:U:580", ""),
    ("Shinjuku Digital Shift", 12, "Ankylomon:C:644, Guardromon:C:644, Tankmon:C:644, Dorugamon:C:644, Andromon:U:964, Okuwamon:U:964, Mamemon:U:964, MetalMamemon:U:964", ""),
    ("Asakusa Digital Shift", 12, "Woodmon:C:548, Togemon:C:548, Frigimon:C:548, Kuwagamon:C:548, Cyclonemon:C:548, Sunflowmon:C:548, Cherrymon:U:820", ""),
    ("Ueno Digital Shift", 12, "Tyrannomon:C:468, Unimon:C:468, Ikkakumon:C:548, Socerimon:C:548, Triceramon:U:468, Meteormon:U:652, MegaSeadramon:U:652, Angewomon:U:700, ShogunGekomon:U:700", ""),
    ("Shibuya Digital Shift", 13, "Reppamon:C:468, Icemon:C:548, Aquilamon:C:548, Ogremon:C:548, Kurisarimon:C:628, Garudamon:U:700, Pumpkinmon:U:940, Wisemon:U:940", ""),
    ("Digital Space 11", 13, "Biyomon:R:144, FanBeemon:R:174, Wormmon:R:174, Tentomon:R:194, Togemon:C:276, Stingmon:C:308, Dorugamon:C:308", "Mirror Dungeon."),
    ("Digital Space 03", 14, "Aquilamon:C:308, Growlmon:C:308, Kuwagamon:C:308, GeoGreymon:C:308, Birdramon:C:308, Meramon:C:308", "Mirror Dungeon."),
    ("Digital Network", 14, "Gatomon:C:756, BlackGatomon:C:756, Monzaemon:U:1132", "Mirror Dungeon."),
    ("Tokyo Metropolitan Office (48F-49F)", 14, "Crescemon:U:756, SkullSatamon:U:756, CannonBeemon:U:1132, SkullGreymon:U:1132, Zudomon:U:1132, DoruGreymon:U:1132, Piximon:U:1132, BlueMeramon:U:1132, Vademon:U:1132, Whamon:U:1132, MagnaAngemon:U:1132, MachGaogamon:U:1132, RizeGreymon:U:1132",
     "Lugar de grind indicado do capítulo 14 até o pós-jogo."),
    ("K's Server", 15, "Ogremon:C:596, Cyclonemon:C:596, Sangloupmon:C:596, Devimon:C:596, SkullMeramon:U:700, WarGrowlmon:U:700, LadyDevimon:U:892, WereGarurumon:U:892", "Mirror Dungeon."),
    ("Nakano Underpass", 16, "HippoGryphonmon:U:724, Grademon:U:900, Groundramon:U:1084, Digitamamon:U:1084, Phantomon:U:1084, MegaSeadramon:U:1084, MetalGreymon (Blue):U:1084, Whamon:U:1348, Vikemon:M:2020, GroundLocomon:M:2020, Gryphonmon:M:2020, SaberLeomon:M:2020, MarineAngemon:M:2020, MetalSeadramon:M:2020",
     "Melhor EXP do jogo (grupo MetalSeadramon + Vikemon + MarineAngemon). O Access Point fica no fim da área; no capítulo 18 / pós-jogo o Wormmon abre um atalho."),
    ("Akihabara Digital Shift", 16, "Volcanomon:U:644, Etemon:U:964, CatchMamemon:U:964, GrapLeomon:U:964, Datamon:U:964, Mamemon:U:964, MetalMamemon:U:964, Lilamon:U:964, Rapidmon:U:964", ""),
    ("Digital Space 07", 16, "Knightmon:U:988, GrapLeomon:U:1012, Cyberdramon:U:1012, MegaKabuterimon:U:1060, Okuwamon:U:1060, Gigadramon:U:1060, Phantomon:U:1060, WereGarurumon:U:1060", "Mirror Dungeon."),
    ("Digital Space 08", 16, "Kuramon:B:39, Poyomon:B:39, Tokomon:I:46, Motimon:I:46, Wanyamon:I:46, Salamon:R:74, Gatomon:C:628, Turuiemon:C:628, Lekismon:C:628, Angewomon:U:940, Lilamon:U:940, Lillymon:U:940", "Mirror Dungeon."),
    ("Digital Space 10", 16, "Keramon:R:94, Impmon:R:114, Chuumon:R:114, Palmon:R:114, Falcomon:R:114, Mushroomon:R:114, Monodramon:R:274, Meteormon:U:1060, Myotismon:U:1060, SuperStarmon:U:1060, Digitamamon:U:1060, Vademon:U:1060, Crowmon:U:1060", "Mirror Dungeon."),
    ("Under Kowloon Lv. 5", 17, "Triceramon:U:804, Goldramon:M:964, Antylamon:U:1204, Cherrymon:U:1204, Monzaemon:U:1204, Crowmon:U:1204, KingEtemon:M:1804, Ravemon:M:1804",
     "KingEtemon pode dropar Billionaire USB."),
    ("Odaiba Bay", 17, "Merukimon:M:788, Dragomon:U:948, Neptunemon:M:948, AeroVeedramon:U:1156, Gigadramon:U:1156, CannonBeemon:U:1156, DoruGreymon:U:1156, Megadramon:U:1156, WarGrowlmon:U:1156, MetalGreymon:U:1156, MetalTyrannomon:U:1156, Meteormon:U:1180, Wingdramon:U:1180, Crowmon:U:1180, RizeGreymon:U:1180, BlackKingNumemon:U:8768", ""),
    ("Digital Space 06", 17, "Sunflowmon:C:324, Kyubimon:C:388, Clockmon:C:388, Sukamon:C:388, Vegiemon:C:388, Raptordramon:C:388, Antylamon:U:1180, Andromon:U:1180, GrapLeomon:U:1180, Knightmon:U:1180, Datamon:U:1180, WarGrowlmon:U:1180, MetalGreymon:U:1180, MetalGreymon (Blue):U:1180", "Mirror Dungeon."),
    ("Digital Space 12", 17, "Elecmon:R:44, Chuumon:R:44, Yokomon:I:58, Motimon:I:58, Hagurumon:R:74, Agumon (Black):R:194", "Mirror Dungeon."),
]

# Dicas que valem a partir de um capítulo (e opcionalmente até outro).
# (capítulo inicial, capítulo final ou None, texto, fonte)
_CS_TIPS = [
    (1, None, "A EXP de uma batalha é multiplicada por (PlatinumNumemon na equipe + 1) × (Tactician USBs equipados + 1). "
              "3 PlatinumNumemon com 9 Tactician USBs = ×40.", "draken70"),
    (1, None, "Veemon (ou outro Free) com o hacking skill Function Call Lv. 2 puxa batalhas na hora: ótimo para ciclar.", "twinfinite"),
    (4, None, "Escaneie 3 Wanyamon a 200% em Kowloon Lv. 2 e suba a linha Wanyamon → Kudamon → GoldNumemon → Vademon "
              "(aprende Nightmare III no Nv 45) → GoldNumemon → PlatinumNumemon. Os 3 PlatinumNumemon multiplicam a EXP de quem estiver na equipe.",
     "draken70"),
    (4, 4, "Digital Space 05 (caso do Hagurumon) tem Champions e Ultimates que dão 548-820 de EXP, muito acima do resto do capítulo. "
           "Upe lá antes de entregar o caso, porque ele fecha até o capítulo 14.", "draken70"),
    (13, None, "Tactician USB: o caso \"Ueno Digimon Festival\" (capítulo 13) dá 1; o Victory Uchida em Shinjuku dá outro no capítulo 19. "
               "O resto vem da DigiFarm (Desenvolver, opção de 1.000 ienes, com Digimon Builder e Developer Know-How).", "draken70"),
    (16, None, "Kowloon Lv. 5 com 3 PlatinumNumemon + 9 Tactician USBs: cerca de 48 mil EXP por luta, e as batalhas são rápidas.", "vreaper"),
    (19, None, "Nos andares altos do Tokyo Metropolitan Office aparece PlatinumNumemon selvagem (15.088 EXP) que pode dropar Tactician USB.", "draken70"),
]

_HM_TIPS = [
    (1, None, "A EXP de uma batalha é multiplicada por (PlatinumNumemon na equipe + 1) × (Tactician USBs equipados + 1). "
              "3 PlatinumNumemon com 9 Tactician USBs = ×40. Hard não dá EXP extra.", "jadebell"),
    (1, None, "Veemon com Function Call Lv. 2 puxa batalhas na hora: ótimo para ciclar.", "twinfinite"),
    (1, None, "Importar o save do Cyber Sleuth dá 1 Tactician USB no começo do jogo.", "jadebell"),
    (3, None, "Pegue 3 Tsumemon em Under Kowloon Lv. 1 (ou compre Kuramon no DigiMarket) e suba: Tsumemon → Keramon → PlatinumSukamon → "
              "Hackmon → PlatinumSukamon → Etemon → PlatinumNumemon. Para voltar a Hackmon é preciso ter visto um (Silver Cup do Offline Colosseum).",
     "jadebell"),
    (5, None, "Tactician USB pela DigiFarm: 2 Farm Expansion Plugins, 3 ou mais Developer Know-How (25.000 cada) e 9 Digimon Builder; "
              "Desenvolver na opção de 1.000 ienes e recarregar o save até vir o USB (vem 2 por vez).", "jadebell"),
    (8, 13, "Kowloon Lv. 5 abre no capítulo 8 e é o melhor lugar até o 14: com 3 PlatinumNumemon + 9 Tactician USBs rende 30-60 mil EXP por luta.",
     "vreaper"),
    (11, None, "No caso \"Territory Capture: Dust Alliance\" (capítulo 11) um PlatinumNumemon dropa Tactician USB.", "jadebell"),
    (12, None, "A partir do capítulo 12 dá para comprar PlatinumSukamon no DigiMarket (bônus de EXP menor que o PlatinumNumemon).", "vreaper"),
    (14, None, "Tokyo Metropolitan Office, andares 48F-49F: melhor lugar do capítulo 14 até o pós-jogo.", "jadebell"),
    (16, None, "Nakano Underpass tem a maior EXP (grupo com MetalSeadramon, Vikemon e MarineAngemon), mas o Access Point fica longe; "
               "fica prático no capítulo 18, quando o Wormmon abre um atalho.", "jadebell"),
    (17, None, "O Victory Uchida dá mais 1 Tactician USB no capítulo 17.", "jadebell"),
    (18, None, "Depois do capítulo 18 o DigiMarket vende PlatinumNumemon.", "vreaper"),
]

# Áreas que fecham por alguns capítulos: nome -> (primeiro capítulo fechado, último capítulo fechado)
_CS_CLOSED = {"Digital Space 05": (5, 13)}

# Escolha explícita de um guia para um intervalo de capítulos: (início, fim, área, fonte)
_CS_PICKS = [(4, 4, "Digital Space 05", "draken70")]
_HM_PICKS = [
    (8, 13, "Kowloon Lv. 5", "jadebell"),
    (14, 17, "Tokyo Metropolitan Office (48F-49F)", "jadebell"),
    (18, 19, "Nakano Underpass", "jadebell"),
]

STAGES = {"B": "Baby", "I": "In-Training", "R": "Rookie", "C": "Champion", "U": "Ultimate", "M": "Mega"}


def _parse(rows):
    out = []
    for name, chapter, enemies, note in rows:
        es = []
        for item in enemies.split(", "):
            n, st, exp = item.rsplit(":", 2)
            es.append({"name": n, "stage": STAGES[st], "exp": int(exp)})
        out.append({"name": name, "chapter": chapter, "enemies": es, "note": note})
    return out


GAMES = {
    "cyber_sleuth": {
        "title": "Cyber Sleuth",
        "chapters": 20,
        "source": "draken70",
        "areas": _parse(_CS),
        "tips": _CS_TIPS,
        "closed": _CS_CLOSED,
        "picks": _CS_PICKS,
    },
    "hackers_memory": {
        "title": "Hacker's Memory",
        "chapters": 18,
        "source": "jadebell",
        "areas": _parse(_HM),
        "tips": _HM_TIPS,
        "closed": {},
        "picks": _HM_PICKS,
    },
}
