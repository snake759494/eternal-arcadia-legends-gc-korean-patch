"""Texture text replacement.
SPEC: {'rel:k': [ (x0,y0,x1,y1, text, opts), ... ]}  boxes are cleared then text drawn (white, AA alpha).
apply() -> {rel: patched (decompressed) bytes} for every copy of every patched texture.
python tools/texpatch.py [preview]  -> writes texprev_*.png for checking
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import gvr, texindex
from PIL import Image, ImageDraw, ImageFont
import numpy as np

W = texindex.W
GAME = os.path.dirname(W)
from fontpath import F as _F
F_BD = _F('NanumSquareNeo-dEb.ttf')
F_HV = _F('NanumSquareNeo-eHv.ttf')
F_GM = _F('Galmuri9.ttf')

def B(x, y, s, w=None, h=None):
    return (x, y, x + (w or s), y + (h or s))

# --- status piece atlas (HrsBin_Hakken.mll:6 / shop_hrs / sprite00) ---
_big = lambda col, row: B(col * 25, row * 25, 25, 25, 24)
_sm = lambda col, row: B(49 + col * 20, 48 + row * 20, 20, 20, 20)
HAKKEN6 = [
    (*_big(0, 0), '공'), (*_big(1, 0), '손'), (*_big(2, 0), '기'), (*_big(3, 0), '마'), (*_big(4, 0), '회'),
    (*_big(0, 1), '방'), (*_big(1, 1), '명'), (*_big(2, 1), '완'), (*_big(3, 1), '스'), (*_big(4, 1), '기'),
    (0, 48, 25, 73, '생'),
    (*_sm(0, 0), '재'), (*_sm(1, 0), '주'), (*_sm(2, 0), '중'), (*_sm(3, 0), '격'),
    (*_sm(0, 1), '률'), (*_sm(1, 1), '력'), (*_sm(2, 1), '피'), (*_sm(3, 1), '어'),
    (*_sm(0, 2), '범'), (*_sm(1, 2), '위'), (*_sm(2, 2), '명'), (*_sm(3, 2), '방'),
    (0, 90, 16, 108, '력'), (0, 109, 20, 128, ''),
    (86, 108, 128, 128, '피드'),
]

def word2(x, y, a, b):  # 64x24 command box, two syllables at the original char positions
    return [(x, y, x + 64, y + 24, ''), (x + 1, y, x + 24, y + 24, a), (x + 41, y, x + 64, y + 24, b)]

CMD = word2(0, 0, '공', '격') + word2(64, 0, '방', '어') + word2(0, 24, '마', '법') + word2(64, 24, '기', '력') +       word2(0, 48, '도', '구') + word2(64, 48, '도', '주')
CMD26 = CMD + [(0, 72, 64, 96, ''), (8, 72, 56, 96, '기술'), (0, 96, 128, 120, ''), (0, 96, 84, 120, '캡틴기술')]
SBP15 = CMD + [(0, 72, 72, 96, ''), (1, 72, 24, 96, '크'), (41, 72, 64, 96, '루'),
               (0, 96, 128, 120, ''), (0, 96, 24, 120, '필'), (24, 96, 48, 120, '살'), (48, 96, 72, 120, '포')]
row = lambda y, xs, txt: [(x, y, x + 20, y + 20, c) for x, c in zip(xs, txt)]
HAKKEN5 = [(76, 60, 88, 70, ''), (84, 68, 95, 78, ''), (90, 76, 101, 87, ''), (100, 84, 111, 94, ''), (106, 92, 117, 103, ''), (114, 100, 125, 111, ''),
           (86, 66, 99, 80, ''), (110, 92, 124, 106, ''), (76, 59, 88, 71, '다', F_GM), (86, 69, 98, 81, '음', F_GM), (100, 84, 112, 96, '뒤', F_GM), (110, 94, 122, 106, '로', F_GM)] + row(88, [0, 20, 40, 60], '속성월마') + row(108, [0, 20, 40, 60, 80, 100], '녹적청자황은')
MOON27 = row(0, [0, 20, 40], '적청은') + row(20, [0, 20, 40], '녹자황')
HAKKEN4 = [(88, 24, 128, 48, ''), (90, 24, 126, 48, '기력')]

P = lambda x0, y0, x1, y1, t, font=F_BD: (x0, y0, x1, y1, t, font, (24, 20, 16), 'paper')
TS110 = [P(11, 34, 84, 60, '경험치'), P(184, 34, 304, 60, '마법 경험치'), P(8, 84, 58, 108, '보물'),
         P(349, 147, 369, 167, '녹'), P(445, 147, 465, 167, '적'), P(532, 147, 552, 167, '자'),
         P(349, 172, 369, 192, '청'), P(445, 172, 465, 192, '황'), P(532, 172, 552, 192, '은'),
         P(499, 11, 566, 34, '손재주'), P(499, 35, 570, 58, '스피드'), P(572, 35, 636, 58, '기력'),
         P(571, 70, 620, 92, '완력'), P(571, 92, 620, 115, '기력'),
         P(569, 150, 637, 172, 'MAX기력'), P(569, 185, 634, 208, '생명력')]

O = lambda x0, y0, x1, y1, t, c=(255, 255, 98): (x0, y0, x1, y1, t, F_HV, c, 'outline')
TITLE = [O(12, 272, 170, 310, '처음부터'), O(12, 311, 170, 349, '이어하기'), O(12, 349, 170, 390, '네트워크'),
         O(170, 405, 305, 450, '이어하기', (189, 189, 189))]

WARN_TXT = ['이 게임에는 화면 깜빡임이나 플래시 효과 등을', '이용한 연출이 등장합니다. 드물게 강한 빛의',
            '자극이나 깜빡임에 민감한 사람은 일시적으로', '근육 경련이나 의식 상실 등의 증상을 일으킬',
            '수 있으므로, 플레이하시기 전에 취급설명서의', '내용을 확인해 주십시오.']
WARN = [(60, 115, 620, 365, '')] + [(70, 125 + 40 * i, 620, 151 + 40 * i, s_, _F('NanumSquareNeo-bRg.ttf'), (255, 255, 255), 'left')
                                    for i, s_ in enumerate(WARN_TXT)]

NAMES = [(0, 0, 128, 120, ''),
         (0, 0, 50, 24, '바'), (50, 0, 75, 24, '이'), (75, 0, 100, 24, '스'),
         (0, 24, 25, 48, '아'), (25, 24, 50, 48, '카'), (52, 24, 102, 48, '파'), (102, 24, 128, 48, '나'),
         (0, 48, 25, 72, '드'), (25, 48, 50, 72, '라'), (50, 48, 75, 72, '크'), (75, 48, 100, 72, '마'),
         (8, 72, 117, 96, '엔 릭'), (6, 96, 94, 120, '길 더')]

PN = lambda n: [(0, 33, 64, 64, ''), (0, 33, 64, 51, n)]
PORTRAITS = {'field/HrsBin_sbp.mll:37': '파이나', 'field/HrsBin_sbp.mll:47': '길더', 'field/HrsBin_sbp.mll:49': '아이카',
             'field/HrsBin_sbp.mll:50': '바이스', 'field/HrsBin_sbp.mll:51': '엔릭', 'field/HrsBin_sbp.mll:53': '드라크마',
             'field/KKenGet.mld:10': '파이나', 'field/KKenGet.mld:11': '드라크마', 'field/KKenGet.mld:12': '엔릭',
             'field/KKenGet.mld:13': '길더', 'field/KKenGet.mld:14': '아이카'}

MR = lambda r, t, x0=0, x1=108: (x0, 18 * r + 1, x1, 18 * r + 15, t)
MAPCLR = [(0, 18 * r + 1, 128, 18 * r + 16, '') for r in range(7)]
MAP15 = MAPCLR[:7] + [MR(i, t) for i, t in enumerate(['오션', '사우스 오션', '노스 오션', '발루아 제국', '나스르 왕국', '몬테스마 왕국', '얼음 대륙'])]
MAP16 = MAPCLR[:5] + MAPCLR[6:7] + [MR(i, t) for i, t in enumerate(['아틀란티아 대륙', '야후토마 왕조', '마의 공역', '희망봉', '대소용돌이'])] +         [(0, 109, 128, 123, ''), MR(6, '남', 0, 16), MR(6, '다넬 공협', 16, 104), MR(6, '북', 108, 126)]

SPEC = {
    'field/sekai200.mld:15': MAP15,
    'field/sekai200.mld:16': MAP16,
    **{k: PN(v) for k, v in PORTRAITS.items()},
    'field/HRSBin.mld:16': NAMES,
    'field/HrsBin_sbp.mll:52': NAMES,
    'title/warning.mld:0': WARN,
    'title/ts900000.mld:0': TITLE,
    'field/ts000110.gvr:0': TS110,
    'field/HrsBin_Hakken.mll:6': HAKKEN6,
    'field/HrsBin_Hakken.mll:5': HAKKEN5,
    'field/HrsBin_Hakken.mll:4': HAKKEN4,
    'battle/command.mld:26': CMD26,
    'battle/command.mld:27': MOON27,
    'field/HrsBin_sbp.mll:15': SBP15,
}

def draw(im, box, text, font=F_BD, fill=(255, 255, 255), bg=None):
    x0, y0, x1, y1 = box[:4]
    a = np.array(im)
    if bg == 'paper':  # opaque textured panel: fill with light pixels resampled from the box itself
        reg = a[y0:y1, x0:x1].reshape(-1, 4)
        lum = reg[:, :3].astype(int).sum(1)
        light = reg[lum >= np.percentile(lum, 55)]
        rng = np.random.default_rng(x0 * 1000 + y0)
        a[y0:y1, x0:x1] = light[rng.integers(0, len(light), (y1 - y0, x1 - x0))]
    else:
        a[y0:y1, x0:x1] = 0
    im = Image.fromarray(a, 'RGBA')
    if not text: return im
    S = 1 if font == F_GM else 4; bw, bh = (x1 - x0) * S, (y1 - y0) * S
    size = bh
    while True:
        f = ImageFont.truetype(font, size)
        l, t, r, b = f.getbbox(text)
        if (r - l) <= bw - 2 * S and (b - t) <= bh - 2 * S: break
        size -= 1 if S == 1 else 2
    if bg == 'left':  # fixed-size left-aligned line
        f = ImageFont.truetype(font, int(bh * 0.86))
        m = Image.new('L', (bw, bh), 0)
        ImageDraw.Draw(m).text((0, bh // 2), text, font=f, fill=255, anchor='lm')
        m = m.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        g = Image.new('RGBA', m.size, fill + (255,)); g.putalpha(m)
        im.alpha_composite(g, (x0, y0)); return im
    if bg == 'outline':  # title style: navy outline + drop shadow, flat fill
        sw = 3 * S // 2; size = int(size * 0.92)
        while True:
            f = ImageFont.truetype(font, size); l, t, r, b = f.getbbox(text, stroke_width=sw)
            if (r - l) <= bw - 3 * S and (b - t) <= bh - 3 * S: break
            size -= 2
        pos = ((bw - (r - l)) // 2 - l - S, (bh - (b - t)) // 2 - t - S)
        L = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.text((pos[0] + 2 * S, pos[1] + 2 * S), text, font=f, fill=(20, 20, 50, 200), stroke_width=sw, stroke_fill=(20, 20, 50, 200))
        d.text(pos, text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=(32, 32, 82, 255))
        L = L.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        im.alpha_composite(L, (x0, y0))
        return im
    m = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(m).text(((bw - (r - l)) // 2 - l, (bh - (b - t)) // 2 - t), text, font=f, fill=255)
    if S > 1: m = m.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    else: m = m.point(lambda v: 255 if v > 100 else 0)
    g = Image.new('RGBA', m.size, fill + (0,)); g.putalpha(m)
    im.alpha_composite(g, (x0, y0))
    return im

def render(spec_key):
    rel, k = spec_key.rsplit(':', 1)
    b, _ = texindex.data_of(rel)
    t = list(gvr.find(b))[int(k)]
    im = gvr.decode(b, t)
    for it in SPEC[spec_key]:
        im = draw(im, it[:4], it[4], *it[5:])
    if spec_key == 'title/ts900000.mld:0':
        import logo; im = logo.apply(im)
    return b, t, im

def apply():
    idx = json.load(open(W + '/text/texindex.json'))
    out = {}
    for key in SPEC:
        b, t, im = render(key)
        h = texindex.tex_hash(b, t)
        data = gvr.encode(im, t)
        for rel, off in idx[h]:
            if rel not in out: out[rel] = bytearray(texindex.data_of(rel)[0])
            o = off + 16
            out[rel][o:o + len(data)] = data
    return {k: bytes(v) for k, v in out.items()}

if __name__ == '__main__':
    for key in SPEC:
        b, t, im = render(key)
        bg = Image.new('RGBA', im.size, (90, 60, 30, 255)); bg.alpha_composite(im)
        bg.resize((im.width * 4, im.height * 4), Image.NEAREST).save('texprev_%s.png' % key.replace('/', '_').replace(':', '_'))

# ---- CI4 (external palette) intro caption: index ramp 0..15 = text intensity ----
INTRO = ('field/a299a00.mld', 17680, 512, 512, _F('SeoulHangangEB.ttf'),
         [(118, '배가 구름 위를 누비고'), (160, '세계가 아직 그 끝을 보이지 않는'), (245, '창공의 대항해 시대……'),
          (350, '지금, 이 시대를 무대로'), (395, '「공적」들의 이야기가 막을 연다.')])

def ci4_intro():
    rel, off, Wd, Ht, font, lines = INTRO
    S = 4
    m = Image.new('L', (Wd * S, Ht * S), 0); d = ImageDraw.Draw(m)
    f = ImageFont.truetype(font, 30 * S)
    for y, s_ in lines:
        d.text((Wd * S // 2, y * S), s_, font=f, fill=255, anchor='mm')
    b, _ = texindex.data_of(rel)
    d0 = np.frombuffer(b[off + 16:off + 16 + Wd * Ht // 2], np.uint8)
    orig0 = np.stack([d0 >> 4, d0 & 15], 1).reshape(-1).reshape(Ht // 8, Wd // 8, 8, 8).swapaxes(1, 2).reshape(Ht, Wd)
    total = int.from_bytes(b[off + 4:off + 8], 'little') - 8  # includes mipmaps
    out = b''; w, h = Wd, Ht
    while len(out) < total and w >= 8 and h >= 8:
        a = np.array(m.resize((w, h), Image.LANCZOS)).astype(np.int32)
        q = ((a * 15 + 127) // 255).astype(np.uint8)
        if w == Wd:  # keep the index-ramp marker tile at (0,0)
            q[:8, :8] = orig0[:8, :8]
        t = q.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1)
        out += (t[0::2] << 4 | t[1::2]).astype(np.uint8).tobytes()
        w //= 2; h //= 2
    out = out[:total]
    return off + 16, out

_apply0 = apply
def apply():
    import endpatch
    out = apply_with_intro()
    import logo
    idx = json.load(open(W + '/text/texindex.json'))
    b, _ = texindex.data_of('field/a299a02.mld'); t = list(gvr.find(b))[15]
    data = gvr.encode(logo.apply(gvr.decode(b, t), logo.OPEN), t)
    # keep compressibility close to the original (in-place AKLZ load hangs otherwise):
    # fully transparent pixels keep the original colour bits with alpha 0
    nw = np.frombuffer(data, '>u2').copy(); ow = np.frombuffer(b[t['data']:t['data'] + len(data)], '>u2')
    tr = (nw & 0xf000) == 0
    nw[tr] = np.where(ow[tr] & 0x8000, ((ow[tr] >> 11 & 15) << 8) | ((ow[tr] >> 6 & 15) << 4) | (ow[tr] >> 1 & 15), ow[tr] & 0x0fff)
    data = nw.astype('>u2').tobytes()
    for rel, off in idx[texindex.tex_hash(b, t)]:
        if rel not in out: out[rel] = bytearray(texindex.data_of(rel)[0])
        out[rel] = bytearray(out[rel]); out[rel][off + 16:off + 16 + len(data)] = data; out[rel] = bytes(out[rel])
    # fly-in pieces: banner with 레전드; kana glyph meshes hidden via fully transparent CMPR blocks
    rel = 'field/a299a02.mld'; bb = bytearray(out[rel]); ts = list(gvr.find(bytes(bb)))
    t = dict(ts[11], color=True); d = gvr.encode(logo.open_banner(gvr.decode(bytes(bb), t)), t)
    bb[t['data']:t['data'] + len(d)] = d
    import flylogo
    out[rel] = flylogo.apply(bytes(bb), texindex.data_of(rel)[0])
    out['ending/sr.mll'] = endpatch.apply_sr(texindex.data_of('ending/sr.mll')[0])
    out['ending/srok.mll'] = endpatch.apply_srok(texindex.data_of('ending/srok.mll')[0])
    import extra  # leftover picture text: sonar label, battle command label, system/memory-card banners
    out['field/sonar.mld'] = extra.sonar(texindex.data_of('field/sonar.mld')[0])
    out['battle/command.mld'] = extra.command(out.get('battle/command.mld') or texindex.data_of('battle/command.mld')[0])
    out['opening.bnr'] = extra.bnr(texindex.data_of('opening.bnr')[0])
    out['ea_mc_banner.tpl'] = extra.mc_banner(texindex.data_of('ea_mc_banner.tpl')[0])
    return out
def apply_with_intro():
    out = _apply0()
    rel = INTRO[0]
    o, data = ci4_intro()
    b = bytearray(out.get(rel) or texindex.data_of(rel)[0])
    b[o:o + len(data)] = data
    out[rel] = bytes(b)
    return out
