import sys,os,re,glob,json,collections
pat=re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x20-\x7e])+\x00')
def strings(b):
    for m in pat.finditer(b):
        s=m.start()
        if s%4 or b[s-4:s]!=b'\0\0\0\x1d' or not b[s:s+3]==b'\\h(': continue
        raw=m.group()[:-1]
        e=m.end()
        while e%4: e+=1
        yield s,raw,e-s   # slot bytes incl. terminator+padding
if __name__=='__main__':
    U={}; order=[]
    codes=collections.Counter()
    for f in sorted(glob.glob('dec/field/*.sct')):
        b=open(f,'rb').read()
        for s,raw,slot in strings(b):
            t=raw.decode('cp932')
            for c in re.findall(r'\[a-z]',t): codes[c]+=1
            if t not in U: U[t]={'id':len(order),'jp':t,'slot':slot,'files':[]} ; order.append(t)
            u=U[t]; u['slot']=min(u['slot'],slot)
            fn=os.path.basename(f)
            if fn not in u['files']: u['files'].append(fn)
    print(codes)
    json.dump([U[t] for t in order],open('text/sct.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print(len(order))
