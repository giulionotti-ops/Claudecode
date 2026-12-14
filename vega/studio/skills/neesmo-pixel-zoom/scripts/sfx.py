#!/usr/bin/env python3
"""Chiptune SFX for a Pixel Zoom short, numpy only (no samples, no deps beyond numpy).
usage: python3 sfx.py out.wav [seconds=12.5]
Edit the CUES section: times must match the template's cam/anim/LABELS times.
Building blocks: sq(freq|lambda t:freq, dur, decay) square blip; whoosh(t0,d) iris/zoom swoosh; label ticks (one per typed letter, 28/s).
The example below is the mosquito-itch story (bed drone + arp, buzz, bite pumps, boing, label blips, whooshes, saliva sparkle,
histamine bleeps, nerve zaps, ITCH! thump + scratch noise)."""
import sys, numpy as np, wave
SR = 44100
out = sys.argv[1] if len(sys.argv) > 1 else 'sfx.wav'
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 12.5
N = int(SR * DUR); a = np.zeros(N); rnd = np.random.default_rng(1); t = np.arange(N) / SR

def add(t0, sig, g=1.0):
    i = int(t0 * SR); s = sig[:max(0, N - i)]; a[i:i + len(s)] += s * g
def sq(f, d, dec=30):
    tt = np.arange(int(d * SR)) / SR; ff = np.broadcast_to(f(tt) if callable(f) else f, tt.shape)
    return np.sign(np.sin(2 * np.pi * np.cumsum(ff) / SR)) * np.exp(-tt * dec)
def noise(d, dec, smooth=1):
    n = int(d * SR); x = rnd.standard_normal(n)
    return (np.convolve(x, np.ones(smooth) / smooth, 'same') if smooth > 1 else x) * np.exp(-np.arange(n) / SR * dec)
def whoosh(t0, d):
    n = int(d * SR); x = rnd.standard_normal(n); env = np.sin(np.pi * np.arange(n) / n) ** 2
    add(t0, np.convolve(x, np.ones(8) / 8, 'same') * env, 0.35); add(t0, sq(lambda tt: 200 + 1200 * tt / d, d, 0) * env, 0.06)
def label(t0, s):                                   # blip + typewriter ticks
    add(t0, sq(1046, 0.08, 25), 0.18)
    for i in range(len(s)): add(t0 + i / 28, sq(2093, 0.015, 200), 0.08)

# ---- CUES ----
# bed: sub drone + 4-note square arp (8 notes/s), shifts a tone up every 16 steps
a += 0.05 * np.sin(2 * np.pi * 55 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t)) + 0.03 * np.sin(2 * np.pi * 82.4 * t)
notes = [220, 277, 330, 440]
for k in range(int(DUR * 8)): add(k * 0.125, sq(notes[k % 4] * (1 if (k // 16) % 2 == 0 else 1.122), 0.1, 40), 0.035)
d = 1.3; add(0.2, sq(lambda tt: 560 + 40 * np.sin(2 * np.pi * 13 * tt) + 120 * tt, d, 0) * np.minimum(1, np.arange(int(d * SR)) / SR * 8) * np.linspace(1, .3, int(d * SR)), 0.08)  # buzz
for k in range(2): add(1.5 + k * 0.785, sq(lambda tt: 300 - 200 * tt, 0.08, 30), 0.08)                      # bite pumps
for t0, s in [(1.55, 'BITE'), (4.4, 'SALIVA'), (5.15, 'MAST CELL'), (7.4, 'HISTAMINE'), (8.45, 'NERVE SIGNAL'), (10.45, 'ITCH!')]: label(t0, s)
for t0, d in [(2.65, 0.8), (5.95, 0.9), (9.3, 0.6)]: whoosh(t0, d)                                            # iris / zoom whooshes
add(3.3, sq(lambda tt: 900 - 600 * tt, 0.9, 3), 0.07)                                                         # needle slide
for k in range(12): add(4.0 + k * 0.13, sq(1500 + rnd.integers(0, 800), 0.03, 80), 0.06)                      # saliva sparkle
for k in range(40): add(7.05 + k * 0.03, sq(600 + k * 25, 0.035, 90), 0.06)                                   # histamine bleeps (rising)
n = int(1.4 * SR); add(8.3, np.sign(rnd.standard_normal(n)) * (np.arange(n) % int(SR / 90) < SR / 180) * np.exp(-np.arange(n) / SR * 1.5) * 0.12)   # nerve crackle
add(10.45, np.sin(2 * np.pi * np.cumsum(np.linspace(160, 40, int(.6 * SR))) / SR) * np.exp(-np.arange(int(.6 * SR)) / SR * 5), 0.5)   # payoff thump
add(10.45, noise(.4, 10), 0.25)
a = a / np.max(np.abs(a)) * 0.89; a[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR))   # normalise before the late cues so they stay quiet
add(1.8, sq(lambda tt: 400 + 900 * tt, 0.25, 6), 0.12)                                                        # surprise boing
for k in range(30): add(10.4 + k * 0.0625, noise(.04, 60, 4), 0.18)                                           # scratch
for k in range(8): add(8.1 + k * 0.06, sq(2400 + rnd.integers(0, 1500), 0.03, 60), 0.05)                      # zaps
a = a / np.max(np.abs(a)) * 0.89; a[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR))
w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes()); w.close()
print('wrote', out)
