"""Código Pix (BR Code) e QR code do rodapé."""
from digimon_optimizer.web import pix

# exemplo de QR estático do Manual de Padrões para Iniciação do Pix (Banco Central)
KEY = "123e4567-e12b-12d1-a456-426655440000"
MANUAL = ("00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-426655440000"
          "5204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D")


def test_codigo_igual_ao_do_manual_do_banco_central():
    assert pix.br_code(KEY, "Fulano de Tal", "BRASILIA") == MANUAL


def test_nome_e_cidade_sem_acento_e_no_limite():
    code = pix.br_code(KEY, "João " + "x" * 40, "São Paulo de Piratininga")
    assert "5925Joao " + "x" * 20 + "6015Sao Paulo de Pi" in code


def test_qr_tamanho_e_marcadores():
    for size, version in ((10, 1), (14, 1), (15, 2), (122, 7), (123, 8), (213, 10)):
        m = pix.qr_matrix("a" * size)
        n = 4 * version + 17
        assert len(m) == n and all(len(row) == n for row in m)
        for x, y in ((0, 0), (n - 7, 0), (0, n - 7)):  # os três cantos
            assert all(m[y][x:x + 7]) and all(m[y + 6][x:x + 7]) and not any(m[y + 1][x + 1:x + 6])
