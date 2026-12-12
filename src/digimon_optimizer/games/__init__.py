"""Registro de jogos. Para adicionar um jogo, crie um subpacote com load() e registre aqui."""
from __future__ import annotations

from importlib import import_module

from digimon_optimizer.core.models import GameData

GAMES = {
    "cyber_sleuth_ce": "digimon_optimizer.games.cyber_sleuth_ce",
}


def load_game(game: str) -> GameData:
    try:
        module = import_module(GAMES[game])
    except KeyError:
        raise KeyError(f"Jogo desconhecido: {game}. Disponíveis: {', '.join(GAMES)}") from None
    return module.load()
