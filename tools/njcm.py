"""Minimal GC Ninja chunk (NJCM, big-endian) reader for flat logo glyph models."""
import struct, re
def models(b):
    """yield (name, njcm_offset, body bytes offset) for NJTL+NJCM pairs"""
    for m in re.finditer(rb'NJTL', b):
        p = m.start(); n = struct.unpack('>I', b[p + 4:p + 8])[0]
        name = b[p + 0x1c:p + 0x24].decode('ascii', 'replace')
        q = b.find(b'NJCM', p)
        yield name, q
def parse(b, q):
    base = q + 8
    u32 = lambda o: struct.unpack('>I', b[base + o:base + o + 4])[0]
    f32 = lambda o: struct.unpack('>f', b[base + o:base + o + 4])[0]
    mdl = u32(4)
    obj = dict(flags=u32(0), pos=[f32(8 + 4 * i) for i in range(3)], scl=[f32(0x20 + 4 * i) for i in range(3)], child=u32(0x2c), sib=u32(0x30))
    vl, pl = u32(mdl), u32(mdl + 4)
    # vertex chunk
    h = u32(vl); typ = h & 0xff; size = h >> 16; cnt = u32(vl + 4) >> 16; ofs = u32(vl + 4) & 0xffff
    st = {34: 3, 41: 6}[typ]
    verts = [(base + vl + 8 + i * st * 4, [f32(vl + 8 + (i * st + k) * 4) for k in range(3)]) for i in range(cnt)]
    return dict(base=base, obj=obj, mdl=mdl, vl=vl, pl=pl, vtype=typ, verts=verts, ofs=ofs)
if __name__ == '__main__':
    import sys
    b = open(sys.argv[1], 'rb').read()
    for name, q in models(b):
        if not name.startswith('ei0900') and not name.startswith('ei0901'): continue
        try: m = parse(b, q)
        except Exception as e: print(name, 'ERR', e); continue
        xs = [v[1][0] for v in m['verts']]; ys = [v[1][1] for v in m['verts']]; zs = {round(v[1][2], 2) for v in m['verts']}
        print(name, hex(q), 'obj', m['obj']['flags'], [round(x, 1) for x in m['obj']['pos']], 'vt', m['vtype'], len(xs), 'x %.1f..%.1f y %.1f..%.1f' % (min(xs), max(xs), min(ys), max(ys)), zs if len(zs) < 3 else len(zs))

def plist(b, base, pl):
    """walk poly chunks; returns list of (offset, type, flags, info)"""
    u16 = lambda o: struct.unpack('>H', b[base + o:base + o + 2])[0]
    s16 = lambda o: struct.unpack('>h', b[base + o:base + o + 2])[0]
    out = []; o = pl
    while True:
        h = u16(o); t = h & 0xff; fl = h >> 8
        if t == 0xff: out.append((o, t, fl, None)); break
        if t == 0: o += 2; continue
        if 1 <= t <= 7: out.append((o, t, fl, None)); o += 2; continue
        if 8 <= t <= 9: out.append((o, t, fl, u16(o + 2))); o += 4; continue
        size = u16(o + 2)
        if 0x10 <= t <= 0x1f: out.append((o, t, fl, size)); o += 4 + size * 2; continue
        if 0x40 <= t <= 0x4b:
            hdr = u16(o + 4); n = hdr & 0x3fff; uo = hdr >> 14
            uv = t in (0x41, 0x42, 0x44, 0x45)
            p = o + 6; strips = []
            for _ in range(n):
                L = s16(p); p += 2; vs = []
                for _ in range(abs(L)):
                    if uv: vs.append((u16(p), s16(p + 2), s16(p + 4))); p += 6
                    else: vs.append((u16(p),)); p += 2
                    p += 2 * uo * 0
                strips.append((L, vs))
            out.append((o, t, fl, strips)); o += 4 + size * 2; continue
        raise ValueError('chunk %x at %x' % (t, o))
    return out
