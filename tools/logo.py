"""Korean title logo on title/ts900000.mld:0 (RGB5A3 1024x512)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from fontpath import F as _F
F = _F('NanumSquareNeo-eHv.ttf')
BOX = (40, 55, 600, 245)   # logo area
TM = (555, 120, 600, 150)

def styled(text, size, fill_top, fill_bot, w, h, shear=0.25, s1=6, s2=11):
    S = 4; f = ImageFont.truetype(F, size * S)
    l, t, r, b = f.getbbox(text, stroke_width=s2 * S)
    W, H = r - l + 40 * S, b - t + 40 * S
    def lay(sw):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).text((20 * S - l, 20 * S - t), text, font=f, fill=255, stroke_width=sw * S, stroke_fill=255)
        return m
    outer, inner, core = lay(s2), lay(s1), lay(0)
    grad = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(fill_top) * (1 - grad) + np.array(fill_bot) * grad) * np.ones((H, W, 3))
    img = np.zeros((H, W, 4))
    for m, col in ((outer, None), (inner, None), (core, None)): pass
    o = np.array(outer) / 255.; i_ = np.array(inner) / 255.; c = np.array(core) / 255.
    rgb = np.zeros((H, W, 3)); rgb[:] = (10, 40, 140)
    rgb = rgb * (1 - i_[..., None]) + np.array([255, 255, 255]) * i_[..., None]
    rgb = rgb * (1 - c[..., None]) + g * c[..., None]
    img = Image.fromarray(np.dstack([rgb, o * 255]).astype(np.uint8), 'RGBA')
    img = img.transform(img.size, Image.AFFINE, (1, shear, -shear * H * 0.5, 0, 1, 0), Image.BICUBIC)
    bb = img.getbbox(); img = img.crop(bb)
    img.thumbnail((w * S, h * S)); return img.resize((max(1, img.width // S), max(1, img.height // S)), Image.LANCZOS)

TITLE = dict(box=BOX, keeps=(TM, (406, 138, 460, 200)), leg=(210, 138, 406, 205),
             t1=(64, 48, 62, 520, 112), t2=(46, 215, 142, 175, 62, 6), small=False)
OPEN = dict(box=(0, 0, 512, 512), keeps=((470, 165, 512, 215), (330, 245, 385, 372)),
            leg=(135, 262, 335, 418), t1=(150, 6, 8, 470, 205), t2=(100, 140, 272, 190, 105, 8), small=True,
            open_it=1, largest=True, region=(88, 228, 512, 512),
            keeprects=((88, 240, 325, 512), (325, 250, 385, 512), (385, 292, 512, 512)), scrub=(160, 228, 512, 300))

def apply(im, cfg=TITLE):
    a = np.array(im).astype(np.int32)
    x0, y0, x1, y1 = cfg['box']
    sub = a[y0:y1, x0:x1]
    r, g, b, al = sub[..., 0], sub[..., 1], sub[..., 2], sub[..., 3]
    blue = (b > 150) & (r < 110) & (g > 50) & (al > 128)
    blue = ndimage.binary_opening(blue, iterations=cfg.get('open_it', 2))
    if 'region' in cfg:
        rx0, ry0, rx1, ry1 = cfg['region']; rm = np.zeros_like(blue); rm[ry0:ry1, rx0:rx1] = True; blue &= rm
    lab, n = ndimage.label(blue); sizes = ndimage.sum(blue, lab, range(1, n + 1))
    if cfg.get('largest'): banner = lab == (int(np.argmax(sizes)) + 1)
    else: banner = np.isin(lab, [k + 1 for k in range(n) if sizes[k] > 25])
    banner = ndimage.binary_fill_holes(ndimage.binary_closing(banner, iterations=6))
    banner = ndimage.binary_dilation(banner, iterations=1)
    keep = banner.copy()
    for kx0, ky0, kx1, ky1 in cfg.get('keeprects', ()):
        keep[ky0 - y0:ky1 - y0, kx0 - x0:kx1 - x0] = True
    for bx0, by0, bx1, by1 in cfg['keeps']:
        keep[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0] = True
    # feather/wing right of banner text and ragged banner tail
    title = (al > 0) & ~keep
    sub[title] = 0
    # erase the yellow Japanese subtitle word on banner (text + its navy outline) by inpainting with banner colours
    lx0, ly0, lx1, ly1 = [v - o for v, o in zip(cfg['leg'], (x0, y0, x0, y0))]
    reg = np.zeros(title.shape, bool); reg[ly0:ly1, lx0:lx1] = True
    yel = ((r > 170) & (g > 140) & (b < 170)) | ((r > 180) & (g > 180) & (b > 180)) | ((g < 75) & (r < 70))
    nonblue = ~((b > 150) & (r < 110) & (g > 75))
    hull = np.zeros_like(banner)
    for yy in range(banner.shape[0]):
        xs = np.nonzero(banner[yy])[0]
        if len(xs): hull[yy, xs.min():xs.max() + 1] = True
    vb = np.zeros_like(banner)
    for xx in range(banner.shape[1]):
        ys = np.nonzero(banner[:, xx])[0]
        if len(ys): vb[ys.min():ys.max() + 1, xx] = True
    hull &= vb
    txt = ndimage.binary_dilation((yel | nonblue) & reg & hull, iterations=3) & reg & hull
    pure = hull & ~nonblue & ~txt & (al > 200)
    for yy in range(txt.shape[0]):
        if txt[yy].any():
            src = pure[yy]
            if src.sum() < 5: src = pure[max(0, yy - 3):yy + 4].any(0)
            col = np.median(sub[max(0, yy - 1):yy + 2][:, src][..., :3].reshape(-1, 3), 0) if src.any() else (30, 100, 220)
            sub[yy, txt[yy], :3] = col; sub[yy, txt[yy], 3] = 255
    sub[reg & ~hull & nonblue] = 0
    if 'scrub' in cfg:  # title glyph bottoms overlapping banner top: drop warm/white pixels
        sx0, sy0, sx1, sy1 = cfg['scrub']; z = np.zeros(title.shape, bool); z[sy0:sy1, sx0:sx1] = True
        warm = (r > 140) & z
        for kx0, ky0, kx1, ky1 in cfg['keeps']: warm[ky0:ky1, kx0:kx1] = False
        warm = ndimage.binary_dilation(warm, iterations=2) & z
        sub[warm] = 0
    a[y0:y1, x0:x1] = sub
    out = Image.fromarray(a.astype(np.uint8), 'RGBA')
    sz, bx, by, bw, bh = cfg['t1']
    if cfg['small']:  # two lines to fill the square logo
        l1 = styled('이터널', sz, (255, 236, 90), (240, 80, 10), bw, bh // 2)
        l2 = styled('아르카디아', sz, (255, 236, 90), (240, 80, 10), bw, bh // 2)
        p1 = (bx + (bw - l1.width) // 2 - 40, by); p2 = (bx + (bw - l2.width) // 2, by + bh - l2.height)
        out.alpha_composite(l1, p1); out.alpha_composite(l2, p2)
        global OPEN_LINES; OPEN_LINES = [('이터널', l1, p1), ('아르카디아', l2, p2)]
    else:
        t1 = styled('이터널 아르카디아', sz, (255, 236, 90), (240, 80, 10), bw, bh + 8)
        out.alpha_composite(t1, (bx + (bw - t1.width) // 2, by + (bh - t1.height) // 2))
    sz, bx, by, bw, bh, s2 = cfg['t2']
    t2 = styled('레전드', sz, (255, 250, 150), (230, 180, 20), bw, bh, shear=0.15, s1=s2 // 2, s2=s2)
    t2 = t2.rotate(4, Image.BICUBIC, expand=True)
    out.alpha_composite(t2, (bx + (bw - t2.width) // 2, by + (bh - t2.height) // 2))
    return out

def open_banner(im):
    """a299a02 #11: banner piece of the fly-in logo (256x256 CMPR, squeezed ~2:1 by the mesh)."""
    a = np.array(im.convert('RGB'))
    r, g, b = [a[..., k].astype(int) for k in range(3)]
    blue = (b > 150) & (r < 90) & (g < 150)
    m = np.zeros(blue.shape, np.uint8); m[5:192, 52:186] = 1
    m = (m.astype(bool) & ~blue)
    m = ndimage.binary_dilation(m, iterations=2) & ~ndimage.binary_erosion(blue, iterations=6)
    m[:, :52] = False
    a = cv2.inpaint(a, m.astype(np.uint8), 5, cv2.INPAINT_TELEA)
    out = Image.fromarray(a).convert('RGBA')
    t = styled('레전드', 60, (255, 250, 150), (230, 180, 20), 400, 200, shear=0.15, s1=3, s2=7)
    t = t.resize((max(1, t.width * 125 // t.width), 120), Image.LANCZOS).rotate(-6, Image.BICUBIC, expand=True)
    out.alpha_composite(t, (58 + (125 - t.width) // 2, 50 + (125 - t.height) // 2))
    return out


def open_syllables(shear=0.25):
    """split the two Korean title lines along the italic slant into syllable layers.
    returns [(syllable, RGBA crop, (x0, y0) in logo texture px)]"""
    out = []
    f = ImageFont.truetype(F, 100)
    for text, im, (px, py) in OPEN_LINES:
        A = np.array(im); h, W = A.shape[:2]
        yy = np.arange(h)[:, None] - h / 2
        xs = np.arange(W)[None, :] + shear * yy          # unsheared column of each pixel
        al = ((A[..., 0] > 200) & (A[..., 2] < 120) & (A[..., 3] > 128)).astype(float)  # orange core only
        prof = np.zeros(int(W + shear * h) + 2)
        np.add.at(prof, np.clip((xs + shear * h / 2).astype(int), 0, len(prof) - 1), al)
        Wu = len(prof); tot = f.getlength(text); cuts = [-1e9]
        for i in range(1, len(text)):
            g = int(Wu * f.getlength(text[:i]) / tot); r = max(4, Wu // (6 * len(text)))
            lo, hi = max(1, g - r), min(Wu - 1, g + r)
            cuts.append(lo + int(np.argmin(prof[lo:hi])) - shear * h / 2)
        cuts.append(1e9)
        for i, ch in enumerate(text):
            m = (xs >= cuts[i]) & (xs < cuts[i + 1])
            B = A.copy(); B[..., 3] = np.where(m, B[..., 3], 0)
            c = Image.fromarray(B, 'RGBA'); bb = c.getbbox(); c = c.crop(bb)
            out.append((ch, c, (px + bb[0], py + bb[1])))
    return out
