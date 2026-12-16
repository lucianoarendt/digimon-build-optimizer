from digimon_optimizer.games import load_game

GAME = load_game("cyber_sleuth_ce")


def test_species_count_and_stages():
    assert len(GAME.species) >= 341
    assert {s.stage for s in GAME.species.values()} <= set(GAME.stages)


def test_edges_are_symmetric():
    for s in GAME.species.values():
        for n in s.evolves_to:
            assert s.id in GAME.species[n].evolves_from


def test_lilithmon_example():
    lilith = GAME.by_name("Lilithmon")
    assert lilith.stage == "mega"
    assert lilith.requirements == {"level": 60, "sp": 200, "int": 250, "spd": 130, "abi": 80}
    assert {GAME.species[p].name for p in lilith.evolves_from} == {"Lilamon", "LadyDevimon"}
    assert lilith.skills[GAME.skill_id("Spirit Drain")] == 35


def test_target_skills_exist_somewhere():
    for name in ["Acceleration Boost", "Mental Charge", "Safety Guard", "Spirit Drain"]:
        sid = GAME.skill_id(name)
        assert any(sid in s.skills for s in GAME.species.values())


def test_exp_curves_are_cumulative():
    # A curva 5 do próprio jogo não é monotônica (níveis 20-21); só os Digimon NX,
    # que não têm evoluções, usam essa curva.
    for cid, curve in GAME.exp_curves.items():
        if cid == "5":
            continue
        assert curve[0] == 0
        assert all(a < b for a, b in zip(curve, curve[1:], strict=False))
    assert GAME.exp_to_level(GAME.by_name("Lilithmon"), 1) == 0


def test_every_skill_has_an_icon_kind():
    from pathlib import Path

    from digimon_optimizer.games.cyber_sleuth_ce import load

    d = load()
    assert set(d.skill_kinds) == set(d.skills)
    img = Path(__file__).resolve().parents[1] / "src/digimon_optimizer/web/static/img/skill"
    for kind in set(d.skill_kinds.values()):
        assert (img / f"{kind}.webp").exists(), kind
    by_name = {d.skills[k]: v for k, v in d.skill_kinds.items()}
    assert by_name["Burst Flame I"] == "fire"
    assert by_name["Final Heal"] == "heal"
    assert by_name["Mental Charge"] == "buff"
    assert by_name["Attack Break Field"] == "debuff"
