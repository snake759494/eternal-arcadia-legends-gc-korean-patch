"""Leftover Japanese picture text: sonar 'remaining' label, battle command 'undecided' label, opening.bnr + memory-card banner."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, gvr, logo
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from fontpath import F as _F
GM = _F('Galmuri9.ttf')

def bitmap_text(im, x, y, s, col, font=GM, size=10):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).text((x, y), s, font=ImageFont.truetype(font, size), fill=255)
    m = m.point(lambda v: 255 if v > 100 else 0)
    im.paste(Image.new('RGBA', im.size, col + (255,)), (0, 0), m); return im

def sonar(b):  # CMPR 256: label at x72-91 y196-203 inside a black bar
    b = bytearray(b); t = list(gvr.find(bytes(b)))[0]
    im = gvr.decode(bytes(b), t).convert('RGBA'); a = np.array(im)
    col = tuple(int(v) for v in np.median(a[196:204, 72:92][(a[196:204, 72:92, 1] > 150)][:, :3], 0))
    a[195:205, 70:100, :3] = a[200, 120, :3]; im = Image.fromarray(a, 'RGBA')
    im = bitmap_text(im, 72, 194, '남은', col)
    d = gvr.encode(im, dict(t, color=1)); b[t['data']:t['data'] + len(d)] = d; return bytes(b)

def command(b):  # #1: top-left label -> '미정'
    b = bytearray(b); t = list(gvr.find(bytes(b)))[1]
    im = gvr.decode(bytes(b), t).convert('RGBA'); a = np.array(im)
    a[0:23, 0:30] = 0; im = Image.fromarray(a, 'RGBA')
    m = Image.new('L', (120, 80), 0); ImageDraw.Draw(m).text((0, 0), '미정', font=ImageFont.truetype(_F('NanumSquareNeo-dEb.ttf'), 72), fill=255)
    m = m.crop(m.getbbox()); m = m.resize((m.width * 18 // m.height, 18), Image.LANCZOS)
    g = Image.new('RGBA', m.size, (255, 255, 255, 0)); g.putalpha(m); im.alpha_composite(g, (1, 2))
    d = gvr.encode(im, t); b[t['data']:t['data'] + len(d)] = d; return bytes(b)

def kor_logo(a, box):
    """erase the Japanese logo in box (x0,y0,x1,y1) of an RGB array, draw the Korean one."""
    x0, y0, x1, y1 = box; r, g, bl = [a[..., k].astype(int) for k in range(3)]
    warm = (r > 150) & (r > bl + 40) | ((r > 200) & (g > 200) & (bl > 200))
    m = np.zeros(warm.shape, bool); m[y0:y1, x0:x1] = warm[y0:y1, x0:x1]
    m = ndimage.binary_dilation(m, iterations=2); m[:, :x0] = False
    a = cv2.inpaint(np.ascontiguousarray(a[..., :3]), m.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    out = Image.fromarray(a).convert('RGBA')
    w = x1 - x0
    l1 = logo.styled('이터널 아르카디아', 60, (255, 236, 90), (240, 80, 10), w, 15)
    l2 = logo.styled('레전드', 60, (255, 250, 150), (230, 180, 20), w // 2, 11, shear=0.15, s1=4, s2=8)
    out.alpha_composite(l1, (x0 + (w - l1.width) // 2, y0 + 1))
    out.alpha_composite(l2, (x0 + (w - l2.width) // 2 + 6, y0 + 16))
    return out

def c5a3(v):
    if v & 0x8000: return ((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31, 255)
    return ((v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17, (v >> 12 & 7) * 36)
def to5a3(c):
    r, g, b_ = c[:3]; return 0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b_ >> 3

def bnr(b):  # 96x32 RGB5A3 at 0x20
    b = bytearray(b); t = dict(fmt=5, w=96, h=32, data=0x20, pf=0)
    a = np.array(gvr.decode(bytes(b), t).convert('RGB'))
    im = kor_logo(a, (24, 0, 96, 32))
    d = gvr.encode(im, t); b[0x20:0x20 + len(d)] = d; return bytes(b)

def mc_banner(b):  # TPL CI8 96x32 with RGB5A3 palette
    b = bytearray(b); ih, ph = struct.unpack('>II', b[0xc:0x14]); H, Wd, F, D = struct.unpack('>HHII', b[ih:ih + 12])
    cnt, _, _, pf, pd = struct.unpack('>HBBII', b[ph:ph + 12])
    pal = np.array([c5a3(x) for x in struct.unpack('>%dH' % cnt, b[pd:pd + 2 * cnt])], np.uint8)
    px = np.frombuffer(bytes(b[D:D + Wd * H]), np.uint8).reshape(H // 4, Wd // 8, 4, 8).swapaxes(1, 2).reshape(H, Wd)
    im = kor_logo(pal[px][..., :3].copy(), (4, 0, 92, 32)).convert('RGB')
    q = im.quantize(cnt, Image.MEDIANCUT); P = np.array(q.getpalette()[:3 * cnt]).reshape(-1, 3)
    P = np.vstack([P, np.zeros((cnt - len(P), 3), int)])
    newpx = np.array(q, np.uint8)
    b[pd:pd + 2 * cnt] = struct.pack('>%dH' % cnt, *[to5a3([int(v) for v in c]) for c in P])
    b[D:D + Wd * H] = newpx.reshape(H // 4, 4, Wd // 8, 8).swapaxes(1, 2).tobytes()
    return bytes(b)
