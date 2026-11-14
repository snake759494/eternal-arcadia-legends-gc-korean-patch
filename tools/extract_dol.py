"""Extract SJIS strings from main.dol data sections -> text/dol.json"""
import re, json, struct
pat = re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x20-\x7e\x0a])+\x00')

def strings(b, lo=0x2a92a0):
    for m in pat.finditer(b, lo):
        raw = m.group()[:-1]
        try: t = raw.decode('cp932')
        except UnicodeDecodeError: continue
        if not re.search('[\u3040-\u30ff\u4e00-\u9fff\uff10-\uff5a]', t): continue
        # require that the string begins right after a NUL (or is aligned) to avoid partial matches
        s = m.start()
        # trim leading garbage single bytes: string must start on a byte preceded by NUL
        if b[s - 1] != 0:
            continue
        yield s, t, len(raw) + 1

if __name__ == '__main__':
    b = open('ext/sys/main.dol', 'rb').read()
    out = []
    for s, t, cap in strings(b):
        out.append({'off': s, 'jp': t, 'cap': cap})
    json.dump(out, open('text/dol.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(len(out), sum(len(u['jp']) for u in out))
