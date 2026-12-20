"""Eternal Arcadia Legends Korean patch builder.
python tools/build.py [--test]
"""
import json, os, re, sys, glob, struct, subprocess, shutil
sys.path.insert(0, os.path.dirname(__file__))
import font as FONT, iso, extract_sct, texpatch, extract_enemy

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = W + '/ext/files/'
DEC = W + '/dec/'
TX = W + '/text/'
TMP = W + '/tmp/'
AKLZ = W + '/tools/bin/aklzc.exe'
ORIG = W + '/orig.iso'
GAME = os.path.dirname(W)
OUT_ISO = os.environ.get('OUT_ISO', W + '/Eternal Arcadia Legends (Japan) [KOR].iso')

import hashlib, itertools
from concurrent.futures import ThreadPoolExecutor
def H(s):  # translation key: no Japanese source text is shipped
    return hashlib.sha1(s.encode('utf8')).hexdigest()[:16]

HAN = re.compile('[\uac00-\ud7a3]')
# Korean-side normalisation to SJIS-representable characters
NORM = {'~': '～', '“': '「', '”': '」', '‘': '『', '’': '』', '"': '「', '·': '・', '-': '－',
        '+': '＋', '/': '／', '&': '＆', '…': '…', '♪': '♪', '♥': '♥', '・': '・', '‥': '‥', '—': '―'}

class Enc:
    def __init__(self, cmap): self.cmap = cmap
    def enc(self, s, half_space=False, half_sp=True):
        out = bytearray(); i = 0
        while i < len(s):
            c = s[i]
            if c == '\\':  # control code: copy \x or \x(...)
                m = re.match(r'\\[a-z](\([^)]*\))?', s[i:])
                code = m.group(0)
                if code.startswith('\\h('):
                    out += b'\\h(' + self.enc(code[3:-1], half_space) + b')'
                else:
                    out += code.encode('cp932')
                i += len(code); continue
            if c == '%':
                m = re.match(r'%[-+0-9.]*[a-zA-Z]', s[i:])
                if m:
                    out += m.group(0).encode(); i += len(m.group(0)); continue
                out += '％'.encode('cp932'); i += 1; continue
            if c == '\n':
                out += b'\n'; i += 1; continue
            if c in self.cmap:
                out += struct.pack('>H', self.cmap[c])
            elif c == ' ':
                out += b' ' if (half_space or half_sp) else '　'.encode('cp932')
            elif c in '!?':
                out += c.encode() if half_space else chr(ord(c) + 0xFEE0).encode('cp932')
            elif '0' <= c <= '9' or 'A' <= c <= 'Z' or 'a' <= c <= 'z' or c in '.,:()':
                out += c.encode() if half_space else chr(ord(c) + 0xFEE0).encode('cp932')
            elif half_space and ord(c) < 0x80:
                out += c.encode()
            else:
                c2 = NORM.get(c, c)
                out += c2.encode('cp932')
            i += 1
        return bytes(out)
    def fit(self, s, cap):
        """encode so len+1 <= cap; try progressively compact forms"""
        for half in (False, True):
            e = self.enc(s, half)
            if len(e) + 1 <= cap: return e
        s2 = s.replace('……', '…')
        e = self.enc(s2, True)
        if len(e) + 1 <= cap: return e
        return None
    def fit_plain(self, s, cap):
        return self.fit(s, cap)

def load_tr(prefix):
    out = {}
    for p in sorted(glob.glob(TX + 'tr_' + prefix + '*.json')):
        out.update({int(k) if k.isdigit() else k: v for k, v in json.load(open(p, encoding='utf8')).items()})
    return out

POOL = ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2))
_seq = itertools.count()

def _recompress(raw, n):
    a, b = TMP + 'r%d.bin' % n, TMP + 'r%d.z' % n
    open(a, 'wb').write(raw)
    subprocess.run([AKLZ, 'e', a, b], check=True)
    out = open(b, 'rb').read()
    os.remove(a); os.remove(b)
    return out

def recompress(raw, dst):
    """returns a future; main() collects the results"""
    os.makedirs(TMP, exist_ok=True)
    return POOL.submit(_recompress, raw, next(_seq))

def collect_chars(strings):
    cs = set()
    for s in strings:
        cs.update(HAN.findall(s))
    return sorted(cs)

def patch_sct(enc, tr, report):
    """tr: {jp string: ko string}. returns {fst path: compressed bytes}"""
    files = {}
    for f in sorted(glob.glob(DEC + 'field/*.sct')):
        raw = bytearray(open(f, 'rb').read())
        changed = False
        for s, rawjp, slot in list(extract_sct.strings(bytes(raw))):
            jp = rawjp.decode('cp932')
            ko = tr.get(H(jp))
            if not ko: continue
            e = enc.fit(ko, slot)
            if e is None:
                report.append(('OVER', os.path.basename(f), jp, ko, slot)); continue
            raw[s:s + slot] = e + b'\0' * (slot - len(e))
            changed = True
        if changed:
            files['field/' + os.path.basename(f)] = recompress(bytes(raw), None)
    return files

def patch_dol(enc, report):
    b = bytearray(open(W + '/ext/sys/main.dol', 'rb').read())
    src = {str(u['off']): u for u in json.load(open(TX + 'dol.json', encoding='utf8'))}
    n = 0
    for p in sorted(glob.glob(TX + 'tr_dol_*.json')):
        for k, ko in json.load(open(p, encoding='utf8')).items():
            if not ko: continue
            u = src[k]; off, cap = u['off'], u['cap']
            e = enc.fit_plain(ko, cap)
            if e is None:
                report.append(('DOLOVER', k, u['jp'], ko, cap)); continue
            b[off:off + cap] = e + b'\0' * (cap - len(e))
            n += 1
    print('dol strings', n)
    return bytes(b)

def dol_texts():
    out = []
    for p in sorted(glob.glob(TX + 'tr_dol_*.json')):
        out += [v for v in json.load(open(p, encoding='utf8')).values() if v]
    return out

def enemy_tr():
    return dict(l.rstrip(chr(10)).split(chr(9)) for l in open(TX + 'tr_enemy.tsv', encoding='utf8') if chr(9) in l)

def patch_enemy(enc, tr, report):
    files = {}
    for rel in extract_enemy.files():
        b = bytearray(extract_enemy.data(rel)); ch = False
        for p, jp in list(extract_enemy.records(bytes(b))):
            ko = tr.get(H(jp))
            if not ko: continue
            e = enc.fit(ko, 21)
            if e is None: report.append(('ENOVER', rel, jp, ko, 21)); continue
            b[p:p + 21] = e + bytes([0]) + bytes([255]) * (20 - len(e)); ch = True
        if ch: files[rel] = recompress(bytes(b), None) if os.path.exists(DEC + rel) else bytes(b)
    return files

def main(test=False):
    report = []
    sct = json.load(open(TX + 'sct.json', encoding='utf8'))
    if test:
        tr = {}
        for u in sct:
            tr[H(u['jp'])] = '\\h(《바이스》)안녕하세요! 한글 테스트입니다.\\n두 번째 줄도 잘 나오나요?\\e'
    else:
        tr = {}
        for p in sorted(glob.glob(TX + 'tr_sct_*.json')): tr.update(json.load(open(p, encoding='utf8')))
    etr = enemy_tr()
    chars = collect_chars(list(tr.values()) + dol_texts() + list(etr.values()))
    fontbytes, cmap = FONT.build(chars, EXT + 'FontData.jp')
    enc = Enc(cmap)
    files = {'FontData.jp': fontbytes}
    files.update(patch_sct(enc, tr, report))
    files.update(patch_enemy(enc, etr, report))
    for rel, raw in texpatch.apply().items():
        files[rel] = recompress(raw, None) if os.path.exists(DEC + rel) else raw
    files = {k: v if isinstance(v, (bytes, bytearray)) else v.result() for k, v in files.items()}
    dol = patch_dol(enc, report)
    print('hangul', len(chars), 'files', len(files), 'over', sum(1 for r in report if r[0] == 'OVER'))
    json.dump(report, open(W + '/report.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    # Never pad AKLZ files: the game's unpacker stops at the end of the *file*, not at the unpacked size,
    # so trailing zeros are decoded as extra matches and written past the buffer (issue #1).
    for k, v in files.items():  # the game may read into fixed-size buffers: in-memory size must never grow
        o = open(EXT + k, 'rb').read(16)
        if o[:4] == b'AKLZ': assert v[:4] == b'AKLZ' and v[12:16] == o[12:16], 'unpacked size changed: ' + k
        else: assert len(v) == os.path.getsize(EXT + k), 'raw size changed: ' + k
    iso.build(ORIG, OUT_ISO, files, dol)
    subprocess.run([sys.executable, W + '/tools/patch_extra2.py', OUT_ISO], check=True)  # enemy cards, ship plates, captions
    print('built', OUT_ISO)

if __name__ == '__main__':
    main('--test' in sys.argv)
