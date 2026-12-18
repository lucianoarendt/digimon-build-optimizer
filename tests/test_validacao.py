"""Entradas fora do limite ou quebradas: a API responde 422 com uma frase legível (PT e EN), nunca a lista
crua do pydantic, que o site mostrava como "Erro: [object Object]". E valores grandes que fazem sentido
(EXP por batalha acima da maior subida) funcionam e dão o mesmo resultado."""
import pytest
from fastapi.testclient import TestClient

from digimon_optimizer.core.fast import find_binary
from digimon_optimizer.web.app import _max_level_exp, app

client = TestClient(app)
OPT = "/api/cyber_sleuth_ce/optimize"
rust = pytest.mark.skipif(not find_binary(), reason="binário Rust não compilado")


def _erro(r, lang="pt"):
    assert r.status_code == 422, r.text
    d = r.json()
    assert isinstance(d["detail"], str) and d["detail"] and "[object" not in d["detail"]
    return d


@rust
@pytest.mark.parametrize("epb", [100_000_000, 1_000_000_000])
def test_exp_por_batalha_gigante_funciona(epb):
    # o caso relatado: 100.000.000 dava "Erro: [object Object]"
    base = {"target": "Lilithmon", "skills": ["Spirit Drain"], "target_abi": 50, "step_cost": 0}
    teto = client.post(OPT, json={**base, "exp_per_battle": _max_level_exp("cyber_sleuth_ce")}).json()
    r = client.post(OPT, json={**base, "exp_per_battle": epb})
    assert r.status_code == 200 and r.json()["found"]
    for k in ("battles", "total_exp", "transformations", "steps", "graph"):
        assert r.json()[k] == teto[k]


@rust
@pytest.mark.parametrize("target", ["Lilithmon", "Alphamon", "Omnimon"])
def test_exp_por_batalha_minima_sem_estouro(target):
    # com 1 EXP por batalha o custo do Rust fica enorme (batalhas * 10^12): não pode estourar o u64
    body = {"target": target, "target_abi": 200, "exp_per_battle": 1, "count_target_leveling": True,
            "special_kinds": ["item", "dna", "mode"], "hackers_memory": True}
    d = client.post(OPT, json=body).json()
    assert d["found"] and d["battles"] == d["total_exp"]


def test_limite_de_exp_por_batalha_e_o_maior_da_curva():
    assert _max_level_exp("cyber_sleuth_ce") == 6_900_000


# (campo, valor, trecho esperado em PT, trecho esperado em EN)
CASOS = [
    ("exp_per_battle", 1_000_000_001, '"EXP por batalha" pode ser no máximo 1.000.000.000',
     '"EXP per battle" can be at most 1,000,000,000'),
    ("exp_per_battle", -1, '"EXP por batalha" precisa ser no mínimo 0', '"EXP per battle" must be at least 0'),
    ("exp_per_battle", 10**30, "no máximo", "at most"),
    ("exp_per_battle", 45000.5, "número inteiro", "whole number"),
    ("exp_per_battle", "muito", "número inteiro", "whole number"),
    ("exp_per_battle", None, "número inteiro", "whole number"),  # Infinity no navegador vira null
    ("target_abi", 201, '"ABI mínimo no final" pode ser no máximo 200', '"Minimum ABI at the end" can be at most 200'),
    ("target_abi", -5, "no mínimo 0", "at least 0"),
    ("start_abi", 999, '"ABI atual" pode ser no máximo 200', '"Current ABI" can be at most 200'),
    ("cam_max", 101, "no máximo 100", "at most 100"),
    ("cam_max", -1, "no mínimo 0", "at least 0"),
    ("cam_max", 1.5, "número inteiro", "whole number"),
    ("step_cost", 1_000_001, "no máximo 1.000.000", "at most 1,000,000"),
    ("step_cost", -1000, "no mínimo 0", "at least 0"),
    ("skills", ["Spirit Drain"] * 20, "no máximo 19 itens", "at most 19 items"),
    ("skills", "Spirit Drain", "valor inválido", "invalid value"),
    ("special_kinds", ["quest"], 'não aceita o valor "quest"', 'doesn\'t accept the value "quest"'),
    ("hackers_memory", "talvez", "verdadeiro ou falso", "true or false"),
]


@pytest.mark.parametrize("campo,valor,pt,en", CASOS, ids=[f"{c[0]}={c[1]!r}"[:40] for c in CASOS])
def test_campo_invalido_da_mensagem_legivel(campo, valor, pt, en):
    body = {"target": "Lilithmon", campo: valor}
    d = _erro(client.post(OPT, json=body))
    assert pt in d["detail"] and d["field"] == campo
    assert en in _erro(client.post(OPT + "?lang=en", json=body))["detail"]


@rust
@pytest.mark.parametrize("campo,valor", [
    ("target_abi", 200), ("start_abi", 200), ("cam_max", 100), ("step_cost", 1_000_000),
    ("exp_per_battle", 1), ("target_abi", 0), ("cam_max", 0), ("step_cost", 0),
])
def test_limites_validos_passam(campo, valor):
    r = client.post(OPT, json={"target": "Lilithmon", campo: valor})
    assert r.status_code == 200 and "found" in r.json()


def test_varios_erros_numa_frase_so():
    d = _erro(client.post(OPT, json={"target": "Lilithmon", "target_abi": 300, "cam_max": 500}))
    assert "ABI mínimo no final" in d["detail"] and "CAM máximo" in d["detail"]


def test_pedido_sem_alvo_ou_quebrado():
    assert 'Preencha "Digimon alvo"' in _erro(client.post(OPT, json={}))["detail"]
    r = client.post(OPT + "?lang=en", content=b"{nope", headers={"Content-Type": "application/json"})
    assert _erro(r)["detail"] == "The request isn't valid JSON."
    assert _erro(client.post(OPT, json=[1, 2]))["field"] is None


def test_idioma_pelo_cookie():
    c = TestClient(app, cookies={"lang": "en"})
    d = _erro(c.post(OPT, json={"target": "Lilithmon", "cam_max": 101}))
    assert "at most 100" in d["detail"]


@pytest.mark.parametrize("q,pt,en", [
    ("chapter=0", '"Capítulo" precisa ser no mínimo 1', '"Chapter" must be at least 1'),
    ("chapter=31", "no máximo 30", "at most 30"),
    ("chapter=abc", "número inteiro", "whole number"),
    ("chapter=5&platinum_numemon=4", '"PlatinumNumemon na equipe" pode ser no máximo 3', "at most 3"),
    ("chapter=5&tactician_usbs=-1", "no mínimo 0", "at least 0"),
    ("chapter=5&top=0", "no mínimo 1", "at least 1"),
    ("", 'Preencha "Capítulo"', 'Fill in "Chapter"'),
])
def test_onde_upar_mensagens(q, pt, en):
    assert pt in _erro(client.get(f"/api/grinding/cyber_sleuth?{q}"))["detail"]
    assert en in _erro(client.get(f"/api/grinding/cyber_sleuth?{q}&lang=en"))["detail"]


def test_recomendar_skills_mensagens():
    url = "/api/cyber_sleuth_ce/recommend-skills"
    assert 'Preencha "Digimon"' in _erro(client.post(url, json={}))["detail"]
    preset = {"id": "x", "name": "", "skills": []}
    assert "não pode ficar vazio" in _erro(client.post(url, json={"digimon": "Lilithmon", "presets": [preset]}))["detail"]
    preset = {"id": "x", "name": "a" * 81, "skills": []}
    en = _erro(client.post(url + "?lang=en", json={"digimon": "Lilithmon", "presets": [preset]}))["detail"]
    assert en == '"Preset name" takes at most 80 characters.'
