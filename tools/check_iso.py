"""python tools/check_iso.py <kor.iso>  -> verify that every changed file is safe to load:
raw files keep their size, AKLZ files keep their unpacked size and have no byte left after the last token
(the game's unpacker runs to the end of the file without checking the output size)."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso
from multiprocessing import Pool
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def tail(b):
    """(unused bytes after the last token, bytes written past the unpacked size)"""
    n = struct.unpack('>I', b[12:16])[0]; p = 16; o = 0
    while o < n:
        f = b[p]; p += 1
        for _ in range(8):
            if o >= n: break
            if f & 1: p += 1; o += 1
            else: o += (b[p + 1] & 15) + 3; p += 2
            f >>= 1
    return len(b) - p, o - n

def table(path):
    with open(path, 'rb') as f: _, _, t, P = iso.read_fst(f)
    return {n: struct.unpack('>II', t[i * 12 + 4:i * 12 + 12]) for n, i in P.items()}

def read(path, e):
    with open(path, 'rb') as f: f.seek(e[0]); return f.read(e[1])

def work(a):
    n, k, eo, ek = a
    o, b = read(W + '/orig.iso', eo), read(k, ek)
    if o == b: return None
    if o[:4] != b'AKLZ': return None if len(o) == len(b) else (n, 'raw size', len(o), len(b))
    if b[:4] != b'AKLZ' or b[12:16] != o[12:16]: return n, 'unpacked size'
    t = tail(b)
    return None if t == (0, 0) else (n, 'tail/overrun', t)

if __name__ == '__main__':
    k = sys.argv[1]; O, K = table(W + '/orig.iso'), table(k)
    js = [(n, k, O[n], K[n]) for n in O if O[n] != K[n]]
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as p: bad = [r for r in p.imap_unordered(work, js, 8) if r]
    for r in bad: print(r)
    print('checked', len(js), 'bad', len(bad)); sys.exit(bool(bad))
