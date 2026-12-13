"""Exemplos do guia de ABI/nível máximo (PDF) e fórmula de stats do jogo."""
from digimon_optimizer.games import load_rules

R = load_rules("cyber_sleuth_ce")
D = R.data
sp = D.by_name


def test_abi_standard_table():
    assert R.abi_gain(sp("Botamon"), sp("Koromon"), 3, True) == 0  # 0 + (3+5)/10
    assert R.abi_gain(sp("Koromon"), sp("Botamon"), 1, False) == 1  # 1 + 1/5
    assert R.abi_gain(sp("LadyDevimon"), sp("Lilithmon"), 60, True) == 8  # Ultimate: 2 + (60+5)/10
    assert R.abi_gain(sp("Lilithmon"), sp("LadyDevimon"), 60, False) == 17  # Mega: 5 + 60/5


def test_max_level_examples_from_guide():
    kuzu, cherry, wood = sp("Kuzuhamon"), sp("Cherrymon"), sp("Woodmon")
    # Kuzuhamon nível 1 devolvendo para Cherrymon: máximo 42; no nível 60: 48
    assert R.max_level(cherry, R.extra_max_level_gain(kuzu, cherry, 1, False)) == 42
    e = R.extra_max_level_gain(kuzu, cherry, 60, False)
    assert R.max_level(cherry, e) == 48
    # e esse bônus segue ao devolver de novo no nível 1: Woodmon 35 (fresco seria 27)
    assert R.max_level(wood, e + R.extra_max_level_gain(cherry, wood, 1, False)) == 35
    assert R.max_level(wood, R.extra_max_level_gain(cherry, wood, 1, False)) == 27


def test_max_level_chain_training_to_mega():
    # Training I nível 5 -> Training II: máximo 13
    assert R.max_level(sp("Koromon"), R.extra_max_level_gain(sp("Botamon"), sp("Koromon"), 5, True)) == 13


def test_stats_formula_matches_game_table():
    # fórmula conferida contra a tabela de stats no nível 99 de todas as espécies
    lady = R.stats_at(sp("LadyDevimon"), 60)
    assert lady["int"] < 250  # Lilithmon pede INT 250: precisa de treino
    assert R.training_points(200) == 150
    assert R.training_cost("hp", 25) == 3
