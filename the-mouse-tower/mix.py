"""Place each SFX so its peak lands on its impact frame; write the scene's sound bed."""
import numpy as np, wave, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "sfx", "render_2", "master")
SR, FPS, DUR = 48000, 30, 315 / 30
EVENTS = [("squeak_01", 8), ("whoosh_01", 66), ("whoomp_01", 99), ("laugh_sting_01", 132), ("squeak_02", 165),
          ("whoosh_02", 198), ("whoosh_01", 264), ("splash_01", 270), ("whoosh_02", 290), ("shock_clang_01", 293)]


def read(p):
    w = wave.open(p)
    n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = np.frombuffer(w.readframes(n), np.uint8)
    assert sw == 3 and sr == SR
    b = raw.reshape(-1, 3)
    v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
    v = np.where(v >= 1 << 23, v - (1 << 24), v) / float(1 << 23)
    return v.reshape(-1, ch).mean(1)


out = np.zeros(int(DUR * SR) + SR)
for name, fr in EVENTS:
    x = read(os.path.join(M, name + ".wav"))
    pk = int(np.argmax(np.abs(x)))
    st = int(fr / FPS * SR) - pk
    if st < 0:
        x, st = x[-st:], 0
    out[st:st + len(x)] += x[: len(out) - st] * .8
out = out[: int(DUR * SR)]
out *= min(1, .89 / (np.abs(out).max() + 1e-9))
p = os.path.join(HERE, "out", "sfx_bed.wav")
w = wave.open(p, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
print(p)
