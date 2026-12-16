"""Registro de jogos. Para adicionar um jogo, crie um subpacote com load() e make_rules() e registre aqui."""
from __future__ import annotations

from functools import cache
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


def load_rules(game: str, locks: tuple[str, ...] = ()):
    """Regras do jogo (implementam core.rules.GameRules).

    `locks`: travas ainda não liberadas pelo jogador (ex. "hackers_memory"). Os Digimons delas
    somem dos dados, então a busca nem digievolui nem devolve para eles."""
    d = load_game(game)  # valida o nome
    if not d.locked_ids(locks):
        return import_module(GAMES[game]).make_rules()
    return import_module(GAMES[game]).make_rules(_restricted(game, tuple(sorted(set(locks)))))


@cache
def _restricted(game: str, locks: tuple[str, ...]) -> GameData:
    # uma cópia só por combinação: os caches da busca ficam guardados nos dados e são reaproveitados
    d = load_game(game)
    return d.without(d.locked_ids(locks))


def locked_reason(game: str, name: str, locks: tuple[str, ...]) -> str | None:
    """Qual trava esconde este Digimon (None se ele está liberado ou nem existe)."""
    d = load_game(game)
    try:
        sid = d.by_name(name).id
    except KeyError:
        return None
    return next((lk for lk in locks if sid in d.locks.get(lk, ())), None)
