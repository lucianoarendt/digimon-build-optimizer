"""Leitura do save do Cyber Sleuth CE para PC (só leitura: o site nunca grava no save).

O site lê o save no navegador (`web/static/fieldguide.js`), sem enviar o arquivo; este módulo é a mesma leitura
em Python, usada nos testes e para conferir o JS. Onde fica o save no Windows:
  %LOCALAPPDATA%\\BANDAI NAMCO Entertainment\\Digimon Story Cyber Sleuth Complete Edition\\Saved\\SaveGames\\<id Steam>\\
  0000.bin = slot 1, 0001.bin = slot 2 (os slot_*.bin são só o resumo da tela de carregar).

Criptografia: algoritmo do DSCSTools (github.com/SydMontague/DSCSTools, MVGLTools/SaveFile.cpp, MIT), com as
divisões por "número mágico" do original escritas como / e %. A chave depende do nome do arquivo; os saves de
jogo usam "@Lilimon". Dois passos: rotação de bits em blocos de 16 bytes e XOR com soma acumulada.

Layout (lado Cyber Sleuth; igual ao do Switch, ver github.com/AnalogMan151/DigimonSaveEditor):
  0x009CC  Field Guide: pares (id u32, estado u32) até id 0. Bit 1 = obtido; bit 0 = visto.
  0x0B010  Digiconversão: pares (id u16, % de scan u16), até 200%.
  0x0B650  Digimon do jogador: 300 vagas de 0x240 bytes. +0x00 ocupada (bit 0), +0x10 espécie, +0x20 apelido.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

SIZE = 843568  # tamanho do 0000.bin/0001.bin do CE no PC
_STATIC = 0x1415926535897932
_M32 = 0xFFFFFFFF
_P = 0x7FFF7FFF  # módulo do gerador do jogo

FIELD_GUIDE = 0x9CC
SCAN = 0xB010
DIGIMON = 0xB650
DIGIMON_SLOTS = 300
DIGIMON_SIZE = 0x240

OBTAINED = 2
SEEN = 1


def _key(dynamic: bytes = b"@Lilimon") -> tuple[list[int], int]:
    val = struct.unpack("<Q", dynamic)[0] ^ _STATIC
    shifts = (0x08, 0x30, 0x18, 0x00, 0x10, 0x03, 0x28, 0x15, 0x20, 0x2F, 0x38)
    return [(val >> s) & 0xFF for s in shifts], val


def _next(x: int, add: int) -> int:
    return ((x * 0x10DCD + add) & _M32) % _P


def decrypt(data: bytes, dynamic: bytes = b"@Lilimon") -> bytes:
    key, val = _key(dynamic)
    buf = bytearray(data)
    # 1) rotação: cada bloco de 16 bytes gira (rp % 7 + 1) bits para a direita
    rp = val % 0x7FED
    for off in range(0, len(buf), 16):
        n = rp % 7 + 1
        s = 0
        for i in range(off, min(off + 16, len(buf))):
            v = ((buf[i] >> n) | (buf[i] << (8 - n))) & 0xFF
            buf[i] = v
            s += v
        rp = ((rp * 0x10DCD + 1 + (s % 571) * 2) & _M32) % _P
    # 2) XOR com a chave, um gerador e a soma dos bytes já decifrados
    init = val % 0xCFF7
    cs = 0
    for i in range(len(buf)):
        v = (buf[i] - (cs // 191) * 65 - cs) & 0xFF
        v ^= key[i % 11] ^ (init & 0xFF)
        buf[i] = v
        cs = (cs + v) & _M32
        init = _next(init, 0x0D)
    return bytes(buf)


def encrypt(data: bytes, dynamic: bytes = b"@Lilimon") -> bytes:
    """Inverso de decrypt (só para os testes montarem um save falso)."""
    key, val = _key(dynamic)
    buf = bytearray(data)
    init = val % 0xCFF7
    cs = 0
    for i in range(len(buf)):
        plain = buf[i]
        v = plain ^ (init & 0xFF) ^ key[i % 11]
        buf[i] = (v + cs + (cs // 191) * 65) & 0xFF
        cs = (cs + plain) & _M32
        init = _next(init, 0x0D)
    rp = val % 0x7FED
    for off in range(0, len(buf), 16):
        n = rp % 7 + 1
        s = 0
        for i in range(off, min(off + 16, len(buf))):
            s += buf[i]
            buf[i] = ((buf[i] << n) | (buf[i] >> (8 - n))) & 0xFF
        rp = ((rp * 0x10DCD + 1 + (s % 571) * 2) & _M32) % _P
    return bytes(buf)


@dataclass
class SaveInfo:
    obtained: set[int] = field(default_factory=set)  # espécies obtidas no Field Guide
    seen: set[int] = field(default_factory=set)
    scan: dict[int, int] = field(default_factory=dict)  # espécie -> % de scan
    owned: list[tuple[int, str]] = field(default_factory=list)  # (espécie, apelido) de cada Digimon do jogador


def parse(plain: bytes) -> SaveInfo:
    """Lê o save já decifrado. ValueError se não parecer um save do Cyber Sleuth CE."""
    if len(plain) != SIZE or struct.unpack_from("<I", plain, FIELD_GUIDE)[0] != 2:
        raise ValueError("Não parece um save do Cyber Sleuth CE (escolha o 0000.bin ou 0001.bin)")
    out = SaveInfo()
    o = FIELD_GUIDE
    while (sid := struct.unpack_from("<I", plain, o)[0]) and o < SCAN:
        state = struct.unpack_from("<I", plain, o + 4)[0]
        if state & OBTAINED:
            out.obtained.add(sid)
        if state & SEEN:
            out.seen.add(sid)
        o += 8
    o = SCAN
    while (sid := struct.unpack_from("<H", plain, o)[0]) and o < DIGIMON:
        out.scan[sid] = struct.unpack_from("<H", plain, o + 2)[0]
        o += 4
    for k in range(DIGIMON_SLOTS):
        o = DIGIMON + k * DIGIMON_SIZE
        if plain[o] & 1:
            sid = struct.unpack_from("<I", plain, o + 0x10)[0]
            nick = plain[o + 0x20:o + 0x40].split(b"\0")[0].decode("utf-8", "replace")
            out.owned.append((sid, nick))
    return out


def read(data: bytes) -> SaveInfo:
    return parse(decrypt(data))
