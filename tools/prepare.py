"""Prepare a build tree from the original disc.
python tools/prepare.py <Eternal Arcadia Legends (Japan).rvz|.iso> [DolphinTool.exe]
Creates orig.iso, ext/, dec/, text/sct.json, text/dol.json, text/enemy.json, text/texindex.json, tools/bin/aklzc.exe
"""
import os, sys, subprocess, hashlib, shutil
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO_MD5 = '325f0955cfd8324b96ef56ddeb82f29f'
def run(*a, **k): print('>', ' '.join(map(str, a))); subprocess.run(list(a), check=True, **k)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''): h.update(c)
    return h.hexdigest()
def main():
    src = sys.argv[1]; dt = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('DOLPHINTOOL', 'DolphinTool')
    os.chdir(W); orig = os.path.join(W, 'orig.iso')
    if src.lower().endswith('.rvz'): run(dt, 'convert', '-i', src, '-o', orig, '-f', 'iso')
    elif os.path.abspath(src) != orig: shutil.copyfile(src, orig)
    m = md5(orig)
    if m != ISO_MD5: sys.exit('orig.iso MD5 %s != %s (wrong dump)' % (m, ISO_MD5))
    if not os.path.isdir('ext'): run(dt, 'extract', '-i', orig, '-o', 'ext')
    exe = os.path.join(W, 'tools', 'bin', 'aklzc.exe')
    if not os.path.exists(exe): run('dotnet', 'build', '-c', 'Release', '-o', '../bin', cwd=os.path.join(W, 'tools', 'aklzc'))
    if not os.path.isdir('dec'): run(exe, 'dirdec', 'ext/files', 'dec')
    for t in ('extract_sct', 'extract_dol', 'extract_enemy', 'texindex'): run(sys.executable, 'tools/%s.py' % t)
    print('ready: python tools/build.py')
if __name__ == '__main__': main()
