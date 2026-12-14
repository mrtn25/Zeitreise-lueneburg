"""Die ganze Fahrt Am Sande als 360°-Video mit Ton: Bilder rendern, Tonspur mischen, MP4 bauen.

Aufruf (im Ordner prototyp/am-sande):
  python3 fahrt_rendern.py                 # Vorschau: 2048 px, 15 Bilder/s, 8 Samples (CPU, viele Stunden)
  python3 fahrt_rendern.py --gut           # Mac mit Apple-Chip: 4096 px, 30 Bilder/s, 32 Samples
  python3 fahrt_rendern.py --nur-video     # nur aus vorhandenen Bildern das MP4 bauen

Bricht das Rendern ab, einfach neu starten: fertige Bilder werden übersprungen.
Braucht Blender (oder das Python-Modul bpy) und ffmpeg.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SECONDS, START = 60, 34          # eine Minute über den Platz, ab 34 m hinter dem Platzanfang
GUT = "--gut" in sys.argv
RES, FPS, SAMPLES = (4096, 30, 32) if GUT else (2048, 15, 8)


def blender_cmd():
    for b in ("/Applications/Blender.app/Contents/MacOS/Blender", shutil.which("blender")):
        if b and os.path.exists(b):
            return [b, "-b", "-P"]
    return [sys.executable]       # bpy als Python-Modul (pip install bpy)


def main():
    frames = os.path.join(HERE, "render", "frames")
    if "--nur-video" not in sys.argv:
        args = ["--video", "--res", str(RES), "--samples", str(SAMPLES), "--fps", str(FPS),
                "--seconds", str(SECONDS), "--start", str(START)]
        if not GUT:
            args.append("--schnell")
        subprocess.run([*blender_cmd(), os.path.join(HERE, "build_scene.py"), "--", *args], check=True, cwd=HERE)
    ton = os.path.join(HERE, "render", "ton.m4a")
    subprocess.run([sys.executable, os.path.join(HERE, "ton_mischen.py"), str(SECONDS), ton], check=True)
    out = os.path.join(HERE, "render", "am_sande_360.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(frames, "f_%04d.jpg"),
                    "-i", ton, "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                    "-r", "30", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("Fertig:", out)
    print("Ansehen: python3 -m http.server 8000, dann http://localhost:8000/player/ im Browser öffnen.")


if __name__ == "__main__":
    main()
