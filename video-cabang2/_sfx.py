"""Bangun suara.mp3 (musik + efek) dari daftar SFXLIST. python3 _sfx.py sfx.json musik.mp3 keluar.mp3"""
import sys, json, numpy as np, subprocess, wave
SR=44100; ev=json.load(open(sys.argv[1])); N=SR*30
out=np.zeros(N,np.float32); rng=np.random.default_rng(5)
def env(n,a=.002,d=.2):
    t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/d)
def lp(x,k):
    if k<=1: return x
    y=np.convolve(x,np.ones(k,np.float32)/k,mode='same'); return y.astype(np.float32)
def noise(n): return rng.standard_normal(n).astype(np.float32)
def sine(f0,f1,n):
    t=np.arange(n)/SR; f=f0+(f1-f0)*t/(n/SR); return np.sin(2*np.pi*np.cumsum(f)/SR).astype(np.float32)
def make(k):
    if k=='whoosh': n=int(.7*SR); t=np.arange(n)/SR; e=np.sin(np.pi*t/.7)**2; x=noise(n)-lp(noise(n),40); return x*e*.5
    if k=='jump': n=int(.25*SR); t=np.arange(n)/SR; return (noise(n)-lp(noise(n),30))*np.sin(np.pi*t/.25)*.25
    if k=='thump': n=int(.3*SR); return sine(110,40,n)*env(n,.002,.09)*.8
    if k=='stomp': n=int(.5*SR); return (sine(130,35,n)*env(n,.002,.14)*1.0+lp(noise(n),12)*env(n,.001,.06)*.8)
    if k=='kick': n=int(.5*SR); return sine(160,50,n)*env(n,.002,.1)*.9+(noise(n)-lp(noise(n),20))*env(n,.001,.25)*.5
    if k=='shot': n=int(.35*SR); return lp(noise(n),3)*env(n,.0008,.07)*.8+sine(180,55,n)*env(n,.001,.1)*.7
    if k=='mg': n=int(.18*SR); return lp(noise(n),3)*env(n,.0008,.04)*.55+sine(150,60,n)*env(n,.001,.05)*.5
    if k=='slash': n=int(.35*SR); t=np.arange(n)/SR; return (noise(n)-lp(noise(n),8))*np.sin(np.pi*np.minimum(1,t/.3))**2*.5
    if k=='cut': n=int(.6*SR); return (sine(2400,2400,n)+sine(3600,3600,n)*.6)*env(n,.001,.12)*.3+(noise(n)-lp(noise(n),6))*env(n,.001,.05)*.4
    if k=='punch': n=int(.4*SR); return sine(120,45,n)*env(n,.001,.08)*1.0+lp(noise(n),6)*env(n,.001,.05)*.7
    if k=='boing': n=int(.35*SR); return sine(260,720,n)*env(n,.005,.18)*.45
    if k=='boom': n=int(1.4*SR); return lp(noise(n),30)*env(n,.002,.4)*1.3+sine(90,28,n)*env(n,.002,.35)*1.0
    if k=='pop': n=int(.5*SR); return (sine(1200,1200,n)+sine(1800,1800,n)*.5)*env(n,.002,.18)*.28
    if k=='chime':
        n=int(1.6*SR); y=np.zeros(n,np.float32)
        for i,f in enumerate([660,880,1320,1760]):
            s=int(i*.09*SR); m=n-s; y[s:]+=sine(f,f,m)*env(m,.004,.5)*.35
        return y
    return np.zeros(10,np.float32)
for t,k in ev:
    s=make(k); i=int(max(0,t)*SR); j=min(N,i+len(s)); out[i:j]+=s[:j-i]
out=np.tanh(out*1.1).astype(np.float32)
w=wave.open('/tmp/sfx.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*30000).astype(np.int16).tobytes()); w.close()
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',sys.argv[2],'-i','/tmp/sfx.wav','-filter_complex',
 '[0]atrim=0:30,afade=t=in:d=0.6,afade=t=out:st=27.5:d=2.5,volume=0.5[m];[1]aformat=channel_layouts=stereo,volume=1.0[s];[m][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[o]',
 '-map','[o]','-t','30','-b:a','192k',sys.argv[3]],check=True)
