"""Greenscreen-Video freistellen: erzeugt eine PNG-Folge mit Alphakanal für die Video-Card in build_scene.py.

Aufruf (braucht ffmpeg, numpy, Pillow):
  python3 video_freistellen.py "videos/Kutscher Lüneburg.mp4" videos/kutscher_alpha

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


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    w, h, fps = probe(src)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    n = 0
    size = w * h * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        n += 1
        key_frame(np.frombuffer(buf, np.uint8).reshape(h, w, 3)).save(os.path.join(dst, "%04d.png" % n),
                                                                      compress_level=3)
    p.wait()
    print(f"{n} Bilder freigestellt ({w}x{h}, {fps:g} fps) -> {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
