import sys, subprocess, pathlib, json
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent
URL = (ROOT / 'index.html').as_uri() + '?render=1'
FPS = 30
mode = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--allow-file-access-from-files'])
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.evaluate('window.siap')
    if errs: print('ERR', errs)
    if mode == 'cek':
        for t in sys.argv[2:]:
            pg.evaluate(f'render({t})'); pg.screenshot(path=f'/tmp/s_{t}.jpg', type='jpeg', quality=80)
    elif mode == 'sfx':
        print(json.dumps(pg.evaluate('SFX')))
    else:
        out = sys.argv[2]; n = int(pg.evaluate('DUR') * FPS)
        ff = subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-',
            '-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',out], stdin=subprocess.PIPE)
        for i in range(n):
            pg.evaluate(f'render({i/FPS})'); ff.stdin.write(pg.screenshot(type='jpeg', quality=94))
            if i % 150 == 0: print(i, '/', n, flush=True)
        ff.stdin.close(); ff.wait()
    if errs: print('ERR', errs[:3])
    b.close()
