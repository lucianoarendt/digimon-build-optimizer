"""Field Guide: leitura do save (com um save falso, cifrado pelos testes) e o jeito de conseguir cada Digimon."""
import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from digimon_optimizer import field_guide
from digimon_optimizer.games import load_game
from digimon_optimizer.games.cyber_sleuth_ce import save
from digimon_optimizer.web.app import app

client = TestClient(app)
GAME = "cyber_sleuth_ce"
JS = Path(__file__).resolve().parents[1] / "src/digimon_optimizer/web/static/fieldguide.js"


def _fake_save() -> bytes:
    """Save decifrado com: Field Guide (2 obtido, 3 só visto), scan 4 = 150%, e dois Digimon (espécies 7 e 9)."""
    b = bytearray(save.SIZE)
    for i, (sid, st) in enumerate([(2, 3), (3, 1), (4, 0)]):
        struct.pack_into("<II", b, save.FIELD_GUIDE + 8 * i, sid, st)
    for i, (sid, pct) in enumerate([(2, 200), (4, 150)]):
        struct.pack_into("<HH", b, save.SCAN + 4 * i, sid, pct)
    for k, sid in enumerate([7, 9]):
        o = save.DIGIMON + k * save.DIGIMON_SIZE
        b[o] = 1
        struct.pack_into("<I", b, o + 0x10, sid)
        b[o + 0x20:o + 0x25] = b"Teste"
    return bytes(b)


def test_encrypt_decrypt_roundtrip():
    plain = _fake_save()
    enc = save.encrypt(plain)
    assert enc != plain
    assert save.decrypt(enc) == plain
    info = save.read(enc)
    assert info.obtained == {2} and info.seen == {2, 3}
    assert info.scan == {2: 200, 4: 150}
    assert info.owned == [(7, "Teste"), (9, "Teste")]


def test_parse_rejects_other_files():
    with pytest.raises(ValueError):
        save.parse(b"\0" * 784)
    with pytest.raises(ValueError):
        save.parse(bytes(save.SIZE))


@pytest.mark.skipif(not shutil.which("node"), reason="sem Node.js")
def test_js_reader_matches_python(tmp_path):
    """O leitor do navegador (fieldguide.js) decifra e lê igual ao save.py."""
    enc = save.encrypt(_fake_save())
    (tmp_path / "save.bin").write_bytes(enc)
    runner = tmp_path / "run.js"
    runner.write_text("""
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const part = src.match(/const SIZE[\\s\\S]*?\\n  \\/\\/ ---------- carregar/)[0].replace("// ---------- carregar", "");
const { decrypt, parse } = new Function(`return (() => { ${part}; return { decrypt, parse }; })()`)();
const out = parse(decrypt(fs.readFileSync(process.argv[3])));
console.log(JSON.stringify(out));
""")
    res = subprocess.run(["node", str(runner), str(JS), str(tmp_path / "save.bin")],
                         capture_output=True, text=True, check=True)
    out = json.loads(res.stdout)
    assert out == {"obtained": [2], "seen": [3], "scan": {"2": 200, "4": 150}, "owned": [7, 9]}


def test_plan_categories():
    d = load_game(GAME)
    by = {s.name: s.id for s in d.species.values()}
    everything = {e["id"] for e in d.field_guide}
    # tem tudo menos Andromon (chega pelo Guardromon que ele tem), Ikkakumon (scan 200%) e Omnimon (DNA)
    missing = {by["Andromon"], by["Ikkakumon"], by["Omnimon"]}
    owned = {by["Guardromon"]}
    r = field_guide.plan(GAME, everything - missing, {by["Ikkakumon"]: 200}, owned)
    how = {m["name"]: m for m in r["missing"]}
    assert r["total"] == r["obtained"] + 3
    assert how["Ikkakumon"]["how"] == "convert"
    a = how["Andromon"]
    assert a["how"] == "path" and a["origin"] == by["Guardromon"]
    assert a["steps"][-1]["to"] == by["Andromon"] and a["steps"][-1]["evolve"] and a["exp"] > 0
    # Omnimon é DNA: sem os Digimon de origem, fica como especial
    assert how["Omnimon"]["how"] == "special"
    assert how["Omnimon"]["special"][0]["kind"] == "dna"


def test_field_guide_order():
    """341 entradas na ordem do jogo, com os 3 Armor (fora das espécies) e sem as Agumon de DLC repetidas."""
    fg = load_game(GAME).field_guide
    assert len(fg) == 341 and [e["no"] for e in fg] == list(range(1, 342))
    assert fg[0]["name"] == "Kuramon" and fg[-1]["name"] == "Gallantmon NX"
    assert [e["name"] for e in fg if e["stage"] == "armor"] == ["Flamedramon", "Magnamon", "Rapidmon (Armor)"]
    r = field_guide.plan(GAME, set(), {}, set())
    assert r["total"] == 341 and {m["how"] for m in r["missing"] if m["stage"] == "armor"} == {"scan"}


def test_plan_devolve_and_hm():
    d = load_game(GAME)
    by = {s.name: s.id for s in d.species.values()}
    r = field_guide.plan(GAME, set(), {}, {by["Greymon"]})
    how = {m["name"]: m for m in r["missing"]}
    # devolver não custa EXP
    assert how["Agumon"]["how"] == "path" and how["Agumon"]["exp"] == 0
    assert how["Arcadiamon Rookie"]["how"] == "hm"
    r = field_guide.plan(GAME, set(), {}, {by["Greymon"]}, hackers_memory=True)
    assert {m["name"]: m for m in r["missing"]}["Arcadiamon Rookie"]["how"] != "hm"


def test_api_and_pages():
    d = load_game(GAME)
    gid = int(next(s.id for s in d.species.values() if s.name == "Greymon"))
    r = client.post(f"/api/{GAME}/field-guide", json={"obtained": [gid], "scan": {}, "owned": [gid]})
    assert r.status_code == 200
    body = r.json()
    assert body["obtained"] == 1 and body["missing"]
    assert client.post(f"/api/{GAME}/field-guide", json={"owned": "x"}).status_code == 422
    for path in ("/field-guide", "/pt/field-guide"):
        page = client.get(path)
        assert page.status_code == 200 and "fieldguide.js" in page.text
