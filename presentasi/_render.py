"""Render presentasi/index.html jadi frame atau MP4 (dipakai lokal & GitHub Actions).
python3 _render.py cek 2.5 8 15      -> simpan PNG kontak di /tmp/cek_*.jpg
python3 _render.py video out.mp4     -> video tanpa suara (30 fps)
"""
import sys, subprocess, pathlib, json
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
URL = (ROOT / 'index.html').as_uri() + '?render=1'
FPS = 30

def buka(p):
    b = p.chromium.launch(args=['--allow-file-access-from-files', '--disable-web-security'])
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.goto(URL)
    pg.evaluate('window.siap')
    return b, pg

mode = sys.argv[1]
with sync_playwright() as p:
    b, pg = buka(p)
    if mode == 'cek':
        for t in sys.argv[2:]:
            pg.evaluate(f'render({t})')
            pg.screenshot(path=f'/tmp/cek_{t}.jpg', type='jpeg', quality=80)
    elif mode == 'info':
        print(json.dumps(pg.evaluate('({taps:TAPS,whoosh:WHOOSH,dur:DUR})')))
    else:
        out = sys.argv[2]
        dur = pg.evaluate('DUR')
        ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS),
                               '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                               '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        n = int(dur * FPS)
        for i in range(n):
            pg.evaluate(f'render({i / FPS})')
            ff.stdin.write(pg.screenshot(type='jpeg', quality=94))
            if i % 150 == 0:
                print(i, '/', n, flush=True)
        ff.stdin.close(); ff.wait()
    b.close()
