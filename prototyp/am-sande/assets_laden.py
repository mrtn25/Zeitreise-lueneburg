"""Lädt die freien CC0-Materialien und den Himmel von Poly Haven in assets/polyhaven/.
Aufruf (Mac): python3 assets_laden.py
"""
import json, os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "polyhaven")
os.makedirs(OUT, exist_ok=True)
# Poly Haven lehnt den Standard-Kennzeichner von Python ab
_opener = urllib.request.build_opener()
_opener.addheaders = [("User-Agent", "ZeitreisePrototyp/0.1")]
urllib.request.install_opener(_opener)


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

# Nur was 1890 passt (Ölfässer aus Blech und Plastik und die Tischlampe aussortiert)
MODELLE = ["wine_barrel_01", "wooden_barrels_01",
           "wicker_basket_01", "wicker_basket_02", "Lantern_01", "wooden_lantern_01"]


def modell(asset, res="1k"):
    """glTF eines Poly-Haven-Modells samt Texturen nach assets/polyhaven/modelle/<name>/."""
    g = files(asset)["gltf"][res]["gltf"]
    ziel = os.path.join(OUT, "modelle", asset)
    os.makedirs(os.path.join(ziel, "textures"), exist_ok=True)
    path = os.path.join(ziel, asset + ".gltf")
    if not os.path.exists(path):
        print("lade Modell", asset)
        urllib.request.urlretrieve(g["url"], path)
        for rel, info in g.get("include", {}).items():
            urllib.request.urlretrieve(info["url"], os.path.join(ziel, rel))


for a in MODELLE:
    modell(a)
print("fertig")
