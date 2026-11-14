"""Validate a translation file.
python tools/check.py text/tr_sct_05.json     (kind inferred from name: sct / dol / misc)
Prints problems; exit code 1 if any.
Rules:
 - byte size: hangul & fullwidth = 2 bytes, ASCII (incl. space) = 1 byte; must be <= cap-1
   (sct: encoder uses fullwidth spaces/punct when room allows, half-width otherwise)
 - sct: same number of '\\n' as original, same trailing control (\\e or \\c), \\h(...) header kept,
        each line <= 20 columns (hangul/fullwidth = 1 col, ASCII = 0.5 col)
 - dol/misc: same number of real newlines as original
 - only characters encodable: hangul, ASCII, and characters that exist in Shift-JIS
"""
import json, sys, re, os
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAN = re.compile('[\uac00-\ud7a3]')

def nbytes(s):
    n = 0
    s = re.sub(r'\\[a-z](\([^)]*\))?', lambda m: 'x' * (len(m.group(0))) if not m.group(0).startswith('\\h(') else '\\h(' + m.group(0)[3:], s)
    for c in s:
        if ord(c) < 0x80: n += 1
        else: n += 2
    return n

def cols(line):
    return sum(0.5 if ord(c) < 0x80 else 1 for c in line)

def encodable(s):
    bad = []
    for c in s:
        if ord(c) < 0x80 or HAN.match(c): continue
        if c in '“”‘’·—': continue
        try: c.encode('cp932')
        except UnicodeEncodeError: bad.append(c)
    return bad

def check(path):
    name = os.path.basename(path)
    kind = 'sct' if 'sct' in name else ('dol' if 'dol' in name else 'misc')
    src = json.load(open(W + '/text/' + kind + '.json', encoding='utf8'))
    key = 'id' if kind == 'sct' else 'off'
    if kind == 'misc': key = 'id'
    byid = {str(u[key]): u for u in src}
    tr = json.load(open(path, encoding='utf8'))
    probs = []
    for k, ko in tr.items():
        u = byid.get(str(k))
        if u is None: probs.append((k, 'unknown id')); continue
        if ko == '' or ko is None: continue
        jp = u['jp']
        cap = u.get('slot') or u.get('cap')
        b = nbytes(ko)
        if b > cap - 1: probs.append((k, f'too long: {b} bytes > {cap-1}'))
        bad = encodable(ko)
        if bad: probs.append((k, 'unencodable chars: ' + ''.join(bad)))
        if kind == 'sct':
            if ko.count('\\n') != jp.count('\\n'): probs.append((k, f'line count {ko.count(chr(92)+"n")+1} != {jp.count(chr(92)+"n")+1}'))
            if not ko.startswith('\\h('): probs.append((k, 'missing \\h(...) header'))
            if jp[-2:] in ('\\e', '\\c') and ko[-2:] != jp[-2:]: probs.append((k, 'trailing code must be ' + jp[-2:]))
            body = re.sub(r'^\\h\([^)]*\)', '', ko)
            body = re.sub(r'\\[a-z](\([^)]*\))?', '', body.replace('\\n', '\n'))
            for ln in body.split('\n'):
                if cols(ln) > 20: probs.append((k, f'line too wide ({cols(ln)} cols > 20): {ln}'))
        else:
            if ko.count('\n') != jp.count('\n'): probs.append((k, 'newline count differs'))
    missing = [str(u[key]) for u in src if str(u[key]) not in tr]
    return probs

if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        pr = check(p)
        for k, m in pr: print(p, k, m)
        bad += len(pr)
        print(p, 'OK' if not pr else f'{len(pr)} problems')
    sys.exit(1 if bad else 0)
