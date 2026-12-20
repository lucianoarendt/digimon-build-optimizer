"""Proteções da API pública: limite por IP, tamanho dos campos, prazo da busca e cabeçalhos."""
import pytest
from fastapi.testclient import TestClient

from digimon_optimizer.core.fast import SearchTimeout
from digimon_optimizer.web import app as web

client = TestClient(web.app)
URL = "/api/cyber_sleuth_ce/optimize"


@pytest.fixture(autouse=True)
def _limpa():
    web._ip_hits.clear()
    web._cached.cache_clear()
    yield
    web._ip_hits.clear()


def test_cabecalhos_de_seguranca():
    h = client.get("/").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in h["Content-Security-Policy"]


@pytest.mark.parametrize("body", [
    {"target": "Agumon", "start": ["Koromon", "Tokomon"]},  # o site manda no máximo 1 inicial
    {"target": "x" * 65},
    {"target": ""},
    {"target": "Agumon", "skills": ["s" * 65]},
    {"target": "Agumon", "skills": ["Heal"] * 20},
])
def test_campos_fora_do_limite(body):
    assert client.post(URL, json=body).status_code == 422


def test_limite_por_ip(monkeypatch, caplog):
    monkeypatch.setattr(web, "RATE_LIMITS", ((2, 60),))
    for abi in (0, 1):
        assert client.post(URL, json={"target": "Agumon", "target_abi": abi}).status_code == 200
    # repetida vem do cache: não conta, mas com o limite estourado é recusada mesmo assim
    r = client.post(URL, json={"target": "Agumon", "target_abi": 2})
    assert r.status_code == 429 and r.headers["Retry-After"] == "60"
    # log de bloqueio sem o IP em claro (LGPD)
    linha = next(m for m in caplog.messages if m.startswith("rate_limited"))
    assert "testclient" not in linha and web._ip_hash("testclient") in linha


def test_cache_nao_conta(monkeypatch):
    monkeypatch.setattr(web, "RATE_LIMITS", ((2, 60),))
    for _ in range(5):
        assert client.post(URL, json={"target": "Agumon"}).status_code == 200


def test_busca_demorada_vira_503(monkeypatch):
    def lento(*_a, **_k):
        raise SearchTimeout("Busca demorou demais")
    monkeypatch.setattr(web, "optimize", lento)
    r = client.post(URL + "?lang=en", json={"target": "Agumon"})
    assert r.status_code == 503 and "took too long" in r.json()["detail"]
