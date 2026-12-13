"""Lädt die freien CC0-Materialien und den Himmel von Poly Haven in assets/polyhaven/.
Aufruf (Mac): python3 assets_laden.py
"""
import json, os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "polyhaven")
os.makedirs(OUT, exist_ok=True)


def files(asset):
    with urllib.request.urlopen("https://api.polyhaven.com/files/" + asset) as r:
        return json.load(r)


def get(url, name):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        print("lade", name)
        urllib.request.urlretrieve(url, path)


get(files("kloofendal_48d_partly_cloudy_puresky")["hdri"]["4k"]["hdr"]["url"], "himmel_4k.hdr")
for a in ("medieval_red_brick", "clay_roof_tiles_02", "cobblestone_floor_08", "plastered_wall_02"):
    f = files(a)
    for m, key in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        get(f[m]["2k"]["jpg"]["url"], f"{a}_{key}_2k.jpg")
print("fertig")
