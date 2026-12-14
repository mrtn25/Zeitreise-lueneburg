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
MATERIALIEN = ["medieval_red_brick", "clay_roof_tiles_02", "cobblestone_floor_08", "plastered_wall_02",
               # Fotorealistische Fassung: alter Backstein, Kopfsteinpflaster, Granitplatten, Putze, Hohlpfannen
               "castle_brick_02_red", "red_bricks_04", "cobblestone_05", "granite_tile", "white_plaster_02",
               "painted_plaster_wall", "yellow_plaster", "clay_roof_tiles", "roof_tiles_14", "old_sandstone_02",
               "distressed_painted_planks", "stony_dirt_path"]
MIT_HOEHE = {"cobblestone_05", "castle_brick_02_red", "clay_roof_tiles", "granite_tile"}
for a in MATERIALIEN:
    f = files(a)
    for m, key in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        get(f[m]["2k"]["jpg"]["url"], f"{a}_{key}_2k.jpg")
    if a in MIT_HOEHE and "Displacement" in f:
        get(f["Displacement"]["2k"]["png"]["url"], f"{a}_disp_2k.png")

# Nur was 1890 passt (Ölfässer aus Blech und Plastik und die Tischlampe aussortiert)
MODELLE = ["wine_barrel_01", "wooden_barrels_01",
           "wicker_basket_01", "wicker_basket_02", "Lantern_01", "wooden_lantern_01",
           "wooden_crate_01", "wooden_crate_02", "wooden_bucket_01", "wooden_bucket_02", "CheeseBox_01",
           "painted_wooden_bench", "wooden_stool_02", "wooden_ladder"]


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

# Schriften für die Ladenschilder (SIL Open Font License), aus dem Google-Fonts-Archiv auf GitHub
FONTS = os.path.join(HERE, "assets", "fonts")
os.makedirs(FONTS, exist_ok=True)
for rel in ("ofl/oldstandardtt/OldStandard-Bold.ttf", "ofl/oldstandardtt/OldStandard-Regular.ttf",
            "ofl/oldstandardtt/OFL.txt", "ofl/unifrakturmaguntia/UnifrakturMaguntia-Book.ttf"):
    p = os.path.join(FONTS, os.path.basename(rel))
    if not os.path.exists(p):
        print("lade", os.path.basename(rel))
        urllib.request.urlretrieve("https://raw.githubusercontent.com/google/fonts/main/" + rel, p)

# Geräusche für die Tonspur (Freesound, CC0), Vorschau-MP3 in hoher Qualität
TON = os.path.join(HERE, "assets", "ton")
os.makedirs(TON, exist_ok=True)
for name, url in (("altstadt_725605.mp3", "https://cdn.freesound.org/previews/725/725605_15753134-hq.mp3"),
                  ("moewen_450529.mp3", "https://cdn.freesound.org/previews/450/450529_997174-hq.mp3")):
    p = os.path.join(TON, name)
    if not os.path.exists(p):
        print("lade", name)
        urllib.request.urlretrieve(url, p)
print("fertig")
