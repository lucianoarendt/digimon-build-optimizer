from digimon_optimizer.core.search import Query, optimize
from digimon_optimizer.games import load_rules

R = load_rules("cyber_sleuth_ce")
D = R.data


def test_single_skill_on_rookie_line():
    q = Query(target=D.by_name("Greymon").id, skills=(D.skill_id("Acceleration Boost"),))
    res = optimize(R, q)
    assert res is not None
    assert res.steps[-1].species == D.by_name("Greymon").id
    assert res.steps[-1].action == "finish"
    assert D.skill_id("Acceleration Boost") in {k for s in res.steps for k in s.learned}
    # custo = soma das EXP de cada passo
    assert res.total_exp == sum(s.exp for s in res.steps)


def test_cam_limit_is_raised_when_mandatory():
    # Seraphimon exige CAM 50 e não tem evolução depois dela, então não dá para chegar devolvendo
    q = Query(target=D.by_name("Seraphimon").id, cam_max=0)
    res = optimize(R, q)
    assert res is not None
    assert res.cam_limit == 50
    assert res.cam_used == 50
    assert any("subiu" in w for w in res.warnings)


def test_start_species_and_abi_goal():
    q = Query(target=D.by_name("Greymon").id, start=(D.by_name("Agumon").id,), start_abi=10, target_abi=20)
    res = optimize(R, q)
    assert res is not None
    assert res.steps[0].species == D.by_name("Agumon").id
    assert res.steps[-1].abi_after >= 20


def test_rust_matches_python():
    import pytest

    from digimon_optimizer.core.fast import find_binary

    if not find_binary():
        pytest.skip("binário Rust não compilado")
    for target, skills, abi, step in [
        ("Greymon", ["Acceleration Boost"], 30, 1000),
        ("Garudamon", ["Spirit Drain", "Mental Charge"], 40, 0),
    ]:
        q = Query(target=D.by_name(target).id, skills=tuple(D.skill_id(s) for s in skills),
                  target_abi=abi, step_cost=step)
        assert optimize(R, q, engine="python").total_cost == optimize(R, q, engine="rust").total_cost


def test_battles_mode():
    import pytest

    from digimon_optimizer.core.fast import find_binary

    if not find_binary():
        pytest.skip("binário Rust não compilado")
    q = Query(target=D.by_name("Greymon").id, skills=(D.skill_id("Acceleration Boost"),), exp_per_battle=5000)
    res = optimize(R, q, engine="rust")
    assert res.battles == sum(-(-s.exp // 5000) for s in res.steps)


def test_free_target_leveling():
    # MarineAngemon aprende Final Aura (65) e Safety Guard (80) upando: de graça por padrão
    m = D.by_name("MarineAngemon")
    sk = tuple(D.skill_id(s) for s in ["Final Aura", "Safety Guard"])
    free = optimize(R, Query(target=m.id, skills=sk))
    paid = optimize(R, Query(target=m.id, skills=sk, free_target_leveling=False))
    assert free.steps[-1].exp == 0
    assert free.total_exp < paid.total_exp
    assert set(free.steps[-1].learned) == set(sk)


def test_final_abi_is_not_capped_at_highest_requirement():
    # o maior ABI exigido por uma digievolução é 120, mas o ABI real vai até 200 no Complete Edition
    q = Query(target=D.by_name("Greymon").id, start=(D.by_name("Agumon").id,), start_abi=150)
    res = optimize(R, q)
    assert res is not None
    assert res.steps[-1].abi_after > 150
    assert all(s.abi_after <= 200 for s in res.steps)


def test_special_kinds_separados():
    # Paildramon só sai por DNA (ou devolvendo do Imperialdramon DM, que pede Mode Change): só item não basta
    alvo = D.by_name("Paildramon").id
    assert optimize(R, Query(target=alvo, special_kinds=frozenset({"item"}))) is None
    res = optimize(R, Query(target=alvo, special_kinds=frozenset({"dna"})))
    assert res is not None and res.steps[-1].species == alvo
    # a opção geral continua liberando tudo
    assert optimize(R, Query(target=alvo, allow_special=True)) is not None
