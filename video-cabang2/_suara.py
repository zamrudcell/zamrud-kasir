"""Sintesis efek suara + campur dengan musik → suara.wav (dipakai video & web)."""
import json, sys, subprocess, numpy as np
from scipy.signal import butter, sosfilt
SR = 44100; DUR = 30
rng = np.random.default_rng(7)
def t_(d): return np.arange(int(SR * d)) / SR
def env(n, a=0.003, r=None, d=None):
    x = np.ones(n); na = max(1, int(a * SR)); x[:na] = np.linspace(0, 1, na)
    if d: x *= np.exp(-np.arange(n) / (d * SR))
    return x
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def sweep(f0, f1, d):
    t = t_(d); f = np.geomspace(f0, f1, len(t)); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def noise(d): return rng.standard_normal(int(SR * d))

def whoosh():
    d = .45; n = noise(d); t = t_(d)
    out = np.zeros_like(n)
    for i, c in enumerate(np.linspace(400, 3000, 12)):  # sapuan filter
        seg = slice(int(i / 12 * len(n)), int((i + 1) / 12 * len(n)))
        out[seg] = bp(n, c * .6, c * 1.4)[seg]
    e = np.sin(np.pi * t / d) ** 2
    return out * e * .9
def step(): return lp(noise(.05), 900) * env(int(.05 * SR), d=.012) * .6
def jump(): return sweep(260, 820, .18) * env(int(.18 * SR), d=.08) * .35 + whoosh()[:int(.18 * SR)] * .4
def jump2(): return sweep(400, 1300, .16) * env(int(.16 * SR), d=.07) * .35
def thump(f=55, d=.35, k=1.0):
    t = t_(d); body = np.sin(2 * np.pi * (f + 80 * np.exp(-t * 30)) * t) * np.exp(-t * 9)
    return body * k
def land(): return thump(60, .3, .9) + lp(noise(.3), 600) * env(int(.3 * SR), d=.05) * .5
def punch():
    hit = thump(70, .35, 1.1) + bp(noise(.35), 800, 5000) * env(int(.35 * SR), d=.03) * .9
    return hit + whoosh()[-int(.35 * SR):] * .3
def stomp(): return thump(45, .5, 1.3) + lp(noise(.5), 1200) * env(int(.5 * SR), d=.08) * .8
def shot():
    d = .5; n = noise(d); t = t_(d)
    crack = hp(n, 1500) * np.exp(-t * 60) * 1.1
    boom = lp(n, 400) * np.exp(-t * 12) * 1.2 + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 18) * .8
    tail = bp(n, 300, 2500) * np.exp(-t * 6) * .15
    return crack + boom + tail
def shing():
    d = .7; t = t_(d)
    ring = sum(np.sin(2 * np.pi * f * t) * a for f, a in [(2400, .5), (3650, .35), (5100, .2)]) * np.exp(-t * 5)
    return ring * env(len(t), a=.03) * .35 + hp(noise(d), 4000) * np.exp(-t * 10) * .2
def slash():
    d = .35; t = t_(d); sw = hp(noise(d), 2500) * np.sin(np.pi * t / d) ** 3 * .9
    return sw + thump(80, d, .6) + shing()[:len(t)] * .6
def pop(): return sweep(700, 1600, .09) * env(int(.09 * SR), d=.03) * .45
def tick(): return sweep(1800, 2400, .04) * env(int(.04 * SR), d=.012) * .35
def ding():
    d = .9; t = t_(d); return (np.sin(2 * np.pi * 1318 * t) + .6 * np.sin(2 * np.pi * 1976 * t)) * np.exp(-t * 4.5) * .22
def thud(): return thump(90, .3, .7) + lp(noise(.3), 900) * env(int(.3 * SR), d=.04) * .5
def win():
    out = np.zeros(int(1.6 * SR))
    for i, f in enumerate([523, 659, 784, 1046]):
        d = 1.6 - i * .12; t = t_(d); s = (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 2.5) * .25
        o = int(i * .12 * SR); out[o:o + len(s)] += s
    return out
LIB = {k: v() for k, v in dict(whoosh=whoosh, step=step, jump=jump, jump2=jump2, land=land, punch=punch, stomp=stomp,
       shot=shot, shing=shing, slash=slash, pop=pop, tick=tick, ding=ding, thud=thud, win=win).items()}

ev = json.load(open(sys.argv[1]))
fx = np.zeros(SR * DUR + SR * 2)
for e in ev:
    s = LIB[e['n']] * e['v']; o = int(e['t'] * SR); fx[o:o + len(s)] += s[:len(fx) - o]
fx = fx[:SR * DUR]
# gema pendek (ruang)
dl = int(.09 * SR); rev = np.zeros_like(fx); rev[dl:] = fx[:-dl] * .22; rev[2 * dl:] += fx[:-2 * dl] * .1
fx = fx + lp(rev, 3000)
# musik
mus = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[2], '-t', str(DUR), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                     capture_output=True).stdout
m = np.frombuffer(mus, np.int16).astype(np.float32) / 32768
m = np.pad(m, (0, max(0, SR * DUR - len(m))))[:SR * DUR]
t = np.arange(SR * DUR) / SR
m *= np.clip(t / .6, 0, 1) * np.clip((DUR - t) / 2.0, 0, 1) * .42
# ducking musik saat benturan
duck = np.ones_like(m)
for e in ev:
    if e['n'] in ('punch', 'stomp', 'shot', 'slash', 'land'):
        o = int(e['t'] * SR); n = int(.35 * SR); duck[o:o + n] = np.minimum(duck[o:o + n], np.linspace(.45, 1, len(duck[o:o + n])))
mix = m * duck + fx * .8
mix = np.tanh(mix * 1.1) * .92
st = np.stack([mix, mix], 1)
st[:, 0] += np.roll(fx, 220) * .04  # sedikit lebar stereo
out = (np.clip(st, -1, 1) * 32767).astype(np.int16)
import wave
with wave.open(sys.argv[3], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print('ok', np.abs(mix).max())
