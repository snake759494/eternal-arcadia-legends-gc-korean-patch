import struct
def load(path='ext/files/FontData.jp'):
    b=open(path,'rb').read()
    n=(0x7550-0x50)//8
    tab=[struct.unpack('>HHI',b[0x50+8*i:0x58+8*i]) for i in range(n)]
    return b,tab
def glyph(b,e):
    f,sz,o=e
    d=b[o:o+sz]
    if f:
        out=bytearray()
        for i in range(0,len(d),2): out+=bytes([d[i]])*d[i+1]
        d=bytes(out)
    return d
def to_px(d):
    """I4 tiled 24x24 -> list of 576 values 0..15 (row-major)"""
    px=[0]*576
    for t in range(9):
        tx,ty=t%3,t//3
        for k in range(64):
            v=d[t*32+k//2]>>(4*(1-k%2))&15
            px[(ty*8+k//8)*24+tx*8+k%8]=v
    return px
def from_px(px):
    d=bytearray(288)
    for t in range(9):
        tx,ty=t%3,t//3
        for k in range(64):
            v=px[(ty*8+k//8)*24+tx*8+k%8]&15
            d[t*32+k//2]|=v<<(4*(1-k%2))
    return bytes(d)
def index(code):
    L,T=code>>8,code&0xff
    if 0x81<=L<=0x83 and T>=0x40: return 48+(L-0x81)*192+(T-0x40)
    if L==0x88 and T>=0x50: return 624+T-0x50
    if 0x89<=L<=0x97 and T>=0x40: return 800+(L-0x89)*192+(T-0x40)
    if L==0x84 and 0x40<=T<0x80: return 3680+T-0x40
    return None
