"""Japanese picture text in model/map textures:
 enemy name cards (bchara/m*:0, 64x64 RGB5A3), cutscene ship plates + intro cards (field/a*, CMPR 256),
 opening/ending caption cards (field/a297a, CMPR 512).
Each entry is keyed by the hash of the ORIGINAL texture (md5 of pixel data, 12 hex) so every copy is patched."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from fontpath import F as _F
F_EB = _F('NanumSquareNeo-dEb.ttf')
F_HV = _F('NanumSquareNeo-eHv.ttf')
F_SR = _F('SeoulHangangM.ttf')
F_SB = _F('SeoulHangangB.ttf')

def _mask(text, font, h, S=4):
    """white-on-black L mask of text whose ink height is h px (rendered SxS then downsampled)."""
    f = ImageFont.truetype(font, h * S * 2)
    l, t, r, b = f.getbbox(text)
    sz = int(h * S * 2 * (h * S) / max(1, b - t))
    f = ImageFont.truetype(font, sz); l, t, r, b = f.getbbox(text)
    m = Image.new('L', (r - l + 2 * S, b - t + 2 * S), 0)
    ImageDraw.Draw(m).text((S - l, S - t), text, font=f, fill=255)
    return m.resize((max(1, m.width // S), max(1, m.height // S)), Image.LANCZOS)

def _fit(m, maxw):
    return m if m.width <= maxw else m.resize((maxw, m.height), Image.LANCZOS)

def _paint(im, m, xy, col):
    g = Image.new('RGBA', m.size, tuple(col) + (255,)); g.putalpha(m)
    im.alpha_composite(g, (int(xy[0]), int(xy[1])))

# ---------------- enemy name card: 64x64, icon at top-left, name in rows 33..63 ----------------
def card(im, name):
    a = np.array(im.convert('RGBA')); a[33:, :] = 0; im = Image.fromarray(a, 'RGBA')
    parts = name.split(' ')
    if len(parts) == 2 and all(len(p) <= 4 for p in parts) and len(name) > 4: lines = parts
    else: lines = [name[i:i + 4] for i in range(0, len(name), 4)]
    for i, s in enumerate(lines[:2]):
        m = _fit(_mask(s, F_EB, 14), 64)
        _paint(im, m, (0, 34 + 16 * i), (255, 255, 255))
    return im

# ---------------- text-row clustering helpers ----------------
def _rows(ink, minh=3, gap=2):
    """row clusters of ink; runs separated by fewer than `gap` blank rows are merged."""
    r = ink.sum(1) > 2; runs = []; y = 0; H = len(r)
    while y < H:
        if r[y]:
            y0 = y
            while y < H and r[y]: y += 1
            if runs and y0 - runs[-1][1] < gap: runs[-1][1] = y
            else: runs.append([y0, y])
        y += 1
    return [tuple(x) for x in runs if x[1] - x[0] >= minh]

# ---------------- ship plate: navy panel with 2-3 lines (small, small, BIG right) ----------------
def plate(im, lines):
    A = np.array(im.convert('RGBA')); a = A[..., :3].astype(int)
    navy = (a[..., 2] > 35) & (a[..., 0] < 45) & (a[..., 1] < 60) & (A[..., 3] > 200)
    lab, n = ndimage.label(navy); big = lab == (np.argmax(ndimage.sum(navy, lab, range(1, n + 1))) + 1)
    ys, xs = np.nonzero(big); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    inner = np.zeros(navy.shape, bool); inner[y0 + 8:y1 - 7, x0 + 8:x1 - 7] = True
    ink = inner & (a.max(2) > 110)
    rows = _rows(ink[:, :], 3, 1)
    info = []
    for r0, r1 in rows:
        cx = np.nonzero(ink[r0:r1].any(0))[0]; info.append((r0, r1, cx.min(), cx.max()))
    fill = np.median(a[inner & ~ndimage.binary_dilation(ink, iterations=2)], 0).astype(np.uint8)
    m = ndimage.binary_dilation(ink, iterations=2) & inner
    A[m, :3] = fill; A[m, 3] = 255
    out = Image.fromarray(A, 'RGBA')
    assert len(info) == len(lines), (len(info), lines)
    for (r0, r1, c0, c1), s in zip(info, lines):
        h = r1 - r0; bigline = (s is lines[-1]) and h > 18
        mk = _mask(s, F_HV if bigline else F_EB, max(8, h - (3 if bigline else 2)))
        mk = _fit(mk, (x1 - 8) - (c0 if not bigline else x0 + 8))
        x = c1 - mk.width + 1 if bigline else c0
        _paint(out, mk, (x, r0 + (h - mk.height) // 2), (255, 255, 255))
    return out

# ---------------- intro card: coloured header strip + big white serif name on black ----------------
def intro(im, head, name):
    A = np.array(im.convert('RGBA')); a = A[..., :3].astype(int)
    sat = (a.max(2) - a.min(2) > 30) & (a.max(2) > 60)
    hr = np.nonzero(sat.sum(1) > 10)[0]; h0, h1 = hr.min(), hr.max() + 1
    hc = np.nonzero(sat[h0:h1].any(0))[0]; c0, c1 = hc.min(), hc.max() + 1
    col = np.median(a[h0:h1, c0:c1][sat[h0:h1, c0:c1]], 0).astype(np.uint8)
    h0 = min(h0, 1)
    A[h0:h1, c0:c1, :3] = col; A[h0:h1, c0:c1, 3] = 255
    A[:h0, :, :3] = 0
    # big name: everything bright below the strip
    low = np.zeros(sat.shape, bool); low[h1 + 1:] = True
    ink = low & (a.max(2) > 60)
    ys, xs = np.nonzero(ink); n0, n1, x0 = ys.min(), ys.max() + 1, xs.min()
    A[h1 + 1:, :, :3] = 0
    out = Image.fromarray(A, 'RGBA')
    mk = _fit(_mask(head, F_HV, int((h1 - h0) * 0.78)), 250 - c0)
    sw = mk.width + 10
    if sw > c1 - c0:  # widen the strip with its own colour
        B = np.array(out); B[h0:h1, c0:min(256, c0 + sw), :3] = col; B[h0:h1, c0:min(256, c0 + sw), 3] = 255; out = Image.fromarray(B, 'RGBA')
    _paint(out, mk, (c0 + 4, h0 + (h1 - h0 - mk.height) // 2), (255, 255, 255))
    mk = _fit(_mask(name, F_SR, n1 - n0 - 4), 252 - x0)
    _paint(out, mk, (x0, n0 + (n1 - n0 - mk.height) // 2), (255, 255, 255))
    return out

# ---------------- caption card: light paper, Japanese line(s) then a small English line ----------------
def caption(im, lines):
    A = np.array(im.convert('RGBA')); a = A[..., :3].astype(int)
    ink = a.max(2) < 150
    rows = _rows(ink, 4, 3)
    jp = rows[:-1]  # last cluster = English
    bg = np.median(a[~ndimage.binary_dilation(ink, iterations=3)], 0).astype(np.uint8)
    col = np.percentile(a[ink], 5, axis=0).astype(np.uint8)
    for r0, r1 in jp: A[r0 - 3:r1 + 3, :, :3] = bg
    out = Image.fromarray(A, 'RGBA')
    assert len(jp) == len(lines), (jp, lines)
    for (r0, r1), s in zip(jp, lines):
        cx = np.nonzero(ink[r0:r1].any(0))[0]; c = (cx.min() + cx.max()) / 2
        mk = _fit(_mask(s, F_SB, int((r1 - r0) * 0.86)), 500)
        _paint(out, mk, (c - mk.width / 2, r0 + (r1 - r0 - mk.height) / 2), col)
    return out

# ---------------- table: original-texture hash -> (kind, args) ----------------
CAPTIONS = {0: ['만남은 우연'], 1: ['아니면 운명'], 2: ['적인가  아군인가'], 3: ['삶인가  죽음인가'],
            4: ['때는  하늘의 대항해 시대'], 5: ['그리고……'], 6: ['넓어져 가는 세계'], 7: ['미지를 향한 도전'],
            8: ['사람들의 꿈과 희망을 싣고'], 9: ['넓은 하늘로  배를 띄우자'], 10: ['진짜 모험은', '이제부터다!!']}
FLEET = '아르마다 제%s함대'
PLATES = {  # (file, k): lines
    ('field/a099af28.mld', 6): [FLEET % '6', '라미레스 기함', '모노케로스'],
    ('field/a099ah04.mld', 0): ['텐코 함', '인·양'],
    ('field/a205ab07.mld', 19): ['흑공적 발보아 함', '블랙베어드'],
    ('field/a205aj11.mld', 23): ['흑공적 발보아 함', '블랙베어드Ⅱ'],
    ('field/a213aa17.mld', 12): ['갈시안 기함', '서펜트'],
    ('field/a216af01_efe.mld', None): ['흑공적 도브라 함', '고르곤졸라'],
    ('field/a241ae05_efe.mld', 58): [FLEET % '5', '데로코 기함', '카뮬레온'],
    ('field/a241ae19_efe.mld', 3): [FLEET % '1', '알폰소 기함', '키그나스'],
    ('field/a242ag23.mld', 25): [FLEET % '2', '그레고리오 기함', '아우리가'],
    ('field/a247ah25_efe.mld', 27): [FLEET % '3', '비고로 기함', '드라코'],
    ('field/a249al08.mld', 0): ['중기동 제압 요새', '휴드라'],
    ('field/a507a.mld', 2): [FLEET % '4', '벨레자 기함', '링크스'],
}
INTROS = {
    ('field/a116dc02.mld', 20): (FLEET % '1' + ' 제독', '알폰소'),
    ('field/a116dc02.mld', 21): (FLEET % '2' + ' 제독', '그레고리오'),
    ('field/a116dc02.mld', 22): (FLEET % '3' + ' 제독', '비고로'),
    ('field/a116dc02.mld', 23): (FLEET % '4' + ' 제독', '벨레자'),
    ('field/a116dc02.mld', 24): (FLEET % '5' + ' 제독', '데로코'),
    ('field/a230ac09_efe.mld', 0): ('발루아 제국  제28대 황제', '테오도라 1세'),
    ('field/a230ac09_efe.mld', 1): ('발루아 제국  황태자', '엔릭'),
}

import hashlib, gvr
def thash(b, t): return hashlib.md5(b[t['data']:t['data'] + t['size']]).hexdigest()[:12]

def load_cards():
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'text', 'tr_cards.tsv')
    return {r[0]: r[2] for r in (l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8')) if len(r) >= 3}

def jobs(get):
    """get(rel) -> decompressed bytes. returns {hash: callable(img)->img} for every target texture."""
    J = {h: (lambda im, s=s: card(im, s)) for h, s in load_cards().items()}
    for table, fn in ((PLATES, plate), (INTROS, None)):
        for (rel, k), v in table.items():
            b = get(rel); ts = list(gvr.find(b))
            if k is None: k = 0
            h = thash(b, ts[k])
            J[h] = (lambda im, v=v: plate(im, v)) if fn else (lambda im, v=v: intro(im, *v))
    b = get('field/a297a.mld'); ts = list(gvr.find(b))
    for k, v in CAPTIONS.items(): J[thash(b, ts[k])] = lambda im, v=v: caption(im, v)
    return J

def patch_file(b, J):
    """apply all jobs to every matching texture in decompressed file bytes b. returns (bytes, n)."""
    b = bytearray(b); n = 0
    for t in list(gvr.find(bytes(b))):
        h = thash(bytes(b), t)
        if h not in J: continue
        im = J[h](gvr.decode(bytes(b), t).convert('RGBA'))
        if t['fmt'] == 14:
            tt = dict(t, rgba=True) if np.array(im)[..., 3].min() < 255 else dict(t, color=True)
        else: tt = t
        d = gvr.encode(im, tt); b[t['data']:t['data'] + len(d)] = d; n += 1
    return bytes(b), n
