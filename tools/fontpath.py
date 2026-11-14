"""Locate font files: repo root, repo/fonts, or the repo's parent folder (see docs/FONT_CREDITS.md)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def F(name):
    for d in (ROOT, os.path.join(ROOT, 'fonts'), os.path.dirname(ROOT)):
        p = os.path.join(d, name)
        if os.path.exists(p): return p
    raise FileNotFoundError('font not found: %s (put it in the repo root or fonts/)' % name)
