from fastapi.testclient import TestClient

from digimon_optimizer.grinding import GAMES, multiplier, recommend
from digimon_optimizer.web.app import app

client = TestClient(app)


def test_multiplier():
    assert multiplier() == 1
    assert multiplier(1, 3) == 8
    assert multiplier(3, 9) == 40


def test_only_unlocked_areas_and_ranking():
    for game, g in GAMES.items():
        for ch in range(1, g["chapters"] + 2):
            r = recommend(game, ch, top=50)
            assert all(a["chapter"] <= ch for a in r["areas"])
            rest = [a for a in r["areas"] if not a["pick"]]
            assert [a["avg_exp"] for a in rest] == sorted((a["avg_exp"] for a in rest), reverse=True)


def test_guide_picks():
    assert recommend("cyber_sleuth", 4)["areas"][0]["name"] == "Digital Space 05"
    # o caso fecha a área até o capítulo 14
    assert all(a["name"] != "Digital Space 05" for a in recommend("cyber_sleuth", 8, top=50)["areas"])
    assert recommend("hackers_memory", 8)["areas"][0]["name"] == "Kowloon Lv. 5"
    assert recommend("hackers_memory", 14)["areas"][0]["name"].startswith("Tokyo Metropolitan Office")
    assert recommend("hackers_memory", 19)["areas"][0]["name"] == "Nakano Underpass"


def test_rare_enemies_do_not_inflate_average():
    a = next(a for a in recommend("cyber_sleuth", 19, 3, 9)["areas"] if a["name"] == "Tokyo Metropolitan Office")
    assert [e["name"] for e in a["rare"]] == ["PlatinumNumemon"]
    assert a["max_exp"] == 2092 and a["max_exp_setup"] == 2092 * 40


def test_api():
    assert {g["id"] for g in client.get("/api/grinding").json()} == {"cyber_sleuth", "hackers_memory"}
    r = client.get("/api/grinding/hackers_memory", params={"chapter": 8, "platinum_numemon": 3, "tactician_usbs": 9})
    assert r.status_code == 200 and r.json()["multiplier"] == 40
    assert client.get("/api/grinding/cyber_sleuth", params={"chapter": 22}).status_code == 400
    assert client.get("/api/grinding/time_stranger", params={"chapter": 1}).status_code == 404
