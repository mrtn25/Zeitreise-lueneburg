"""Tonspur für die 360°-Fahrt Am Sande 1890 mischen (braucht ffmpeg).

Aufruf:
  python3 ton_mischen.py 60 render/ton.m4a

Schichten:
  1. Hufschlag und Geschirr aus dem Kutscher-Clip (videos/kutscher_lueneburg.mp4), derselbe
     8-Sekunden-Ausschnitt wie die Video-Schleife (Bild 62 bis 301), mit Überblendung im Kreis.
  2. Stimmen und Schritte in der Altstadt, leise (Freesound 725605, WhiteNoiseSleeper, CC0).
  3. Möwen in der Ferne, sehr leise (Freesound 450529, etienne.leplumey, CC0).
Die beiden Freesound-Dateien lädt assets_laden.py nach assets/ton/.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIP = os.path.join(HERE, "videos", "kutscher_lueneburg.mp4")
TON = os.path.join(HERE, "assets", "ton")
LOOP_START, LOOP_LEN, XF = 61 / 30, 240 / 30, 0.4


def run(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def main(dauer, out):
    tmp = os.path.join(HERE, "render", "_ton")
    os.makedirs(tmp, exist_ok=True)
    seg = os.path.join(tmp, "huf.wav")
    # Ausschnitt etwas länger als die Schleife, damit die Überblendung Material hat
    run(["-ss", str(LOOP_START), "-t", str(LOOP_LEN + XF), "-i", CLIP, "-vn", "-ac", "2", "-ar", "48000", seg])
    n = int(dauer / LOOP_LEN) + 2
    inputs, chain = [], ""
    for i in range(n):
        inputs += ["-i", seg]
    prev = "[0:a]"
    for i in range(1, n):
        chain += f"{prev}[{i}:a]acrossfade=d={XF}:c1=tri:c2=tri[h{i}];"
        prev = f"[h{i}]"
    huf = os.path.join(tmp, "huf_lang.wav")
    run([*inputs, "-filter_complex", chain.rstrip(";"), "-map", prev, "-t", str(dauer), huf])

    layers = [(huf, 0, 1.0)]
    alt = os.path.join(TON, "altstadt_725605.mp3")
    moe = os.path.join(TON, "moewen_450529.mp3")
    if os.path.exists(alt):
        layers.append((alt, 95, 0.32))
    if os.path.exists(moe):
        layers.append((moe, 30, 0.18))
    args, fl = [], []
    for k, (f, ss, vol) in enumerate(layers):
        args += ["-ss", str(ss), "-t", str(dauer), "-i", f]
        fl.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol}[l{k}]")
    mix = "".join(f"[l{k}]" for k in range(len(layers)))
    fl.append(f"{mix}amix=inputs={len(layers)}:normalize=0,"
              f"afade=t=in:d=2,loudnorm=I=-18:TP=-2:LRA=11,afade=t=out:st={dauer - 2.5}:d=2.5,alimiter=limit=0.9[m]")
    run([*args, "-filter_complex", ";".join(fl), "-map", "[m]", "-c:a", "aac", "-b:a", "192k", out])
    print("Tonspur:", out, f"({dauer:g} s, {len(layers)} Schichten)")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 60.0,
         sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "render", "ton.m4a"))
