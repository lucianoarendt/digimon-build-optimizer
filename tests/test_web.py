from fastapi.testclient import TestClient

from digimon_optimizer.web.app import app

client = TestClient(app)


def test_lists():
    sp = client.get("/api/cyber_sleuth_ce/species").json()
    assert any(s["name"] == "Lilithmon" for s in sp)
    assert "Spirit Drain" in client.get("/api/cyber_sleuth_ce/skills").json()
    assert client.get("/").status_code == 200
    assert client.get("/otimizador").status_code == 200
    assert client.get("/onde-upar").status_code == 200
    r = client.get("/?alvo=Lilithmon", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/otimizador?alvo=Lilithmon"


def test_optimize_and_graph():
    r = client.post("/api/cyber_sleuth_ce/optimize", json={
        "target": "Greymon", "skills": ["Acceleration Boost"], "target_abi": 20, "step_cost": 0,
    })
    assert r.status_code == 200
    d = r.json()
    assert d["found"]
    names = {n["name"] for n in d["graph"]["nodes"]}
    assert "Greymon" in names
    assert any(n.get("target") for n in d["graph"]["nodes"])
    # o farm de ABI aparece como ida e volta no grafo
    assert any(e["a_to_b"] and e["b_to_a"] for e in d["graph"]["edges"])
    assert d["steps"][-1]["action"] == "finish"


def test_bad_input():
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Naomon"})
    assert r.status_code == 400
    assert client.post("/api/outro_jogo/optimize", json={"target": "Agumon"}).status_code == 404


def test_evolution_tree():
    assert client.get("/arvore").status_code == 200
    d = client.get("/api/cyber_sleuth_ce/evolutions").json()
    sp = d["species"]
    lil = next(s for s in sp.values() if s["name"] == "Lilithmon")
    assert lil["requirements"]["abi"] == 80
    assert {sp[i]["name"] for i in lil["from"]} >= {"Lilamon"}
    assert any(n == "Spirit Drain" for n, _ in lil["skills"])
    # as ligações são consistentes nos dois sentidos
    for sid, s in sp.items():
        for t in s["to"]:
            assert sid in sp[t]["from"], (s["name"], sp[t]["name"])
    assert client.get("/api/outro_jogo/evolutions").status_code == 404


def test_recommend_skills():
    assert client.get("/skills").status_code == 200
    assert "Character Reversal" in client.get("/api/skill-presets").json()["todos"]
    d = client.post("/api/cyber_sleuth_ce/recommend-skills", json={"digimon": "Lilithmon"}).json()
    assert d["role"] == "magico"
    names = [x["skill"] for x in d["skills"]]
    assert names[0] == "Character Reversal" and "Spirit Drain" in names and "Physical Drain" not in names
    assert sum(x["equip"] for x in d["skills"]) <= d["slots"]
    # suporte físico leva Physical Drain e não Spirit Drain
    d = client.post("/api/cyber_sleuth_ce/recommend-skills",
                    json={"digimon": "WarGreymon", "role": "suporte"}).json()
    names = [x["skill"] for x in d["skills"]]
    assert "Physical Drain" in names and "Spirit Drain" not in names and "Acceleration Boost" not in names
    # preset do usuário substitui o padrão
    d = client.post("/api/cyber_sleuth_ce/recommend-skills",
                    json={"digimon": "WarGreymon", "presets": {"todos": [], "fisico": ["Dispel"]}}).json()
    assert [x["skill"] for x in d["skills"]] == ["Dispel"]
    r = client.post("/api/cyber_sleuth_ce/recommend-skills", json={"digimon": "WarGreymon", "presets": {"todos": ["Xyz"]}})
    assert r.status_code == 400


def test_cam_default_zero_has_no_warning():
    # Seraphimon exige CAM 50: partindo do padrão 0 o limite sobe sem aviso; com outro limite o aviso continua
    d = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Seraphimon"}).json()
    assert d["found"] and d["cam_used"] == 50 and d["warnings"] == []
    d = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Seraphimon", "cam_max": 10}).json()
    assert any("subiu" in w for w in d["warnings"])


def test_pages_answer_head_for_link_previews():
    for path in ["/", "/otimizador", "/onde-upar", "/arvore", "/skills"]:
        assert client.head(path).status_code == 200
