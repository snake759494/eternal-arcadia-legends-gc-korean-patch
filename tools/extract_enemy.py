"""Find enemy records (20-byte SJIS name, NUL, 0xFF pad to 21 bytes, ffff at +24) in battle/field files -> text/enemy.json"""
import os, glob, json, re
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def data(rel):
    d = os.path.join(W, 'dec', rel)
    return open(d if os.path.exists(d) else os.path.join(W, 'ext/files', rel), 'rb').read()
def records(b):
    for m in re.finditer(rb'\xff\xff', b):
        p = m.start() - 24
        if p < 0: continue
        f = b[p:p + 21]; n = f.find(b'\0')
        if n < 2 or any(c != 0xff for c in f[n + 1:]): continue
        if not (0x81 <= f[0] <= 0x9f or 0xe0 <= f[0] <= 0xef): continue
        try: name = f[:n].decode('cp932')
        except UnicodeDecodeError: continue
        if not re.search('[\u3041-\u30fe\u4e00-\u9faf]', name): continue
        yield p, name
def files():
    root = os.path.join(W, 'ext/files')
    for g in ('battle/e*init*.dat', 'field/*.enp', 'battle/*.evp'):
        for f in sorted(glob.glob(os.path.join(root, g))):
            yield os.path.relpath(f, root).replace(os.sep, "/")
if __name__ == '__main__':
    names = {}
    for rel in files():
        for p, n in records(data(rel)): names.setdefault(n, 0); names[n] += 1
    json.dump(sorted(names), open(W + '/text/enemy.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(len(names))
