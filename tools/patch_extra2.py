"""Apply extra2 (model/map picture text) to every copy in the KOR ISO in place (via iso.build)."""
import os, sys, struct, subprocess, shutil
sys.path.insert(0, os.path.dirname(__file__))
import iso, aklz, gvr, extra2
from multiprocessing import Pool
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = sys.argv[1] if len(sys.argv) > 1 else W + '/Eternal Arcadia Legends (Japan) [KOR].iso'
A = W + '/tools/bin/aklzc.exe'
J = None
def rd_iso(f, fst, p, n):
    o, s = struct.unpack('>II', fst[p[n] * 12 + 4:p[n] * 12 + 12]); f.seek(o); return f.read(s)
def init():
    global J, F, FST, P
    F = open(K, 'rb'); _, _, FST, P = iso.read_fst(F)
    def get(n):
        b = rd_iso(F, FST, P, n); return aklz.dec(b) if b[:4] == b'AKLZ' else b
    J = extra2.jobs(get)
def work(n):
    raw = rd_iso(F, FST, P, n); z = raw[:4] == b'AKLZ'
    if z:
        try: b = aklz.dec(raw)
        except Exception: return n, None, 0
    else: b = raw
    if b'GVRT' not in b: return n, None, 0
    b2, k = extra2.patch_file(b, J)
    if not k: return n, None, 0
    if z:
        t = W + '/tmp/%d' % os.getpid(); open(t + '.bin', 'wb').write(b2)
        subprocess.run([A, 'e', t + '.bin', t + '.z'], check=True); b2 = open(t + '.z', 'rb').read()
    return n, b2, k
def has_target(n):
    """cheap pre-filter on the already unpacked original: does this file hold any target texture?"""
    p = W + '/dec/' + n
    if not os.path.exists(p): p = W + '/ext/files/' + n
    b = open(p, 'rb').read()
    return any(extra2.thash(b, t) in J for t in gvr.find(b))
if __name__ == '__main__':
    os.makedirs(W + '/tmp', exist_ok=True)
    f = open(K, 'rb'); _, _, fst, p = iso.read_fst(f); f.close()
    names = [n for n in p if n.split('/')[0] in ('bchara', 'field', 'battle', 'beff', 'title', 'ending')]
    init(); names = [n for n in names if has_target(n)]; F.close()
    with Pool(max(1, (os.cpu_count() or 2) - 1), initializer=init) as pl: res = pl.map(work, names, chunksize=2)
    files = {n: b for n, b, k in res if b}
    print('files', len(files), 'textures', sum(k for n, b, k in res))
    iso.build(K, W + '/tmp/new.iso', files)
    os.replace(W + '/tmp/new.iso', K); shutil.rmtree(W + '/tmp')
