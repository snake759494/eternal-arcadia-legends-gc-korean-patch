"""python tools/texcopies.py file.mld:k ...  -> list where identical texture appears"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import gvr, texindex
W = texindex.W
idx = json.load(open(W + '/text/texindex.json'))
def ident(spec):
    rel, k = spec.rsplit(':', 1)
    b, z = texindex.data_of(rel)
    t = list(gvr.find(b))[int(k)]
    return texindex.tex_hash(b, t), t
if __name__ == '__main__':
    for spec in sys.argv[1:]:
        h, t = ident(spec)
        locs = idx.get(h, [])
        print(spec, h, t['fmt'], t['w'], t['h'], len(locs), sorted(set(l[0] for l in locs))[:8])
