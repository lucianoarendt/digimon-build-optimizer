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


def _stats_treinados(res):
    return {k for s in res.steps for k in s.training}


def test_evitar_treino_no_digifarm():
    # Titamon: o caminho mais barato treina INT no DigiFarm
    alvo = D.by_name("Titamon").id
    livre = optimize(R, Query(target=alvo, step_cost=1000))
    assert _stats_treinados(livre) == {"int"}
    # evitando treino: acha outro caminho, sem treino nenhum, e mais caro
    sem = optimize(R, Query(target=alvo, step_cost=1000, avoid_training=True))
    assert _stats_treinados(sem) == set() and sem.total_cost > livre.total_cost
    # INT já está nos planos: volta a valer o caminho com treino de INT
    com_int = optimize(R, Query(target=alvo, step_cost=1000, avoid_training=True, training_ok=frozenset({"int"})))
    assert com_int.total_cost == livre.total_cost and _stats_treinados(com_int) <= {"int"}


def test_evitar_treino_impossivel_sugere_stats():
    from digimon_optimizer.core.search import training_unlocks

    # Lilithmon só sai treinando INT (o requisito dela não é alcançado só upando)
    q = Query(target=D.by_name("Lilithmon").id, avoid_training=True)
    assert optimize(R, q) is None
    assert training_unlocks(R, q) == ["int"]
    assert training_unlocks(R, Query(target=q.target)) == []  # sem a opção, nada a sugerir


def test_evitar_treino_rust_igual_python():
    import pytest

    from digimon_optimizer.core.fast import find_binary

    if not find_binary():
        pytest.skip("binário Rust não compilado")
    q = Query(target=D.by_name("Titamon").id, step_cost=1000, avoid_training=True)
    assert optimize(R, q, engine="python").total_cost == optimize(R, q, engine="rust").total_cost


def test_armor_abi_e_nivel_maximo():
    vee, gold = D.by_name("Veemon"), D.by_name("Guardromon (Gold)")
    flame, magna = D.by_name("Flamedramon"), D.by_name("Magnamon")
    assert flame.stage == magna.stage == "armor" and (flame.max_level, magna.max_level) == (30, 60)
    for lv in range(1, 100):
        # fórmulas de nível máximo do GameFAQs, que já somam a diferença entre os níveis base
        def total(a, b, evo, lv=lv):
            return b.max_level - a.max_level + R.extra_max_level_gain(a, b, lv, evo)
        assert total(vee, flame, True) == (lv + 135) // 5
        assert total(vee, magna, True) == (lv + 285) // 5
        assert total(gold, magna, True) == (lv + 190) // 5
        assert total(flame, vee, False) == (lv - 130) // 10
        assert total(magna, vee, False) == (lv - 430) // 10
        assert total(magna, gold, False) == (lv - 345) // 10
        assert R.abi_gain(vee, magna, lv, True) == 2 + lv // 10 and R.abi_gain(magna, vee, lv, False) == 4 + lv // 5
        assert R.abi_gain(gold, magna, lv, True) == lv // 10 and R.abi_gain(magna, gold, lv, False) == 1 + lv // 5


def test_rust_matches_python_com_armor():
    import pytest

    from digimon_optimizer.core.fast import find_binary

    if not find_binary():
        pytest.skip("binário Rust não compilado")
    q = Query(target=D.by_name("Flamedramon").id, target_abi=20, step_cost=1000, special_kinds=frozenset({"item"}))
    assert optimize(R, q, engine="python").total_cost == optimize(R, q, engine="rust").total_cost


def _confere_caminho(rules, q, res):
    """Refaz o caminho pelas regras do jogo: níveis, ABI exigido, trocas que existem, skills e ABI final."""
    d = rules.data
    abi, extra, skills = q.start_abi, 0, set()
    for i, s in enumerate(res.steps):
        sp = d.species[s.species]
        assert 1 <= s.level <= rules.max_level(sp, extra)
        skills |= {k for k, lv in sp.skills.items() if lv <= s.level}
        if s.action == "finish":
            assert i == len(res.steps) - 1 and s.species == q.target
            break
        tgt = d.species[s.to]
        evo = s.action == "evolve"
        assert s.to in (sp.evolves_to if evo else sp.evolves_from) and res.steps[i + 1].species == s.to
        if evo:
            assert abi >= tgt.requirements.get("abi", 0) and s.level >= tgt.requirements.get("level", 1)
            assert tgt.cam_required <= res.cam_limit
        abi = min(rules.abi_cap, abi + rules.abi_gain(sp, tgt, s.level, evo))
        extra = min(rules.max_extra, extra + rules.extra_max_level_gain(sp, tgt, s.level, evo))
    assert abi >= q.target_abi and set(q.skills) <= skills


def test_menos_digimons_diferentes_com_as_mesmas_batalhas_e_trocas(monkeypatch):
    import pytest

    from digimon_optimizer.core.fast import find_binary

    if not find_binary():
        pytest.skip("binário Rust não compilado")
    hm = load_rules("cyber_sleuth_ce", ())
    # a primeira é a busca do dono que mostrou o problema: 31 batalhas e 35 trocas passando por 26 Digimons
    casos = [
        ("Lilithmon", ["Character Reversal", "Acceleration Boost", "Spirit Drain", "Mental Charge Field",
                       "Power Energy III"], 76320, True, 20),
        ("Lilithmon", [], 45000, True, 9),
        ("Greymon", [], 45000, True, 7),
        ("Greymon", [], 45000, False, 7),  # upar o alvo no fim também gasta batalhas
    ]
    for alvo, skills, epb, livre, maximo in casos:
        q = Query(target=hm.data.by_name(alvo).id, skills=tuple(hm.data.skill_id(s) for s in skills), target_abi=200,
                  cam_max=0, exp_per_battle=epb, special_kinds=frozenset({"item", "mode", "hm"}),
                  avoid_training=True, training_ok=frozenset({"int"}), free_target_leveling=livre)
        monkeypatch.setenv("DBO_NO_SIMPLIFY", "1")
        antes = optimize(hm, q, engine="rust")
        monkeypatch.delenv("DBO_NO_SIMPLIFY")
        depois = optimize(hm, q, engine="rust")
        _confere_caminho(hm, q, depois)
        assert (depois.battles, depois.transformations) == (antes.battles, antes.transformations)
        n_antes, n_depois = (len({s.species for s in r.steps}) for r in (antes, depois))
        assert n_depois <= maximo < n_antes, (alvo, n_antes, n_depois)
