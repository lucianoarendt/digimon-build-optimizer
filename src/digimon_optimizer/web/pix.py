"""Pix do rodapé: monta o código "copia e cola" (BR Code estático) e o QR code dele em SVG, sem dependências.

Formato do código: Manual de Padrões para Iniciação do Pix e Manual do BR Code, do Banco Central.
O QR code cobre só o que o Pix precisa: modo byte, correção de erros M, versões 1 a 10 (até 213 bytes).
"""
from __future__ import annotations

import unicodedata
from functools import lru_cache

NAME_MAX, CITY_MAX = 25, 15  # limites dos campos 59 e 60

# correção M, versões 1 a 10: bytes de correção por bloco e número de blocos
_ECC = (10, 16, 26, 18, 24, 16, 18, 22, 22, 26)
_BLOCKS = (1, 1, 1, 2, 2, 4, 4, 4, 5, 5)


# ---------- BR Code ----------
def _field(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def _ascii(text: str, limit: int) -> str:
    """Sem acento e dentro do limite: o tamanho do campo conta igual em qualquer app de banco."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.split())[:limit].strip()


def _crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1 ^ (0x1021 if crc & 0x8000 else 0)) & 0xFFFF
    return crc


def br_code(key: str, name: str, city: str) -> str:
    """Código Pix estático sem valor (quem paga escolhe) e sem identificador ("***")."""
    code = (_field("00", "01")
            + _field("26", _field("00", "br.gov.bcb.pix") + _field("01", key.strip()))
            + _field("52", "0000") + _field("53", "986") + _field("58", "BR")
            + _field("59", _ascii(name, NAME_MAX)) + _field("60", _ascii(city, CITY_MAX))
            + _field("62", _field("05", "***")) + "6304")
    return f"{code}{_crc16(code.encode()):04X}"


# ---------- QR code ----------
def _gf_mul(a: int, b: int) -> int:
    """Produto no corpo GF(256) do QR code (polinômio 0x11D)."""
    out = 0
    while b:
        if b & 1:
            out ^= a
        a = a << 1 ^ (0x11D if a & 0x80 else 0)
        b >>= 1
    return out


def _ecc(data: list[int], degree: int) -> list[int]:
    """Bytes de correção Reed-Solomon de um bloco."""
    gen, root = [1], 1
    for _ in range(degree):
        gen = [a ^ _gf_mul(b, root) for a, b in zip([*gen, 0], [0, *gen], strict=True)]
        root = _gf_mul(root, 2)
    rest = [*data, *[0] * degree]
    for i in range(len(data)):
        lead = rest[i]
        for j, g in enumerate(gen):
            rest[i + j] ^= _gf_mul(g, lead)
    return rest[len(data):]


def _align(version: int) -> list[int]:
    """Centros dos quadradinhos de alinhamento."""
    if version == 1:
        return []
    last = 4 * version + 10
    return [6, last] if version < 7 else [6, (6 + last) // 2, last]


def _raw_bytes(version: int) -> int:
    """Bytes (dados + correção) que cabem na versão."""
    bits = (16 * version + 128) * version + 64
    if version >= 2:
        n = version // 7 + 2
        bits -= (25 * n - 10) * n - 55
        if version >= 7:
            bits -= 36
    return bits // 8


def _codewords(data: bytes) -> tuple[int, list[int]]:
    """Menor versão em que o texto cabe e os bytes na ordem em que vão para o desenho."""
    for version in range(1, 11):
        ecc, blocks = _ECC[version - 1], _BLOCKS[version - 1]
        raw = _raw_bytes(version)
        capacity = raw - ecc * blocks
        count_bits = 8 if version < 10 else 16
        if 4 + count_bits + 8 * len(data) <= 8 * capacity:
            break
    else:
        raise ValueError("texto grande demais para o QR code")
    bits = f"{4:04b}{len(data):0{count_bits}b}" + "".join(f"{b:08b}" for b in data)
    bits += "0" * min(4, 8 * capacity - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    words += [(0xEC, 0x11)[i % 2] for i in range(capacity - len(words))]
    # blocos: os últimos levam um byte a mais quando a divisão não é exata
    size, longer = divmod(capacity, blocks)
    parts, pos = [], 0
    for i in range(blocks):
        n = size + (i >= blocks - longer)
        parts.append(words[pos:pos + n])
        pos += n
    checks = [_ecc(p, ecc) for p in parts]
    out = [p[i] for i in range(size + 1) for p in parts if i < len(p)]
    return version, out + [c[i] for i in range(ecc) for c in checks]


_MASKS = (
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


def _penalty(m: list[list[bool]]) -> int:
    """Nota da máscara (menor é melhor): sequências, blocos 2x2, falsos marcadores e equilíbrio."""
    n, total = len(m), 0
    finder = ("10111010000", "00001011101")
    for line in [*m, *zip(*m, strict=True)]:
        text = "".join("1" if c else "0" for c in line)
        run = 1
        for a, b in zip(text, text[1:] + " ", strict=True):
            if a == b:
                run += 1
            else:
                total += run - 2 if run >= 5 else 0
                run = 1
        total += 40 * sum(text.startswith(f, i) for i in range(n - 10) for f in finder)
    total += 3 * sum(m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]
                     for y in range(n - 1) for x in range(n - 1))
    dark = sum(map(sum, m))
    return total + 10 * (abs(20 * dark - 10 * n * n) // (n * n))


def qr_matrix(text: str) -> list[list[bool]]:
    """Quadradinhos do QR code (True = escuro), sem a margem."""
    version, words = _codewords(text.encode())
    n = 4 * version + 17
    fixed: dict[tuple[int, int], bool] = {}  # (x, y) dos desenhos que não levam dados

    for i in range(n):  # linhas de sincronismo
        fixed[i, 6] = fixed[6, i] = i % 2 == 0
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):  # três cantos, com a borda clara
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if 0 <= cx + dx < n and 0 <= cy + dy < n:
                    fixed[cx + dx, cy + dy] = max(abs(dx), abs(dy)) not in (2, 4)
    centers = _align(version)
    for cx in centers:
        for cy in centers:
            if (cx, cy) in ((6, 6), (6, n - 7), (n - 7, 6)):
                continue
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    fixed[cx + dx, cy + dy] = max(abs(dx), abs(dy)) != 1
    if version >= 7:  # número da versão, com correção própria
        rem = version
        for _ in range(12):
            rem = rem << 1 ^ (rem >> 11) * 0x1F25
        info = version << 12 | rem
        for i in range(18):
            a, b = n - 11 + i % 3, i // 3
            fixed[a, b] = fixed[b, a] = bool(info >> i & 1)

    def format_cells(mask: int) -> dict[tuple[int, int], bool]:
        rem = mask  # nível M = 00, então os 5 bits são só a máscara
        for _ in range(10):
            rem = rem << 1 ^ (rem >> 9) * 0x537
        info = (mask << 10 | rem) ^ 0x5412
        first = [(8, i) for i in range(6)] + [(8, 7), (8, 8), (7, 8)] + [(14 - i, 8) for i in range(9, 15)]
        second = [(n - 1 - i, 8) for i in range(8)] + [(8, n - 15 + i) for i in range(8, 15)]
        cells = {xy: bool(info >> i & 1) for copy in (first, second) for i, xy in enumerate(copy)}
        cells[8, n - 8] = True  # sempre escuro
        return cells

    reserved = fixed.keys() | format_cells(0).keys()
    stream = "".join(f"{w:08b}" for w in words)
    free = []  # caminho dos dados: colunas em pares, da direita para a esquerda, subindo e descendo
    for step, right in enumerate([*range(n - 1, 6, -2), 5, 3, 1]):
        rows = range(n) if step % 2 else range(n - 1, -1, -1)
        free += [(x, y) for y in rows for x in (right, right - 1) if (x, y) not in reserved]
    data = {xy: i < len(stream) and stream[i] == "1" for i, xy in enumerate(free)}

    def draw(mask: int) -> list[list[bool]]:
        cells = {xy: bit != _MASKS[mask](*xy) for xy, bit in data.items()} | fixed | format_cells(mask)
        return [[cells[x, y] for x in range(n)] for y in range(n)]

    return min((draw(mask) for mask in range(8)), key=_penalty)


@lru_cache(maxsize=4)
def qr_svg(text: str, label: str) -> str:
    """QR code em SVG, com fundo branco e a margem de 4 quadradinhos que os leitores pedem."""
    m = qr_matrix(text)
    size = len(m) + 8
    path = "".join(f"M{x + 4} {y + 4}h1v1h-1z" for y, row in enumerate(m) for x, dark in enumerate(row) if dark)
    return (f'<svg class="pix-qr" viewBox="0 0 {size} {size}" role="img" aria-label="{label}" '
            f'shape-rendering="crispEdges"><path fill="#fff" d="M0 0h{size}v{size}H0z"/><path d="{path}"/></svg>')
