"""Interface das regras de um jogo. O A* só conversa com o jogo por aqui."""
from __future__ import annotations

from typing import Protocol

from digimon_optimizer.core.models import GameData, Species

STATS = ("hp", "sp", "atk", "def", "int", "spd")


class GameRules(Protocol):
    data: GameData
    abi_cap: int
    level_cap: int
    max_learned_skills: int  # inclui signatures
    max_equipped_skills: int  # inclui signatures
    max_extra: int  # teto do bônus de nível máximo acumulado

    def abi_gain(self, cur: Species, tgt: Species, level: int, evolving: bool) -> int:
        """ABI ganho ao trocar de cur para tgt no nível `level`."""

    def extra_max_level_gain(self, cur: Species, tgt: Species, level: int, evolving: bool) -> int:
        """Quanto o bônus de nível máximo acumulado cresce nesta troca."""

    def max_level(self, species: Species, extra: int) -> int:
        """Nível máximo efetivo de uma espécie com o bônus acumulado `extra`."""

    def stats_at(self, species: Species, level: int) -> dict[str, int]:
        """Stats ganhos só upando (sem treino, equipamento ou personalidade)."""

    def training_points(self, abi: int) -> int:
        """Pontos de treino disponíveis no DigiFarm com este ABI."""

    def training_cost(self, stat: str, deficit: int) -> int:
        """Pontos de treino para cobrir um déficit de stat."""
