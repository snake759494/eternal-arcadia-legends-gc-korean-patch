"""Dump textures of given files into tex/<file>_<k>.png and make contact sheets.
python tools/dumptex.py <glob> [...]"""
import sys, glob, os
sys.path.insert(0, os.path.dirname(__file__))
import gvr
from PIL import Image, ImageDraw

def src_bytes(f):
    r = os.path.relpath(f, 'ext/files')
    d = os.path.join('dec', r)
    if os.path.exists(d): return open(d, 'rb').read()
    return open(f, 'rb').read()

if __name__ == '__main__':
    os.makedirs('tex', exist_ok=True)
    tiles = []
    for g in sys.argv[1:]:
        for f in sorted(glob.glob(g)):
            b = src_bytes(f)
            for k, t in enumerate(gvr.find(b)):
                im = gvr.decode(b, t)
                if im is None: continue
                name = '%s_%d' % (os.path.basename(f), k)
                im.save('tex/%s.png' % name)
                tiles.append((name, im))
    # contact sheet(s): each tile scaled to max 256
    cols, cell = 4, 256
    for s in range(0, len(tiles), 16):
        sheet = Image.new('RGB', (cols * cell, 4 * (cell + 14)), (60, 60, 60))
        d = ImageDraw.Draw(sheet)
        for i, (name, im) in enumerate(tiles[s:s + 16]):
            x, y = i % cols * cell, i // cols * (cell + 14)
            im2 = im.copy(); im2.thumbnail((cell, cell))
            bg = Image.new('RGBA', im2.size, (60, 60, 60, 255)); bg.alpha_composite(im2)
            sheet.paste(bg.convert('RGB'), (x, y + 14))
            d.text((x + 2, y), name, fill=(255, 255, 0))
        sheet.save('tex/sheet_%03d.png' % (s // 16))
    print(len(tiles))
