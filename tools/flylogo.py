"""Opening fly-in logo (field/a299a02.mld): replace the kana glyph models ei090001-010 (flat glyphs)
and ei090101-110 (cloud trails extruded from glyph outlines) with Korean syllables cut from the
Korean full logo, so the pieces land exactly where the full logo sprite then shows them."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2
from PIL import Image
import gvr, njcm, logo

# logo texture px -> model units (fitted from the Japanese title bbox vs glyph model bbox)
def X(px): return -101.7 + (px - 20) * (201.6 / 444)
def Y(py): return 22.4 - (py - 22) * (43.9 / 207)
ZF, ZB, K = -147.47543, -83.10407, 1.84
SLOT = [1, 2, 3, 5, 6, 7, 8, 10]          # pieces that get 이 터 널 아 르 카 디 아; 4 and 9 hidden

def _vchunk(verts, normal):
    out = struct.pack('>II', (1 + 6 * len(verts)) << 16 | 41, len(verts) << 16)
    for v in verts: out += struct.pack('>6f', *v, *normal)
    return out + struct.pack('>I', 0xff)

def _schunk(hdr, strips):
    body = struct.pack('>H', len(strips))
    for L, vs in strips:
        body += struct.pack('>h', L)
        for i, u, v in vs: body += struct.pack('>Hhh', i, u, v)
    return struct.pack('>HH', hdr, len(body) // 2) + body + struct.pack('>H', 0xff)

def _rewrite(b, name, verts, strips):
    for nm, q in njcm.models(bytes(b)):
        if nm == name: break
    m = njcm.parse(bytes(b), q); base = m['base']
    ch = njcm.plist(bytes(b), base, m['pl'])
    s = [c for c in ch if 0x40 <= c[1] <= 0x4b][0]; end = [c for c in ch if c[1] == 0xff][0]
    hdr = struct.unpack('>H', b[base + s[0]:base + s[0] + 2])[0]
    sc = _schunk(hdr, strips); budget = end[0] + 2 - s[0]
    assert len(sc) <= budget, (name, len(sc), budget)
    b[base + s[0]:base + s[0] + len(sc)] = sc
    vbudget = len(m['verts']) * 24 + 12
    normal = struct.unpack('>3f', b[m['verts'][0][0] + 12:m['verts'][0][0] + 24])
    vc = _vchunk(verts, normal); assert len(vc) <= vbudget, (name, len(vc), vbudget)
    b[base + m['vl']:base + m['vl'] + len(vc)] = vc
    xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    r = max(((v[0] - c[0]) ** 2 + (v[1] - c[1]) ** 2 + (v[2] - c[2]) ** 2) ** .5 for v in verts) + 0.01
    b[base + m['mdl'] + 8:base + m['mdl'] + 24] = struct.pack('>4f', *c, r)
    return len(m['verts']), (budget - 8) // 6

def _contours(alpha, budget_pts, budget_entries):
    m = (alpha >= 128).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c[:, 0, :] for c in cs if cv2.contourArea(c) > 12]
    eps = 0.5
    while True:
        ps = [cv2.approxPolyDP(c.reshape(-1, 1, 2), eps, True)[:, 0, :] for c in cs]
        ps = [p for p in ps if len(p) >= 3]
        n = sum(len(p) for p in ps)
        if n <= budget_pts and (n + len(ps)) * 2 + (n // 24 + 2 * len(ps)) * 3 <= budget_entries: return ps
        eps *= 1.25

def apply(b, orig=None):
    b = bytearray(b)
    ts = list(gvr.find(bytes(b)))
    big = ts[15]; full = logo.apply(gvr.decode(bytes(orig or b), big), logo.OPEN)
    # flash silhouette (ei090505, 128x128 RGB5A3): white, alpha = dilated full-logo alpha
    from PIL import ImageFilter
    sil = ts[14]
    m = full.getchannel('A').resize((sil['w'], sil['h']), Image.BILINEAR).filter(ImageFilter.MaxFilter(5))
    w = Image.new('RGBA', m.size, (255, 255, 255, 255)); w.putalpha(m)
    d = gvr.encode(w, sil); b[sil['data']:sil['data'] + len(d)] = d
    syl = logo.open_syllables()
    for piece in range(1, 11):
        gname, tname = 'ei0900%02d' % piece, 'ei0901%02d' % piece
        tex = ts[16 + piece]
        if piece not in SLOT:
            z = [(0.0, 0.0, ZF)] * 4
            _rewrite(b, gname, z, [(4, [(3, 0, 0), (2, 0, 0), (1, 0, 0), (0, 0, 0)])])
            _rewrite(b, tname, z, [(4, [(3, 0, 0), (2, 0, 0), (1, 0, 0), (0, 0, 0)])])
            n = tex['w'] * tex['h'] // 2
            b[tex['data']:tex['data'] + n] = bytes([0, 0, 0, 0, 255, 255, 255, 255]) * (n // 8)
            continue
        ch, crop, (px, py) = syl[SLOT.index(piece)]
        x0, x1, y0, y1 = X(px), X(px + crop.width), Y(py + crop.height), Y(py)
        # flat glyph: textured quad, TL BL TR BR like the sprite models
        _rewrite(b, gname, [(x0, y1, ZF), (x0, y0, ZF), (x1, y1, ZF), (x1, y0, ZF)],
                 [(4, [(3, 256, 255), (2, 256, 0), (1, 0, 255), (0, 0, 0)])])
        im = crop.resize((tex['w'], tex['h']), Image.LANCZOS)
        d = gvr.encode(im, dict(tex, rgba=True)); b[tex['data']:tex['data'] + len(d)] = d
        # cloud trail: extrude outline of the syllable (front z=ZF, back = xy*K at z=ZB)
        for nm, q in njcm.models(bytes(b)):
            if nm == tname: break
        mt = njcm.parse(bytes(b), q); ch_ = njcm.plist(bytes(b), mt['base'], mt['pl'])
        s = [c for c in ch_ if 0x40 <= c[1] <= 0x4b][0]; e = [c for c in ch_ if c[1] == 0xff][0]
        ent = (e[0] + 2 - s[0] - 10) // 6
        polys = _contours(np.array(crop)[..., 3], len(mt['verts']) // 2, ent)
        half = len(mt['verts']) // 2
        nf = sum(len(p) for p in polys); assert nf <= half
        verts = [None] * (2 * half); strips = []; k = 0
        for p in polys:
            seq = list(range(k, k + len(p))) + [k]; u = 0.0; pairs = []; prev = None
            for i in seq:
                qx, qy = p[i - k]; fx, fy = X(px + qx), Y(py + qy)
                verts[i] = (fx, fy, ZF); verts[half + i] = (fx * K, fy * K, ZB)
                if prev is not None: u += ((fx - prev[0]) ** 2 + (fy - prev[1]) ** 2) ** .5 * 6
                prev = (fx, fy); pairs.append((i, int(u) % 30000))
            for a in range(0, len(pairs) - 1, 24):   # strips of <= 25 pairs like the original
                seg = pairs[a:a + 25]
                vs = []
                for i, uu in seg: vs += [(i, uu, 255), (half + i, uu, 0)]
                strips.append((-len(vs), vs))
            k += len(p)
        for i in range(2 * half):                    # pad unused vertices onto the first one
            if verts[i] is None: verts[i] = verts[0] if i < half else verts[half]
        if not os.environ.get('NOTRAIL'): _rewrite(b, tname, verts, strips)
    return bytes(b)

if __name__ == '__main__':
    src = sys.argv[1]
    out = apply(open(src, 'rb').read())
    for nm, q in njcm.models(out):
        if nm.startswith('ei0900') or nm.startswith('ei0901'):
            if nm == 'ei090011': continue
            m = njcm.parse(out, q); xs = [v[1][0] for v in m['verts']]
            print(nm, len(xs), round(min(xs), 1), round(max(xs), 1))
