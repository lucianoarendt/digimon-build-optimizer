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
