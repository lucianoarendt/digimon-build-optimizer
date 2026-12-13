from fastapi.testclient import TestClient

from digimon_optimizer.web.app import app

client = TestClient(app)


def test_lists():
    sp = client.get("/api/cyber_sleuth_ce/species").json()
    assert any(s["name"] == "Lilithmon" for s in sp)
    assert "Spirit Drain" in client.get("/api/cyber_sleuth_ce/skills").json()
    assert client.get("/").status_code == 200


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
