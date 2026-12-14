"""Greenscreen-Video freistellen: erzeugt eine PNG-Folge mit Alphakanal für die Video-Card in build_scene.py.

Aufruf (braucht ffmpeg, numpy, Pillow):
  python3 video_freistellen.py videos/kutscher_lueneburg.mp4 videos/kutscher_alpha
  python3 video_freistellen.py videos/kutscher_lueneburg.mp4 videos/kutscher_alpha --schleife 8

Mit --schleife N sucht das Skript im Clip ein Stück von N Sekunden, dessen Ende dem Anfang
am ähnlichsten ist (Gangrhythmus der Pferde), und blendet die Naht über 12 Bilder weich über.
Dann läuft die Card in Blender ohne Sprung im Kreis.

Verfahren: Grün-Differenz-Key (G minus max(R, B)), weicher Übergang, Kante 1 px eingezogen,
Grünstich an den Kanten entfernt (Despill). Die Bilder liegen danach als 0001.png, 0002.png, ...
im Zielordner (nicht im Git, zu groß).
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

T0, T1 = 18.0, 50.0   # Grün-Differenz: darunter voll sichtbar, darüber ganz durchsichtig


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(out[0]), int(out[1])
    num, den = out[2].split("/")
    return w, h, float(num) / float(den)


def key_frame(rgb):
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    gd = g - np.maximum(r, b)
    a = np.clip(1.0 - (gd - T0) / (T1 - T0), 0.0, 1.0)
    # Despill: Grün nie heller als der hellere der beiden anderen Kanäle
    g2 = np.minimum(g, np.maximum(r, b) + 4.0)
    out = np.stack([r, g2, b], -1).clip(0, 255).astype(np.uint8)
    am = Image.fromarray((a * 255).astype(np.uint8))
    am = am.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    return Image.merge("RGBA", (*Image.fromarray(out).split(), am))


def frames_of(src, w, h, scale=None):
    vf = ["-vf", "scale=%d:%d" % scale] if scale else []
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, *vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    fw, fh = scale or (w, h)
    size = fw * fh * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
    p.wait()


def find_loop(src, w, h, length, fade):
    """Start i, so dass Bild i+length dem Bild i am ähnlichsten ist (kleine Vorschau, mittlere Abweichung)."""
    small = np.stack([f.astype(np.float32) for f in frames_of(src, w, h, (192, 108))])
    n = len(small)
    length = min(length, n - fade - 1)
    best = min((float(np.mean(np.abs(small[i] - small[i + length]))), i) for i in range(fade, n - length))
    return best[1], length, best[0]


def main(src, dst, loop_s=0.0, fade=12):
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(dst):
        if f.endswith(".png"):
            os.remove(os.path.join(dst, f))
    w, h, fps = probe(src)
    if loop_s <= 0:
        n = 0
        for rgb in frames_of(src, w, h):
            n += 1
            key_frame(rgb).save(os.path.join(dst, "%04d.png" % n), compress_level=3)
        print(f"{n} Bilder freigestellt ({w}x{h}, {fps:g} fps) -> {dst}")
        return
    i0, L, diff = find_loop(src, w, h, int(round(loop_s * fps)), fade)
    print(f"Schleife: Bild {i0 + 1} bis {i0 + L} ({L / fps:.1f} s), Abweichung an der Naht {diff:.1f}")
    keep = {}
    for k, rgb in enumerate(frames_of(src, w, h)):
        if i0 - fade <= k < i0 + L:
            keep[k] = np.asarray(key_frame(rgb), np.float32) / 255.0
    for k in range(L):
        a = keep[i0 + k]
        if k >= L - fade:
            t = (k - (L - fade) + 1) / (fade + 1)      # 0 -> 1 zum Ende hin
            b = keep[i0 + k - L]                       # die Bilder kurz vor dem Schleifenstart
            pa, pb = a[..., :3] * a[..., 3:], b[..., :3] * b[..., 3:]   # vormultipliziert mischen
            al = a[..., 3:] * (1 - t) + b[..., 3:] * t
            col = (pa * (1 - t) + pb * t) / np.maximum(al, 1e-4)
            a = np.concatenate([col, al], -1)
        Image.fromarray((a.clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(
            os.path.join(dst, "%04d.png" % (k + 1)), compress_level=3)
    print(f"{L} Bilder freigestellt ({w}x{h}, {fps:g} fps), Naht über {fade} Bilder überblendet -> {dst}")


if __name__ == "__main__":
    loop = float(sys.argv[sys.argv.index("--schleife") + 1]) if "--schleife" in sys.argv else 0.0
    main(sys.argv[1], sys.argv[2], loop)
