"""python3 _render.py cek t1 t2 ... | info | video out.mp4"""
import sys, subprocess, pathlib, json
from playwright.sync_api import sync_playwright
URL=(pathlib.Path(__file__).resolve().parent/'index.html').as_uri()+'?render=1'
FPS=30
mode=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--allow-file-access-from-files'])
    pg=b.new_page(viewport={'width':1920,'height':1080}); pg.goto(URL)
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.evaluate('window.siap')
    if mode=='cek':
        for t in sys.argv[2:]:
            pg.evaluate(f'render({t})'); pg.screenshot(path=f'/tmp/c_{t}.jpg',type='jpeg',quality=82)
    elif mode=='info':
        print(json.dumps(pg.evaluate('window.SFXLIST')))
    else:
        out=sys.argv[2]; n=int(pg.evaluate('DUR')*FPS)
        ff=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for i in range(n):
            pg.evaluate(f'render({i/FPS})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=94))
            if i%150==0: print(i,'/',n,flush=True)
        ff.stdin.close(); ff.wait()
    if errs: print('ERR',errs[:5])
    b.close()
