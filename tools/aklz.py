import struct
MAGIC=b'AKLZ~?Qd=\xcc\xcc\xcd'
def dec(b):
    assert b[:12]==MAGIC
    n=struct.unpack('>I',b[12:16])[0]
    out=bytearray(); win=bytearray(4096); wp=0xfee; p=16
    while len(out)<n:
        f=b[p]; p+=1
        for k in range(8):
            if len(out)>=n: break
            if f>>k&1:
                c=b[p]; p+=1; out.append(c); win[wp]=c; wp=(wp+1)&0xfff
            else:
                a,c=b[p],b[p+1]; p+=2
                o=a|((c&0xf0)<<4); l=(c&15)+3
                for i in range(l):
                    x=win[(o+i)&0xfff]; out.append(x); win[wp]=x; wp=(wp+1)&0xfff
    return bytes(out[:n])
def enc_raw(d):
    """no-compression encoding (all literals)"""
    out=bytearray(MAGIC+struct.pack('>I',len(d)))
    for i in range(0,len(d),8):
        ch=d[i:i+8]; out.append((1<<len(ch))-1); out+=ch
    return bytes(out)
