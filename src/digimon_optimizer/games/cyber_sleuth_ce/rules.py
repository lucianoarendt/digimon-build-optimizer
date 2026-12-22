"""Mecânicas do Cyber Sleuth CE.

Fontes: guia de ABI de Karyu Endan, guia de nível máximo e guia de treino do DigiFarm
(PDF enviado pelo Luciano), e as tabelas do jogo. Detalhes em docs/regras-cyber-sleuth.md.
"""
from __future__ import annotations

from digimon_optimizer.core.models import GameData, Species
from digimon_optimizer.core.rules import STATS

STAGE = {"baby": 0, "in_training": 1, "rookie": 2, "champion": 3, "ultimate": 4, "mega": 5, "ultra": 6, "armor": 7}

# Tabela padrão (um estágio acima/abaixo): (constante, soma 5 antes de dividir por 10?)
EVOLVE = {0: (0, True), 1: (1, False), 2: (1, True), 3: (2, False), 4: (2, True), 5: (3, False)}
DEVOLVE = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}
# Casos especiais (estágio de origem, estágio de destino, sentido "evolução") -> (constante para frente, +5?, constante para trás)
SPECIAL = {
    (2, 2): (0, False, 0),  # Sistermon B -> Awake
    (3, 3): (0, False, 0),  # Sistermon C -> Awake
    (5, 5): (0, False, 0),  # Burst Modes, Beelzemon BM, ...
    (3, 5): (4, False, 9),  # GoldNumemon -> PlatinumNumemon
    (2, 4): (3, True, 7),  # Lucemon C -> Lucemon FM
    (4, 6): (5, False, 11),  # Lucemon FM -> Lucemon SM
    (2, 5): (6, False, 12),  # Shoutmon -> OmniShoutmon, Hackmon -> Jesmon
    (2, 7): (2, False, 4),  # Veemon -> Flamedramon/Magnamon, Terriermon -> Rapidmon (Armor)
    (3, 7): (0, False, 1),  # Guardromon (Gold) -> Magnamon/Rapidmon (Armor)
}
# Nível máximo: bônus fixo por troca, indexado pelo estágio ATUAL.
GEN_UP = {0: 3, 1: 6, 2: 9, 3: 12, 4: 15, 5: 18, 6: 18}
GEN_DOWN = {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3}
DEVOLVE_PLUS5 = {1, 3, 5}  # Training II, Champion e Mega somam 5 ao nível antes de dividir por 10
# Armor (docs/regras-cyber-sleuth.md): estágio do outro lado -> bônus ao digievoluir; (bônus, X) ao devolver.
ARMOR_UP = {2: 12, 3: 3}
ARMOR_DOWN = {2: (2, 0), 3: (0, 5)}


class CyberSleuthRules:
    abi_cap = 200
    level_cap = 99
    max_learned_skills = 20
    max_equipped_skills = 6
    max_extra = 99  # acima disso todo estágio já fica no nível 99

    def __init__(self, data: GameData):
        self.data = data

    def abi_gain(self, cur: Species, tgt: Species, level: int, evolving: bool) -> int:
        a, b = STAGE[cur.stage], STAGE[tgt.stage]
        lo, hi = (a, b) if evolving else (b, a)
        if (lo, hi) in SPECIAL:
            fwd, plus5, back = SPECIAL[(lo, hi)]
            if evolving:
                return fwd + ((level + 5) // 10 if plus5 else level // 10)
            return back + level // 5
        if evolving:
            const, plus5 = EVOLVE.get(a, (0, False))
            return const + ((level + 5) // 10 if plus5 else level // 10)
        return DEVOLVE.get(a, 0) + level // 5

    def extra_max_level_gain(self, cur: Species, tgt: Species, level: int, evolving: bool) -> int:
        a = STAGE[cur.stage]
        if "armor" in (cur.stage, tgt.stage):
            if evolving:
                return level // 5 + ARMOR_UP[a]
            bonus, x = ARMOR_DOWN[STAGE[tgt.stage]]
            return (level + x) // 10 + bonus
        if evolving:
            return level // 5 + GEN_UP[a]
        x = 5 if a in DEVOLVE_PLUS5 else 0
        return (level + x) // 10 + GEN_DOWN.get(a, 0)

    def max_level(self, species: Species, extra: int) -> int:
        return min(self.level_cap, species.max_level + extra)

    def stats_at(self, species: Species, level: int) -> dict[str, int]:
        growth = self.data.growth[species.growth_type]
        out = {}
        for i, stat in enumerate(STATS):
            v = (species.base_stats[i] + growth[i] * (level - 1)) // 100
            out[stat] = v * 10 if stat == "hp" else v
        return out

    def training_points(self, abi: int) -> int:
        return abi // 2 + 50

    def training_cost(self, stat: str, deficit: int) -> int:
        return -(-deficit // 10) if stat == "hp" else deficit
