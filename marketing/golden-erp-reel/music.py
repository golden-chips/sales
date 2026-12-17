"""Original background track for the reel, synthesised from scratch (numpy only, no samples).

120 BPM, A minor (Am - F - C - G), warm pad + bass + four-on-the-floor kick,
a riser into the logo reveal and a whoosh on every scene cut (same CUTS as reel.html).
Writes out/music.wav (44.1 kHz, stereo, 16-bit).
"""
import json, re, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
SR = 44100
html = (HERE / "reel.html").read_text(encoding="utf-8")
DUR = float(re.search(r"const DUR = ([\d.]+)", html).group(1))
CUTS = json.loads(re.search(r"const CUTS = (\[[^\]]*\])", html).group(1))
BPM = 120
BEAT = 60 / BPM
N = int(SR * DUR)
t_all = np.arange(N) / SR
rng = np.random.default_rng(7)

def at(t): return int(t * SR)

def add(buf, sig, start):
    s = at(start)
    if s >= len(buf): return
    e = min(len(buf), s + len(sig))
    buf[s:e] += sig[: e - s]

def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if hi: m *= 1 / np.sqrt(1 + (f / hi) ** 4)
    if lo: m *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 4)
    return np.fft.irfft(X * m, len(x))

def note(n):  # MIDI -> Hz
    return 440 * 2 ** ((n - 69) / 12)

def saw(freq, dur, detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for d in (-detune, 0, detune):
        ph = (t * freq * (1 + d)) % 1
        out += 2 * ph - 1
    return out / 3

def env_adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, s, nd)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

# --- arrangement -------------------------------------------------------------
CHORDS = [  # (bass root, chord notes)  Am  F  C  G
    (45, [57, 60, 64, 69]), (41, [53, 57, 60, 65]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 67])]
BAR = 4 * BEAT
drop = CUTS[0]  # beat comes in at the reveal

pad = np.zeros(N); bass = np.zeros(N); drums = np.zeros(N); arp = np.zeros(N); fx = np.zeros(N)

# pad: one chord per bar, whole track
bar = 0; t = 0.0
while t < DUR:
    root, ch = CHORDS[bar % 4]
    seg = sum(saw(note(n), BAR + 0.3, detune=0.004) for n in ch) / len(ch)
    seg *= env_adsr(len(seg), a=0.25, d=0.3, s=0.8, r=0.35)
    add(pad, seg, t)
    if t >= drop - 0.01:  # bass: eighth-note pulses
        for k in range(8):
            b = saw(note(root), BEAT / 2 * 0.9) * env_adsr(int(BEAT / 2 * 0.9 * SR), 0.005, 0.08, 0.5, 0.05)
            add(bass, b, t + k * BEAT / 2)
        for k in range(16):  # soft pluck arpeggio, sixteenth notes
            n = ch[[0, 2, 1, 3, 2, 0, 3, 1][k % 8]] + 12
            tt = np.arange(int(0.18 * SR)) / SR
            p = np.sin(2 * np.pi * note(n) * tt) * np.exp(-tt * 22)
            add(arp, p, t + k * BEAT / 4)
    t += BAR; bar += 1

pad = fft_filter(pad, hi=1800)
bass = fft_filter(bass, hi=420)

def kick():
    tt = np.arange(int(0.4 * SR)) / SR
    f = 45 + 95 * np.exp(-tt * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7.5)

def hat():
    tt = np.arange(int(0.06 * SR)) / SR
    return fft_filter(rng.standard_normal(len(tt)), lo=7000) * np.exp(-tt * 70)

def clap():
    tt = np.arange(int(0.22 * SR)) / SR
    return fft_filter(rng.standard_normal(len(tt)), lo=900, hi=5000) * np.exp(-tt * 18)

end_beat = DUR - 1.2
duck = np.ones(N)
b = 0
while drop + b * BEAT < end_beat:
    tb = drop + b * BEAT
    add(drums, kick() * 0.95, tb)
    add(drums, hat() * 0.22, tb + BEAT / 2)
    if b % 2 == 1: add(drums, clap() * 0.35, tb)
    s = at(tb); e = min(N, s + int(0.25 * SR))  # sidechain ducking
    duck[s:e] = np.minimum(duck[s:e], 0.45 + 0.55 * np.linspace(0, 1, e - s) ** 0.6)
    b += 1

# hook: ticking clock before the drop
for k in range(int(drop / (BEAT / 2))):
    tt = np.arange(int(0.03 * SR)) / SR
    add(drums, np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 160) * 0.18, k * BEAT / 2)

def whoosh(center, length=0.9, up=True, gain=0.35):
    n = int(length * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n); blk = 1024
    for i in range(0, n, blk // 2):
        seg = x[i:i + blk]
        if len(seg) < 32: break
        prog = i / n
        fc = 400 + (6000 if up else 2500) * (prog if up else (1 - prog))
        y = fft_filter(seg * np.hanning(len(seg)), lo=fc * 0.6, hi=fc * 1.5)
        out[i:i + len(y)] += y
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    add(fx, out * e * gain, center - length / 2)

def impact(tc, gain=0.9):
    tt = np.arange(int(1.5 * SR)) / SR
    boom = np.sin(2 * np.pi * (38 + 60 * np.exp(-tt * 12)) * tt) * np.exp(-tt * 2.6)
    add(fx, boom * gain, tc)

# riser into the reveal
rl = drop - 0.2
whoosh(drop - rl / 2 - 0.05, length=rl, up=True, gain=0.5)
impact(drop, 1.0)
for c in CUTS[1:]:
    whoosh(c, 0.8, up=True, gain=0.32)
impact(CUTS[-1], 0.6)
impact(end_beat, 0.8)  # final hit

mix = 0.30 * pad * duck + 0.55 * bass * duck + 0.9 * drums + 0.10 * arp * duck + fx
# fade in/out
fi, fo = int(0.05 * SR), int(1.0 * SR)
mix[:fi] *= np.linspace(0, 1, fi); mix[-fo:] *= np.linspace(1, 0, fo)
mix = np.tanh(mix * 1.4)
mix /= np.max(np.abs(mix)) / 0.89  # about -1 dBFS

# simple stereo: pad/arp slightly wider via a short delay on the right
right = mix.copy(); d = int(0.012 * SR)
right[d:] = 0.85 * mix[d:] + 0.15 * (0.30 * pad + 0.10 * arp)[:-d]
st = np.stack([mix, right], axis=1)
st = np.clip(st, -1, 1)
out = HERE / "out" / "music.wav"; out.parent.mkdir(exist_ok=True)
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
print(f"music -> {out}  ({DUR:.1f}s, cuts {CUTS})")
