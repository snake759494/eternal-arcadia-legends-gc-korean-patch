"""Hangul font injection into FontData.jp (24x24 I4 glyphs, kanji slots reused)."""
import struct, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import fontdata as F

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from fontpath import F as _F
FONT = _F('NanumSquareNeo-cBd.ttf')

# main.dol reads FontData.jp into a fixed 0xE3860-byte heap block (constant at 0x801E35BC).
# A larger file overwrites the next heap block and crashes the game later (issue #1).
MAX_SIZE = 931936

def slot_codes():
    """SJIS codes usable for Hangul (level-1 kanji area present in FontData)."""
    out = []
    for L in range(0x88, 0x98):
        for T in range(0x40, 0xFD):
            if T in (0x7F, 0x5C): continue
            if L == 0x88 and T < 0x9F: continue
            out.append(L << 8 | T)
    return out

def render(ch, font, ss=4):
    S = 24 * ss
    im = Image.new('L', (S, S))
    d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), ch, font=font)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    # target box x 2..21, y 2..21 (20px)
    x = (S - w) / 2 - bb[0]
    y = (S - h) / 2 - bb[1]
    d.text((x, y), ch, fill=255, font=font)
    a = np.array(im.resize((24, 24), Image.LANCZOS), np.float32) / 255.0
    a = np.clip(a * 1.15, 0, 1)
    # drop the faintest level (1/15, invisible) so that glyphs RLE-pack better and the file fits MAX_SIZE
    return [0 if v == 1 else v for v in (int(round(x * 15)) for x in a.flatten())]

def rle(d):
    out = bytearray(); i = 0
    while i < len(d):
        j = i
        while j < len(d) and d[j] == d[i] and j - i < 255: j += 1
        out += bytes([d[i], j - i]); i = j
    return bytes(out)

def build(chars, src_path, ss=4, size=20.5):
    """chars: list of hangul chars -> returns (font bytes, {char: sjis code})"""
    b, tab = F.load(src_path)
    codes = slot_codes()
    assert len(chars) <= len(codes), (len(chars), len(codes))
    font = ImageFont.truetype(FONT, int(size * ss))
    newg = {}
    cmap = {}
    for c, code in zip(chars, codes):
        cmap[c] = code
        newg[F.index(code)] = F.from_px(render(c, font, ss))
    # rebuild file: header + table + glyph data (store uncompressed for replaced)
    n = len(tab)
    out = bytearray(b[:0x50 + 8 * n])
    data = bytearray()
    base = len(out)
    for i, (fl, sz, o) in enumerate(tab):
        if i in newg:
            g = rle(newg[i]); fl2, sz2 = 1, len(g)
            if sz2 >= 288: g = newg[i]; fl2, sz2 = 0, 288
        else:
            g = b[o:o + sz]; fl2, sz2 = fl, sz
        struct.pack_into('>HHI', out, 0x50 + 8 * i, fl2, sz2, base + len(data))
        data += g
        while len(data) % 2: data.append(0)
    out += data
    assert len(out) <= MAX_SIZE, 'FontData.jp too large: %d > %d' % (len(out), MAX_SIZE)
    used = len(out); out += bytes(MAX_SIZE - used)   # keep the original file size
    print('FontData.jp %d / %d bytes' % (used, MAX_SIZE))
    return bytes(out), cmap
