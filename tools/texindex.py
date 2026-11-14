"""Index every GVRT texture on disc by hash of its pixel data -> text/texindex.json
{hash: [[fstpath, gvrt_offset], ...]}  (fstpath relative to files/, data taken from decompressed copy if AKLZ)"""
import os, sys, glob, json, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import gvr
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def data_of(rel):
    d = os.path.join(W, 'dec', rel)
    if os.path.exists(d): return open(d, 'rb').read(), True
    return open(os.path.join(W, 'ext/files', rel), 'rb').read(), False

def tex_hash(b, t):
    bw, bh, bpp = gvr.BLK[t['fmt']]
    W_ = (t['w'] + bw - 1) // bw * bw; H_ = (t['h'] + bh - 1) // bh * bh
    n = W_ * H_ * bpp // 8
    return hashlib.sha1(bytes([t['fmt']]) + t['w'].to_bytes(2, 'big') + t['h'].to_bytes(2, 'big') + b[t['data']:t['data'] + n]).hexdigest()[:16]

if __name__ == '__main__':
    idx = {}
    root = os.path.join(W, 'ext/files')
    for f in glob.glob(root + '/**/*', recursive=True):
        if not os.path.isfile(f) or f.endswith(('.dsp', '.samp', '.sct', '.std', '.sst', '.info')): continue
        rel = os.path.relpath(f, root).replace('\\', '/')
        b, z = data_of(rel)
        if b'GVRT' not in b: continue
        for t in gvr.find(b):
            idx.setdefault(tex_hash(b, t), []).append([rel, t['off']])
    json.dump(idx, open(os.path.join(W, 'text/texindex.json'), 'w'))
    print(len(idx), sum(len(v) for v in idx.values()))
