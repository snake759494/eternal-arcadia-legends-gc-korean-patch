"""python tools/texview.py rel:k [scale] [out.png] [x0 y0 x1 y1] -> magnified view on magenta with 16px grid"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import gvr, texindex
from PIL import Image, ImageDraw
spec = sys.argv[1]; sc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
out = sys.argv[3] if len(sys.argv) > 3 else 'crop.png'
rel, k = spec.rsplit(':', 1)
b, _ = texindex.data_of(rel)
t = list(gvr.find(b))[int(k)]
im = gvr.decode(b, t)
if len(sys.argv) > 7:
    im = im.crop(tuple(int(v) for v in sys.argv[4:8]))
bg = Image.new('RGBA', im.size, (255, 0, 255, 255)); bg.alpha_composite(im)
bg = bg.resize((im.width * sc, im.height * sc), Image.NEAREST).convert('RGB')
d = ImageDraw.Draw(bg)
for x in range(0, im.width, 16): d.line([(x * sc, 0), (x * sc, bg.height)], fill=(0, 255, 0) if x % 64 == 0 else (0, 120, 0))
for y in range(0, im.height, 16): d.line([(0, y * sc), (bg.width, y * sc)], fill=(0, 255, 0) if y % 64 == 0 else (0, 120, 0))
bg.save(out)
print(t['fmt'], t['w'], t['h'])
