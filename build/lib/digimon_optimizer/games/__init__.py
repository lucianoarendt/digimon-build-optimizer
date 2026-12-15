"""Registro de jogos. Para adicionar um jogo, crie um subpacote com load() e make_rules() e registre aqui."""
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


def load_rules(game: str):
    """Regras do jogo (implementam core.rules.GameRules)."""
    load_game(game)  # valida o nome
    return import_module(GAMES[game]).make_rules()
