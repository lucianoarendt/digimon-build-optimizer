import pytest


@pytest.fixture(autouse=True)
def _sem_limite_por_ip():
    """Os testes fazem muitas buscas do mesmo "IP": zera o contador do limite antes de cada teste."""
    try:
        from digimon_optimizer.web import app as web
    except ImportError:  # sem fastapi instalado (só o núcleo)
        yield
        return
    web._ip_hits.clear()
    yield
