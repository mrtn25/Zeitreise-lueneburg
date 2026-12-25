"""Prototyp: Am Sande 1890 als 360°-Fahrt, gebaut aus freien LoD2-Gebäuden (LGLN).

Auf dem Mac:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --save
  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --still
  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --video
Optionen:
  --save        speichert am_sande.blend (zum Öffnen und Anschauen in Blender)
  --still       rendert ein 360°-Standbild (render/still.png)
  --video       rendert die Fahrt als Bildfolge (render/frames/), danach mit ffmpeg zu MP4
  --res 4096    Breite des Panoramas (Höhe = Breite/2), Standard 4096
  --samples 64  Cycles-Samples, Standard 64
  --seconds 40  Länge der Fahrt, Standard 40
  --fps 30      Bilder pro Sekunde, Standard 30
  --frame N     Bild N für --still (Standard: Mitte der Fahrt)
  --saettigung 1.4   Farbsättigung in der Nachbearbeitung (1 = unverändert)
  --belichtung 0.15  Belichtung in Blendenstufen
  --jahr 2035   Zukunftsbild über denselben Gebäuden (zukunft_2035.py), Standard 1890
  --clip        mit --flat: Bildfolge --von bis --bis (jedes --schritt-te Bild) nach render/clip/
  --mitfahrt    nur 2035: Die Kamera sitzt als Fahrgast im autonomen Bus, --tempo in m/s, --start in m
  --platzblick  mit --flat: fester Blick vom Westende über den Platz auf St. Johannis
"""
import json, math, os, random, sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default):
    if name in argv:
        return type(default)(argv[argv.index(name) + 1])
    return default


RES = opt("--res", 4096)
SAMPLES = opt("--samples", 64)
SECONDS = opt("--seconds", 40)
FPS = opt("--fps", 30)
JAHR = opt("--jahr", 1890)
MITFAHRT = JAHR == 2035 and "--mitfahrt" in argv      # Kamera als Fahrgast im autonomen Bus
SPEED = opt("--tempo", 2.2)      # m/s, Kutsche im Schritt
EYE = 1.9             # Augenhöhe auf der Kutschbank über dem Pflaster
KEEP_RADIUS = 170.0   # Gebäude in diesem Abstand zur Fahrlinie werden gebaut

# Achse von Am Sande, lokale Meter (Ursprung 594000 / 5900780, EPSG:25832), West -> Ost.
# Die Kutsche fährt auf der Achse, weicht aber auf dem Platz nach rechts aus: In der Mitte liegt die
# lange Anbinde-Insel (Postkarte um 1905: Fahrbahn Sand, Insel in der Platzmitte).
AXIS = [(5.0, -66.0), (60.0, -53.0), (120.0, -31.0), (165.0, -18.0), (215.0, -14.0)]
PATH = list(AXIS)
BAUKASTEN = "--ohne-baukasten" not in argv   # Fassaden als echte Geometrie (fassaden.py)
PLATZHALTER = "--platzhalter" in argv        # Pferde und Kutscher als Klötzchen (sonst kommen sie als KI-Video)

random.seed(1890)

# ---------------------------------------------------------------- Szene leeren
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
if "--schnell" in argv:
    # für die Fahrt als Video auf der CPU: weniger Lichtwege, kaum sichtbarer Unterschied draußen bei Tag
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.blur_glossy = 1.0
if "--video" in argv:
    scene.render.use_persistent_data = True   # Szene nur einmal aufbereiten, nicht für jedes Bild
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = int(SECONDS * FPS)
scene.render.resolution_x = RES
scene.render.resolution_y = RES // 2
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = opt("--belichtung", 0.15)  # AgX dämpft die Farben, etwas heller
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass


def gpu_if_possible():
    """Metal auf dem Mac, sonst CUDA/OptiX, sonst CPU."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == backend]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == backend
                    scene.cycles.device = "GPU"
                    print("Render-Gerät:", backend)
                    return
            except TypeError:
                continue
    except Exception as e:  # noqa: BLE001
        print("GPU-Suche fehlgeschlagen:", e)
    print("Render-Gerät: CPU")


gpu_if_possible()

# ---------------------------------------------------------------- Daten
data = json.load(open(os.path.join(HERE, "korridor.json")))


def dist_to_path(x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(PATH, PATH[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def path_sl(x, y):
    """Lauflänge s entlang der Fahrlinie und seitlicher Abstand (links positiv)."""
    best, s0 = (1e9, 0.0, 0.0), 0.0
    for (ax, ay), (bx, by) in zip(AXIS, AXIS[1:]):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (L * L)))
        px, py = ax + t * dx, ay + t * dy
        d = math.hypot(x - px, y - py)
        if d < abs(best[0]):
            side = 1.0 if (dx * (y - ay) - dy * (x - ax)) >= 0 else -1.0
            best = (d * side, s0 + t * L, 0.0)
        s0 += L
    return best[1], best[0]


def path_pt(s, lat=0.0):
    """Punkt bei Lauflänge s und seitlichem Abstand lat, dazu die Fahrtrichtung als Winkel."""
    for (ax, ay), (bx, by) in zip(AXIS, AXIS[1:]):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if s <= L or (bx, by) == AXIS[-1]:
            tx, ty = dx / L, dy / L
            return ax + tx * s - ty * lat, ay + ty * s + tx * lat, math.atan2(ty, tx)
        s -= L


# Platz: Fahrbahn aus festgefahrenem Sand, in der Mitte die lange gepflasterte Anbinde-Insel mit Bordstein,
# Anbindebalken und Tränken (nach der Postkarte „Lüneburg. Am Sande“ um 1905)
SQUARE_S = (24.0, 172.0)    # Sandfläche entlang der Achse (Lauflänge)
ISLAND_S = (64.0, 136.0)    # Insel entlang der Achse
ISLAND_W = 4.0              # halbe Breite der Insel
LANE = -9.0                 # Fahrspur der Kutsche: rechts an der Insel vorbei


def _smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lane_offset(s):
    return LANE * _smooth(ISLAND_S[0] - 26, ISLAND_S[0] - 4, s) * (1 - _smooth(ISLAND_S[1] + 4, ISLAND_S[1] + 26, s))


_L_AXIS = sum(math.dist(a_, b_) for a_, b_ in zip(AXIS, AXIS[1:]))
PATH = [path_pt(min(i * 3.0, _L_AXIS), lane_offset(i * 3.0))[:2] for i in range(int(_L_AXIS / 3.0) + 2)]


def sand_mask(x, y):
    if JAHR != 1890:
        return 0.0   # 2035: Pflaster über die ganze Breite
    s_, lat = path_sl(x, y)
    return _smooth(SQUARE_S[0] - 6, SQUARE_S[0], s_) * (1 - _smooth(SQUARE_S[1], SQUARE_S[1] + 6, s_))


# Gelände: Höhe aus den Bodenflächen der Gebäude (inverse Distanzgewichtung)
ground_pts = []
for b in data["buildings"]:
    for kind, poly in b["s"]:
        if kind == "ground":
            for q in poly:
                ground_pts.append(q)


BUCKET = 20.0
buckets = {}
for q in ground_pts:
    buckets.setdefault((int(q[0] // BUCKET), int(q[1] // BUCKET)), []).append(q)


def terrain_z(x, y, k=12):
    bx, by = int(x // BUCKET), int(y // BUCKET)
    cand = []
    r = 1
    while len(cand) < k and r < 8:
        cand = [q for i in range(bx - r, bx + r + 1) for j in range(by - r, by + r + 1) for q in buckets.get((i, j), ())]
        r += 1
    near = sorted(cand or ground_pts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)[:k]
    w = [1.0 / max(0.5, (q[0] - x) ** 2 + (q[1] - y) ** 2) for q in near]
    return sum(q[2] * wi for q, wi in zip(near, w)) / sum(w)


# ---------------------------------------------------------------- Materialien
def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bsdf


ASSETS = os.path.join(HERE, "assets", "polyhaven")


def img_node(nt, fname, noncolor=False):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.join(ASSETS, fname), check_existing=True)
    if noncolor:
        n.image.colorspace_settings.name = "Non-Color"
    return n


def pbr_set(nt, prefix, vec):
    """Diffuse, Normal, Roughness eines Poly-Haven-Materials an einen Vektor hängen."""
    N, L = nt.nodes, nt.links
    d = img_node(nt, prefix + "_diff_2k.jpg")
    r = img_node(nt, prefix + "_rough_2k.jpg", True)
    n = img_node(nt, prefix + "_nor_2k.jpg", True)
    for t in (d, r, n):
        L.new(vec, t.inputs["Vector"])
    nm = N.new("ShaderNodeNormalMap")
    L.new(n.outputs["Color"], nm.inputs["Color"])
    return d.outputs["Color"], r.outputs["Color"], nm.outputs["Normal"]


def scaled(nt, vec, size_m):
    m = nt.nodes.new("ShaderNodeVectorMath"); m.operation = "SCALE"
    m.inputs["Scale"].default_value = 1.0 / size_m
    nt.links.new(vec, m.inputs[0])
    return m.outputs["Vector"]


def mth(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def mix_rgb(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
    for key, v in (("Factor", fac), ("A", a), ("B", b)):
        if isinstance(v, (tuple, list)):
            n.inputs[key].default_value = v
        elif isinstance(v, (int, float)):
            n.inputs[key].default_value = v
        else:
            nt.links.new(v, n.inputs[key])
    return n.outputs["Result"]


def mix_f(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "FLOAT"
    for key, v in (("Factor", fac), ("A", a), ("B", b)):
        if isinstance(v, (int, float)):
            n.inputs[key].default_value = v
        else:
            nt.links.new(v, n.inputs[key])
    return n.outputs["Result"]


def band(nt, src, period, width, offset):
    a = mth(nt, "SUBTRACT", src, offset)
    b = mth(nt, "FLOORED_MODULO", a, period)
    return mth(nt, "LESS_THAN", b, width)


def facade_material():
    """Backstein oder Putz (Fotomaterial, CC0) je Gebäude, Fenster mit Rahmen und Sprossen."""
    m, nt, bsdf = node_mat("Fassade")
    N, L = nt.nodes, nt.links
    uv = N.new("ShaderNodeUVMap").outputs["UV"]
    rnd = N.new("ShaderNodeObjectInfo").outputs["Random"]

    b_col, b_rgh, b_nor = pbr_set(nt, "castle_brick_02_red", scaled(nt, uv, 1.5))
    p_col, p_rgh, p_nor = pbr_set(nt, "plastered_wall_02", scaled(nt, uv, 2.23))
    tint = N.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].color = (0.92, 0.7, 0.42, 1)
    tint.color_ramp.elements[1].color = (0.9, 0.82, 0.68, 1)
    L.new(rnd, tint.inputs["Fac"])
    p_tinted = N.new("ShaderNodeMix"); p_tinted.data_type = "RGBA"; p_tinted.blend_type = "MULTIPLY"
    p_tinted.inputs["Factor"].default_value = 1.0
    L.new(p_col, p_tinted.inputs["A"]); L.new(tint.outputs["Color"], p_tinted.inputs["B"])

    is_plaster = mth(nt, "GREATER_THAN", rnd, 0.78)
    wall_col = mix_rgb(nt, is_plaster, b_col, p_tinted.outputs["Result"])
    hsv = N.new("ShaderNodeHueSaturation")
    vr = N.new("ShaderNodeMapRange"); vr.inputs["To Min"].default_value = 0.72; vr.inputs["To Max"].default_value = 0.98
    L.new(rnd, vr.inputs["Value"]); L.new(vr.outputs["Result"], hsv.inputs["Value"])
    L.new(wall_col, hsv.inputs["Color"])
    wall_rgh = mix_rgb(nt, is_plaster, b_rgh, p_rgh)
    nmix = N.new("ShaderNodeMix"); nmix.data_type = "VECTOR"
    L.new(is_plaster, nmix.inputs["Factor"]); L.new(b_nor, nmix.inputs[4]); L.new(p_nor, nmix.inputs[5])

    # Fensterraster (Meter): Achsen alle 1.7 m, Fenster 1.0 x 1.8 m, Geschosse 3.2 m ab 1.0 m
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv, sep.inputs["Vector"])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    eave = N.new("ShaderNodeAttribute"); eave.attribute_name = "eave"
    below_eave = mth(nt, "LESS_THAN", v, eave.outputs["Fac"])
    above_base = mth(nt, "GREATER_THAN", v, 0.9)
    valid = mth(nt, "MULTIPLY", below_eave, above_base)
    outer = mth(nt, "MULTIPLY", band(nt, u, 1.7, 1.0, 0.35), band(nt, v, 3.2, 1.8, 1.0))
    inner = mth(nt, "MULTIPLY", band(nt, u, 1.7, 0.86, 0.42), band(nt, v, 3.2, 1.66, 1.07))
    # Sprossen: senkrecht in der Mitte, waagerecht bei 60 %
    mull_v = band(nt, u, 1.7, 0.05, 0.825)
    mull_h = band(nt, v, 3.2, 0.05, 1.07 + 1.66 * 0.62)
    mull = mth(nt, "MAXIMUM", mull_v, mull_h)
    glass = mth(nt, "MULTIPLY", inner, mth(nt, "SUBTRACT", 1.0, mull))
    win = mth(nt, "MULTIPLY", outer, valid)
    glass = mth(nt, "MULTIPLY", glass, valid)
    frame = mth(nt, "SUBTRACT", win, glass)

    col = mix_rgb(nt, frame, hsv.outputs["Color"], (0.55, 0.53, 0.47, 1))
    # Glas: dunkel mit leichter Variation, spiegelt den Himmel
    gn = N.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.6
    L.new(uv, gn.inputs["Vector"])
    gcol = mix_rgb(nt, gn.outputs["Fac"], (0.015, 0.018, 0.022, 1), (0.05, 0.05, 0.05, 1))
    col = mix_rgb(nt, glass, col, gcol)
    L.new(col, bsdf.inputs["Base Color"])
    rgh = mix_f(nt, glass, mth(nt, "ADD", wall_rgh, 0.0), 0.05)
    L.new(rgh, bsdf.inputs["Roughness"])
    # Fenster liegen 12 cm in der Wand
    bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.12
    bump.inputs["Strength"].default_value = 1.0
    L.new(mth(nt, "SUBTRACT", 1.0, win), bump.inputs["Height"])
    L.new(nmix.outputs[1], bump.inputs["Normal"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def roof_material():
    """Alte Hohlpfannen, je Dach anders verwittert, Moos und Ruß in den Fugen."""
    m, nt, bsdf = node_mat("Dach")
    N, L = nt.nodes, nt.links
    uv = N.new("ShaderNodeUVMap").outputs["UV"]
    c, r, n = pbr_set(nt, "clay_roof_tiles", scaled(nt, uv, 4.0))
    rnd = N.new("ShaderNodeObjectInfo").outputs["Random"]
    hsv = N.new("ShaderNodeHueSaturation")
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", rnd, 0.05), 0.475), hsv.inputs["Hue"])
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", rnd, 0.35), 0.6), hsv.inputs["Saturation"])
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", rnd, 0.45), 0.55), hsv.inputs["Value"])
    L.new(c, hsv.inputs["Color"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 6
    L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], nz.inputs["Vector"])
    moss = mth(nt, "MULTIPLY", mth(nt, "GREATER_THAN", nz.outputs["Fac"], 0.58), 0.35)
    col = mix_rgb(nt, moss, hsv.outputs["Color"], (0.05, 0.055, 0.03, 1))
    L.new(col, bsdf.inputs["Base Color"])
    L.new(r, bsdf.inputs["Roughness"])
    L.new(n, bsdf.inputs["Normal"])
    return m


def pavement_material():
    """Kopfsteinpflaster (Feldsteine) mit echter Höhe, Sand und Staub in den Fugen."""
    m, nt, bsdf = node_mat("Pflaster")
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord").outputs["Object"]
    vec = scaled(nt, tc, 1.7)
    c, r, n = pbr_set(nt, "cobblestone_05", vec)
    disp = img_node(nt, "cobblestone_05_disp_2k.png", True)
    L.new(vec, disp.inputs["Vector"])
    h = disp.outputs["Color"]
    joint = N.new("ShaderNodeMapRange"); joint.inputs["From Min"].default_value = 0.42
    joint.inputs["From Max"].default_value = 0.22
    L.new(h, joint.inputs["Value"])
    col = mix_rgb(nt, mth(nt, "MULTIPLY", joint.outputs["Result"], 0.85), c, (0.16, 0.13, 0.095, 1))
    # großflächig Staub und Pferdemist-Spuren gegen Kachelmuster
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 5
    L.new(tc, nz.inputs["Vector"])
    dust = N.new("ShaderNodeMapRange"); dust.inputs["From Min"].default_value = 0.4
    dust.inputs["From Max"].default_value = 0.7; dust.inputs["To Max"].default_value = 0.45
    L.new(nz.outputs["Fac"], dust.inputs["Value"])
    col = mix_rgb(nt, dust.outputs["Result"], col, (0.2, 0.17, 0.13, 1))
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.6
    L.new(tc, nz2.inputs["Vector"])
    col = mul_rgb(nt, col, mix_rgb(nt, nz2.outputs["Fac"], (0.75, 0.75, 0.75, 1), (1.1, 1.1, 1.1, 1)))
    # Pferdeäpfel und Strohreste, dunkle Fahrspur in Platzmitte (Abstand zur Fahrlinie als Attribut "spur")
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.9
    L.new(tc, vo.inputs["Vector"])
    dung = mth(nt, "LESS_THAN", vo.outputs["Distance"], 0.035)
    col = mix_rgb(nt, mth(nt, "MULTIPLY", dung, 0.9), col, (0.06, 0.045, 0.02, 1))
    vo2 = N.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 3.0
    L.new(tc, vo2.inputs["Vector"])
    straw = mth(nt, "LESS_THAN", vo2.outputs["Distance"], 0.03)
    col = mix_rgb(nt, mth(nt, "MULTIPLY", straw, 0.7), col, (0.55, 0.45, 0.2, 1))
    # Sandfelder in der Platzmitte: festgetretener Sand mit Hufspuren, Mist und Stroh, ausgefranster Rand
    sand = attr(nt, "sand").outputs["Fac"]
    nzs = N.new("ShaderNodeTexNoise"); nzs.inputs["Scale"].default_value = 0.7; nzs.inputs["Detail"].default_value = 6
    L.new(tc, nzs.inputs["Vector"])
    sv = mth(nt, "ADD", sand, mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", nzs.outputs["Fac"], 0.5), 0.8))
    sm = N.new("ShaderNodeMapRange"); sm.inputs["From Min"].default_value = 0.35; sm.inputs["From Max"].default_value = 0.7
    L.new(sv, sm.inputs["Value"])
    sm = sm.outputs["Result"]
    vs = scaled(nt, tc, 1.5)
    c2, r2, n2 = pbr_set(nt, "stony_dirt_path", vs)
    # Kiesstruktur nur als Helligkeit nehmen, Farbe warmer, heller Sand wie auf der Postkarte
    bw = N.new("ShaderNodeRGBToBW"); L.new(c2, bw.inputs["Color"])
    lv = N.new("ShaderNodeMapRange"); lv.inputs["From Min"].default_value = 0.08
    lv.inputs["From Max"].default_value = 0.45; lv.inputs["To Min"].default_value = 0.55; lv.inputs["To Max"].default_value = 1.3
    L.new(bw.outputs["Val"], lv.inputs["Value"])
    scol = _scale_rgb(nt, mix_rgb(nt, 0.12, (0.5, 0.37, 0.21, 1), c2), lv.outputs["Result"])
    # große Flecken: feuchter/dunkler und trocken/heller Sand
    nb = N.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 0.12; nb.inputs["Detail"].default_value = 4
    L.new(tc, nb.inputs["Vector"])
    blot = N.new("ShaderNodeMapRange"); blot.inputs["From Min"].default_value = 0.35
    blot.inputs["From Max"].default_value = 0.65; blot.inputs["To Min"].default_value = 0.62
    blot.inputs["To Max"].default_value = 1.18
    L.new(nb.outputs["Fac"], blot.inputs["Value"])
    scol = _scale_rgb(nt, scol, blot.outputs["Result"])
    # Radspuren: zwei dunkle, festgefahrene Bahnen im Abstand der Spurweite um die Fahrlinie, dazu Mittelstreifen der Hufe
    sp_ = attr(nt, "spur").outputs["Fac"]
    rut = N.new("ShaderNodeMapRange"); rut.inputs["From Min"].default_value = 0.0
    rut.inputs["From Max"].default_value = 0.3; rut.inputs["To Min"].default_value = 1.0; rut.inputs["To Max"].default_value = 0.0
    L.new(mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", sp_, 0.78)), rut.inputs["Value"])
    nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 1.5
    L.new(tc, nr.inputs["Vector"])
    rutm = mth(nt, "MULTIPLY", rut.outputs["Result"], mth(nt, "ADD", mth(nt, "MULTIPLY", nr.outputs["Fac"], 0.6), 0.4))
    scol = mix_rgb(nt, mth(nt, "MULTIPLY", rutm, 0.55), scol, (0.11, 0.09, 0.065, 1))
    hoofm = N.new("ShaderNodeMapRange"); hoofm.inputs["From Min"].default_value = 0.0
    hoofm.inputs["From Max"].default_value = 0.45; hoofm.inputs["To Min"].default_value = 0.35; hoofm.inputs["To Max"].default_value = 0.0
    L.new(sp_, hoofm.inputs["Value"])
    scol = mix_rgb(nt, hoofm.outputs["Result"], scol, (0.16, 0.12, 0.08, 1))
    vh = N.new("ShaderNodeTexVoronoi"); vh.inputs["Scale"].default_value = 3.5
    L.new(tc, vh.inputs["Vector"])
    hoof = mth(nt, "LESS_THAN", vh.outputs["Distance"], 0.09)
    scol = mix_rgb(nt, mth(nt, "MULTIPLY", hoof, 0.45), scol, (0.12, 0.1, 0.07, 1))
    vd = N.new("ShaderNodeTexVoronoi"); vd.inputs["Scale"].default_value = 1.6
    L.new(tc, vd.inputs["Vector"])
    scol = mix_rgb(nt, mth(nt, "LESS_THAN", vd.outputs["Distance"], 0.06), scol, (0.05, 0.035, 0.015, 1))
    vst = N.new("ShaderNodeTexVoronoi"); vst.inputs["Scale"].default_value = 5.0
    L.new(tc, vst.inputs["Vector"])
    scol = mix_rgb(nt, mth(nt, "MULTIPLY", mth(nt, "LESS_THAN", vst.outputs["Distance"], 0.06), 0.8), scol,
                   (0.6, 0.5, 0.25, 1))
    col = mix_rgb(nt, sm, col, scol)
    r = mix_f(nt, sm, r, r2)
    nmix = N.new("ShaderNodeMix"); nmix.data_type = "VECTOR"
    L.new(sm, nmix.inputs["Factor"]); L.new(n, nmix.inputs[4]); L.new(n2, nmix.inputs[5])
    n = nmix.outputs[1]
    # Sandhöhe: leichte Wellen, Radspuren 2-3 cm eingefahren, Hufabdrücke als kleine Mulden
    sh = mth(nt, "ADD", mth(nt, "MULTIPLY", nzs.outputs["Fac"], 0.3), 0.38)
    sh = mth(nt, "SUBTRACT", sh, mth(nt, "MULTIPLY", rutm, 0.5))
    sh = mth(nt, "SUBTRACT", sh, mth(nt, "MULTIPLY", hoof, 0.25))
    h = mix_f(nt, sm, h, sh)
    spur = attr(nt, "spur").outputs["Fac"]
    tr = N.new("ShaderNodeMapRange"); tr.inputs["From Min"].default_value = 0.0; tr.inputs["From Max"].default_value = 6.0
    tr.inputs["To Min"].default_value = 0.78
    L.new(spur, tr.inputs["Value"])
    col = _scale_rgb(nt, col, tr.outputs["Result"])
    L.new(col, bsdf.inputs["Base Color"])
    L.new(mix_f(nt, joint.outputs["Result"], r, 0.95), bsdf.inputs["Roughness"])
    L.new(n, bsdf.inputs["Normal"])
    dn = N.new("ShaderNodeDisplacement"); dn.inputs["Scale"].default_value = 0.05
    dn.inputs["Midlevel"].default_value = 0.5
    L.new(h, dn.inputs["Height"])
    out = [x for x in N if x.type == "OUTPUT_MATERIAL"][0]
    L.new(dn.outputs["Displacement"], out.inputs["Displacement"])
    m.displacement_method = "BOTH"
    return m


def plain_material(name, rgb, rough=0.6):
    m, nt, bsdf = node_mat(name)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


M_FACADE = facade_material()


# ---------------------------------------------------------------- Materialien für den Fassaden-Baukasten
def attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a


def mul_rgb(nt, a, b):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = "MULTIPLY"
    n.inputs["Factor"].default_value = 1.0
    for key, v in (("A", a), ("B", b)):
        if isinstance(v, (tuple, list)):
            n.inputs[key].default_value = (*v[:3], 1.0)
        else:
            nt.links.new(v, n.inputs[key])
    return n.outputs["Result"]


def grime(nt, col, ao_strength=0.5, streaks=0.15, foot=0.35):
    """Alterung: Umgebungsverdeckung in Ecken, senkrechte Regenspuren, Spritzschmutz am Fuß."""
    N, L = nt.nodes, nt.links
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 6; ao.only_local = True
    ao.inputs["Distance"].default_value = 0.4
    aof = N.new("ShaderNodeMapRange")
    aof.inputs["To Min"].default_value = 1.0 - ao_strength
    L.new(ao.outputs["AO"], aof.inputs["Value"])
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = (2.5, 2.5, 0.12)
    L.new(pos, sc.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6
    L.new(sc.outputs[0], nz.inputs["Vector"])
    st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.35; st.inputs["From Max"].default_value = 0.7
    st.inputs["To Min"].default_value = 1.0 - streaks
    L.new(nz.outputs["Fac"], st.inputs["Value"])
    hb = attr(nt, "hb").outputs["Fac"]
    ft = N.new("ShaderNodeMapRange"); ft.inputs["From Min"].default_value = 0.0; ft.inputs["From Max"].default_value = 0.9
    ft.inputs["To Min"].default_value = 1.0 - foot
    L.new(hb, ft.inputs["Value"])
    f = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", aof.outputs["Result"], st.outputs["Result"]), ft.outputs["Result"])
    return _scale_rgb(nt, col, f)


def _scale_rgb(nt, col, f):
    n = nt.nodes.new("ShaderNodeVectorMath"); n.operation = "SCALE"
    nt.links.new(col, n.inputs[0]); nt.links.new(f, n.inputs["Scale"])
    return n.outputs[0]


def uv_m(nt, size, jitter=True):
    uv = nt.nodes.new("ShaderNodeUVMap").outputs["UV"]
    if jitter:  # je Haus versetzt, damit sich das Fotomuster nicht wiederholt
        var = attr(nt, "var").outputs["Fac"]
        off = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(mth(nt, "MULTIPLY", var, 13.7), off.inputs["X"])
        nt.links.new(mth(nt, "MULTIPLY", var, 7.3), off.inputs["Y"])
        a = nt.nodes.new("ShaderNodeVectorMath"); a.operation = "ADD"
        nt.links.new(uv, a.inputs[0]); nt.links.new(off.outputs[0], a.inputs[1])
        uv = a.outputs[0]
    return scaled(nt, uv, size)


def k_brick(name="K_Backstein", glazed=False):
    m, nt, bsdf = node_mat(name)
    N, L = nt.nodes, nt.links
    c, r, n = pbr_set(nt, "castle_brick_02_red", uv_m(nt, 1.5))
    var = attr(nt, "var").outputs["Fac"]
    hsv = N.new("ShaderNodeHueSaturation")
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", var, 0.035), 0.475), hsv.inputs["Hue"])
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", var, 0.25), 0.95), hsv.inputs["Saturation"])
    L.new(mth(nt, "ADD", mth(nt, "MULTIPLY", var, 0.3), 0.5), hsv.inputs["Value"])
    L.new(c, hsv.inputs["Color"])
    col = hsv.outputs["Color"]
    if glazed:
        col = mul_rgb(nt, col, (0.12, 0.16, 0.13))
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Coat Weight"].default_value = 0.6
    else:
        L.new(r, bsdf.inputs["Roughness"])
    L.new(grime(nt, col, 0.55, 0.18, 0.3), bsdf.inputs["Base Color"])
    L.new(n, bsdf.inputs["Normal"])
    return m


def k_plaster(name, light=0.0, white=None, ao=0.5, streak=0.2, rust=False):
    m, nt, bsdf = node_mat(name)
    N, L = nt.nodes, nt.links
    c, r, n = pbr_set(nt, "painted_plaster_wall", uv_m(nt, 2.0))
    grey = N.new("ShaderNodeHueSaturation"); grey.inputs["Saturation"].default_value = 0.1
    grey.inputs["Value"].default_value = 1.35
    L.new(c, grey.inputs["Color"])
    tint = attr(nt, "tint").outputs["Color"] if white is None else None
    base = white if white is not None else tint
    if light and white is None:
        base = mix_rgb(nt, light, tint, (0.9, 0.88, 0.84, 1))
    col = mul_rgb(nt, grey.outputs["Color"], base)
    nrm = n
    if rust:
        # Quaderfugen im Erdgeschoss (nur Putzfassaden mit Rustika)
        hb = attr(nt, "hb").outputs["Fac"]
        flag = attr(nt, "flag").outputs["Fac"]
        inside = mth(nt, "MULTIPLY", mth(nt, "GREATER_THAN", hb, 0.6), mth(nt, "LESS_THAN", hb, 3.95))
        g = mth(nt, "MULTIPLY", band(nt, hb, 0.42, 0.03, 0.6), mth(nt, "MULTIPLY", inside, flag))
        col = mix_rgb(nt, mth(nt, "MULTIPLY", g, 0.45), col, (0.1, 0.09, 0.08, 1))
        bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.02
        L.new(mth(nt, "SUBTRACT", 1.0, g), bump.inputs["Height"]); L.new(n, bump.inputs["Normal"])
        nrm = bump.outputs["Normal"]
    L.new(grime(nt, col, ao, streak, 0.4), bsdf.inputs["Base Color"])
    L.new(r, bsdf.inputs["Roughness"])
    L.new(nrm, bsdf.inputs["Normal"])
    return m


def k_stone():
    m, nt, bsdf = node_mat("K_Sandstein")
    c, r, n = pbr_set(nt, "old_sandstone_02", uv_m(nt, 1.53))
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.45
    hsv.inputs["Value"].default_value = 1.1
    nt.links.new(c, hsv.inputs["Color"])
    col = mul_rgb(nt, hsv.outputs["Color"], attr(nt, "tint").outputs["Color"])
    nt.links.new(grime(nt, col, 0.5, 0.2, 0.3), bsdf.inputs["Base Color"])
    nt.links.new(r, bsdf.inputs["Roughness"]); nt.links.new(n, bsdf.inputs["Normal"])
    return m


def k_paint(name, rough=0.4, planks=False):
    """Gestrichenes Holz (Fensterrahmen, Türen, Läden): Farbe aus dem Attribut tint."""
    m, nt, bsdf = node_mat(name)
    N, L = nt.nodes, nt.links
    tint = attr(nt, "tint").outputs["Color"]
    if planks:
        c, r, n = pbr_set(nt, "distressed_painted_planks", uv_m(nt, 1.6, False))
        g = N.new("ShaderNodeHueSaturation"); g.inputs["Saturation"].default_value = 0.0
        g.inputs["Value"].default_value = 1.5
        L.new(c, g.inputs["Color"])
        col = mul_rgb(nt, tint, mix_rgb(nt, 0.6, (1, 1, 1, 1), g.outputs["Color"]))
        L.new(r, bsdf.inputs["Roughness"]); L.new(n, bsdf.inputs["Normal"])
    else:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8.0
        L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], nz.inputs["Vector"])
        col = mul_rgb(nt, tint, mix_rgb(nt, nz.outputs["Fac"], (0.85, 0.85, 0.85, 1), (1.05, 1.05, 1.05, 1)))
        bsdf.inputs["Roughness"].default_value = rough
    L.new(grime(nt, col, 0.45, 0.12, 0.2), bsdf.inputs["Base Color"])
    return m


def k_glass():
    m, nt, bsdf = node_mat("K_Glas")
    N, L = nt.nodes, nt.links
    bsdf.inputs["Base Color"].default_value = (0.92, 0.95, 0.93, 1)
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.015
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Thin Wall"].default_value = True
    # altes Zylinderglas: leicht wellig, jede Scheibe etwas anders
    var = attr(nt, "var").outputs["Fac"]
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
    a = N.new("ShaderNodeVectorMath"); a.operation = "ADD"
    L.new(pos, a.inputs[0]); L.new(var, a.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 2
    L.new(a.outputs[0], nz.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.04
    L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def k_interior():
    m, nt, bsdf = node_mat("K_Innenraum")
    N, L = nt.nodes, nt.links
    var = attr(nt, "var").outputs["Fac"]
    shop = mth(nt, "GREATER_THAN", var, 0.88)
    dark = mix_rgb(nt, var, (0.012, 0.010, 0.008, 1), (0.04, 0.03, 0.022, 1))
    col = mix_rgb(nt, shop, dark, (0.11, 0.085, 0.06, 1))
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5
    L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], nz.inputs["Vector"])
    col = mul_rgb(nt, col, mix_rgb(nt, nz.outputs["Fac"], (0.5, 0.5, 0.5, 1), (1.4, 1.3, 1.2, 1)))
    L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    return m


def k_curtain():
    m, nt, bsdf = node_mat("K_Gardine")
    N, L = nt.nodes, nt.links
    var = attr(nt, "var").outputs["Fac"]
    bsdf.inputs["Base Color"].default_value = (0.78, 0.76, 0.7, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    uv = N.new("ShaderNodeUVMap").outputs["UV"]
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 70.0
    L.new(uv, vo.inputs["Vector"])
    lace = mth(nt, "GREATER_THAN", vo.outputs["Distance"], 0.25)
    sheer = mth(nt, "GREATER_THAN", var, 1.0)
    alpha = mix_f(nt, sheer, mth(nt, "ADD", mth(nt, "MULTIPLY", lace, 0.3), 0.55),
                  mth(nt, "ADD", mth(nt, "MULTIPLY", lace, 0.25), 0.3))
    L.new(alpha, bsdf.inputs["Alpha"])
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return m


def k_flat(name, rgb, rough, metallic=0.0, noise=True):
    m, nt, bsdf = node_mat(name)
    N, L = nt.nodes, nt.links
    if noise:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
        L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], nz.inputs["Vector"])
        col = mul_rgb(nt, attr(nt, "tint").outputs["Color"] if rgb is None else rgb,
                      mix_rgb(nt, nz.outputs["Fac"], (0.7, 0.7, 0.7, 1), (1.15, 1.15, 1.15, 1)))
        L.new(grime(nt, col, 0.4, 0.15, 0.2), bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def k_sidewalk():
    m, nt, bsdf = node_mat("K_Granitplatten")
    c, r, n = pbr_set(nt, "granite_tile", uv_m(nt, 2.3))
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.4
    hsv.inputs["Value"].default_value = 2.1
    nt.links.new(c, hsv.inputs["Color"])
    nt.links.new(grime(nt, hsv.outputs["Color"], 0.4, 0.2, 0.0), bsdf.inputs["Base Color"])
    nt.links.new(r, bsdf.inputs["Roughness"]); nt.links.new(n, bsdf.inputs["Normal"])
    return m


def k_awning():
    m, nt, bsdf = node_mat("K_Markise")
    N, L = nt.nodes, nt.links
    var = attr(nt, "var").outputs["Fac"]
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].color = (*lin((0.55, 0.12, 0.1)), 1)
    els[1].position = 0.3; els[1].color = (*lin((0.2, 0.33, 0.22)), 1)
    e = els.new(0.6); e.color = (*lin((0.45, 0.32, 0.18)), 1)
    e = els.new(0.82); e.color = (*lin((0.25, 0.3, 0.4)), 1)
    L.new(var, ramp.inputs["Fac"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(N.new("ShaderNodeUVMap").outputs["UV"], sep.inputs["Vector"])
    stripe = band(nt, sep.outputs["X"], 0.5, 0.25, 0.0)
    col = mix_rgb(nt, stripe, ramp.outputs["Color"], (*lin((0.85, 0.82, 0.72)), 1))
    L.new(grime(nt, col, 0.3, 0.1, 0.0), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.3
    return m


def lin(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


KIT_MATS = {
    "brick": k_brick(), "glazed": k_brick("K_Glasur", glazed=True),
    "plaster": k_plaster("K_Putz", rust=True), "trim": k_plaster("K_Stuck", light=0.45, ao=0.6),
    "niche": k_plaster("K_Nische_weiss", white=(*lin((0.86, 0.85, 0.8)), 1), ao=0.6, streak=0.25),
    "stone": k_stone(), "frame": k_paint("K_Rahmen", 0.38), "wood": k_paint("K_Holz", planks=True),
    "glass": k_glass(), "interior": k_interior(), "curtain": k_curtain(),
    "timber": k_flat("K_Fachwerkholz", None, 0.75), "metal": k_flat("K_Zink", (0.33, 0.34, 0.35), 0.45, 0.6),
    "sidewalk": k_sidewalk(), "awning": k_awning(),
}
M_ROOF = roof_material()
M_PAVE = pavement_material()


def copper_material():
    """Kupferhelm, dunkel wie auf den Postkarten um 1905-1910 (heute grün; Farbe 1890 unsicher)."""
    m, nt, bsdf = node_mat("Kupfer_Patina")
    N, L = nt.nodes, nt.links
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
    L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], nz.inputs["Vector"])
    dunkel, hell = ((0.08, 0.085, 0.08), (0.17, 0.2, 0.18)) if JAHR == 1890 else ((0.24, 0.42, 0.36), (0.45, 0.63, 0.54))
    col = mix_rgb(nt, nz.outputs["Fac"], (*lin(dunkel), 1), (*lin(hell), 1))
    L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Metallic"].default_value = 0.3
    # senkrechte Falzen der Kupferbahnen
    pos = N.new("ShaderNodeSeparateXYZ"); L.new(N.new("ShaderNodeTexCoord").outputs["Object"], pos.inputs["Vector"])
    wav = N.new("ShaderNodeTexWave"); wav.inputs["Scale"].default_value = 1.6
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], wav.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3
    L.new(wav.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


M_COPPER = copper_material()

# ---------------------------------------------------------------- Gebäude
# Kirchen ohne Fensterraster; was es 1890 noch nicht gab, wird nicht gebaut (research/1890/faktencheck.md)
NO_WINDOWS = {"DENILD8700002yTP", "DENILD8700002A7h"}   # St. Johannis, St. Nicolai
NOT_IN_1890 = {"DENILD8700002wzU"} if JAHR == 1890 else set()   # Wasserturm (1907)
coll = bpy.data.collections.new("Gebaeude_LoD2")
scene.collection.children.link(coll)
replaced, SIGNS, LANTERNS = set(), [], []
if BAUKASTEN:
    import fassaden
    if JAHR == 2035:
        import haeuser_2035
        import zukunft_2035
        zukunft_2035.fenster_merken()
        haeuser_2035.vorbereiten(data, AXIS)
        fassaden.GIEBEL_ZU = True
    kit_coll = bpy.data.collections.new("Fassaden_Baukasten")
    scene.collection.children.link(kit_coll)
    data["buildings"] = [b for b in data["buildings"] if b["id"] not in NOT_IN_1890]
    replaced, SIGNS, _, LANTERNS = fassaden.build(data, kit_coll, KIT_MATS, AXIS, skip_ids=NO_WINDOWS | NOT_IN_1890)
built = 0
for b in data["buildings"]:
    pts = [q for _, p in b["s"] for q in p]
    cx = sum(q[0] for q in pts) / len(pts)
    cy = sum(q[1] for q in pts) / len(pts)
    if dist_to_path(cx, cy) > KEEP_RADIUS or b["id"] in NOT_IN_1890:
        continue
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    eave_layer = bm.faces.layers.float.new("eave")
    hb_layer = bm.verts.layers.float.new("hb")
    var_layer = bm.faces.layers.float.new("var")
    zmin = min(q[2] for q in pts)
    walls_top = [q[2] for k, p in b["s"] if k == "wall" for q in p]
    eave_h = (max(walls_top) - zmin) if walls_top else 0.0
    for kind, poly in b["s"]:
        if kind in ("closure", "ground") or id(poly) in replaced:
            continue
        verts = [bm.verts.new((q[0], q[1], q[2])) for q in poly]
        try:
            f = bm.faces.new(verts)
        except ValueError:
            continue
        f.material_index = 0 if kind == "wall" else 1
        if b["id"] == "DENILD8700002yTP" and kind == "roof" and min(q[2] for q in poly) > zmin + 40:
            f.material_index = 2  # Turmhelm Kupfer
        f[eave_layer] = -1.0 if b["id"] in NO_WINDOWS else eave_h - 0.6
        f[var_layer] = 0.35
        for v in verts:
            v[hb_layer] = v.co.z - zmin
        if b["id"] in NO_WINDOWS and kind == "wall":
            f.material_index = 3  # Kirchen: Backstein wie der Baukasten
        # UV: Wand = (Weg entlang der Wand, Höhe über Gebäudefuß); Dach = Draufsicht
        if kind == "wall":
            a, c = Vector(poly[0][:2]), Vector(poly[1][:2])
            for p in poly[2:]:
                if (Vector(p[:2]) - a).length > (c - a).length:
                    c = Vector(p[:2])
            d = (c - a).normalized() if (c - a).length > 1e-6 else Vector((1, 0))
            for loop in f.loops:
                v = loop.vert.co
                loop[uv_layer].uv = ((Vector((v.x, v.y)) - a).dot(d), v.z - zmin)
        else:
            if JAHR != 1890:
                f.normal_update()   # sonst ist die Normale (0, 0, 0) und die Ziegelreihen laufen schräg
            n = f.normal
            # entlang der Falllinie messen, damit die Ziegelreihen parallel zur Traufe laufen
            down = Vector((n.x, n.y)).normalized() if Vector((n.x, n.y)).length > 1e-6 else Vector((0, 1))
            side = Vector((-down.y, down.x))
            for loop in f.loops:
                v = loop.vert.co
                loop[uv_layer].uv = (Vector((v.x, v.y)).dot(side), v.z * 1.4 + Vector((v.x, v.y)).dot(down))
    if not bm.faces:
        bm.free()
        continue
    me = bpy.data.meshes.new(b["id"] or "bldg")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M_FACADE)
    me.materials.append(M_ROOF)
    me.materials.append(M_COPPER)
    me.materials.append(KIT_MATS["brick"])
    ob = bpy.data.objects.new(me.name, me)
    coll.objects.link(ob)
    built += 1
print("Gebäude gebaut:", built)

# ---------------------------------------------------------------- Schilder (Schrift: Old Standard TT / UnifrakturMaguntia, OFL)
FONTS = {}
for key, fn in (("antiqua", "OldStandard-Bold.ttf"), ("fraktur", "UnifrakturMaguntia-Book.ttf")):
    p = os.path.join(HERE, "assets", "fonts", fn)
    if os.path.exists(p):
        FONTS[key] = bpy.data.fonts.load(p, check_existing=True)
M_GOLD = plain_material("Blattgold", (0.83, 0.62, 0.3), 0.3)
M_GOLD.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
M_SIGNPAINT = plain_material("Schildfarbe_schwarz", (0.02, 0.02, 0.02), 0.5)
from mathutils import Matrix
for fr, font, text, u, z, d, h in SIGNS:
    cu = bpy.data.curves.new("Schild", "FONT")
    cu.body = text
    if font in FONTS:
        cu.font = FONTS[font]
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.size = h
    cu.extrude = 0.006
    ob = bpy.data.objects.new("Schild_" + text, cu)
    scene.collection.objects.link(ob)
    pos = fr.P(u, z, d + 0.008)
    rot = Matrix((fr.U, Vector((0, 0, 1)), fr.N)).transposed().to_4x4()
    ob.matrix_world = Matrix.Translation(pos) @ rot
    ob.data.materials.append(M_GOLD if d > 0.05 else M_SIGNPAINT)
    # Schrift auf die Breite des Schildbretts begrenzen
    bpy.context.view_layer.update()
    w = ob.dimensions.x
    maxw = 3.4 if d > 0.05 else 9.0
    if w > maxw:
        cu.size = h * maxw / w
print("Schilder:", len(SIGNS))

# ---------------------------------------------------------------- Gelände (Pflaster)
xs = [p[0] for p in PATH]
ys = [p[1] for p in PATH]
x0, x1 = min(xs) - KEEP_RADIUS, max(xs) + KEEP_RADIUS
y0, y1 = min(ys) - KEEP_RADIUS, max(ys) + KEEP_RADIUS
step = 1.0 if "--grob" not in argv else 2.0   # 1 m, damit der Rand der Sandfelder sauber sitzt
nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
bm = bmesh.new()
grid = []
for j in range(ny):
    row = []
    for i in range(nx):
        x, y = x0 + i * step, y0 + j * step
        row.append(bm.verts.new((x, y, terrain_z(x, y) - 0.05)))
    grid.append(row)
for j in range(ny - 1):
    for i in range(nx - 1):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
me = bpy.data.meshes.new("Pflaster")
bm.to_mesh(me)
bm.free()
sp = me.attributes.new("spur", "FLOAT", "POINT")
sp.data.foreach_set("value", [dist_to_path(v.co.x, v.co.y) for v in me.vertices])
sa = me.attributes.new("sand", "FLOAT", "POINT")
sa.data.foreach_set("value", [sand_mask(v.co.x, v.co.y) for v in me.vertices])
me.materials.append(M_PAVE)
for p in me.polygons:
    p.use_smooth = True
ground = bpy.data.objects.new("Pflaster", me)
scene.collection.objects.link(ground)
# echte Höhe der Pflastersteine: adaptive Unterteilung (fein nahe der Kamera, grob in der Ferne)
sub = ground.modifiers.new("Unterteilung", "SUBSURF")
sub.subdivision_type = "SIMPLE"
sub.levels = 0
if hasattr(sub, "use_adaptive_subdivision"):
    sub.use_adaptive_subdivision = True
    scene.cycles.dicing_rate = opt("--dicing", 1.5)
    scene.cycles.offscreen_dicing_scale = 8.0

# ---------------------------------------------------------------- Gaslaternen (Gusseisen, Lüneburg hat Gas seit 1858)
M_IRON = plain_material("Gusseisen_gruen", lin((0.05, 0.08, 0.06)), 0.45)
M_LGLASS = KIT_MATS["glass"]


def lantern_template():
    c = bpy.data.collections.new("Vorlage_Gaslaterne")
    parts = []

    def add(kind, mat, **kw):
        getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(**kw)
        o = bpy.context.active_object
        o.data.materials.append(mat)
        for col in o.users_collection:
            col.objects.unlink(o)
        c.objects.link(o)
        parts.append(o)
        return o

    add("cylinder", M_IRON, radius=0.16, depth=0.45, location=(0, 0, 0.22), vertices=16)
    add("cone", M_IRON, radius1=0.12, radius2=0.06, depth=0.4, location=(0, 0, 0.65), vertices=16)
    add("cone", M_IRON, radius1=0.06, radius2=0.042, depth=2.3, location=(0, 0, 2.0), vertices=12)
    for z in (0.9, 3.1):
        add("torus", M_IRON, major_radius=0.06, minor_radius=0.02, location=(0, 0, z))
    add("cylinder", M_IRON, radius=0.018, depth=0.7, location=(0, 0, 2.75), rotation=(0, math.radians(90), 0))
    add("cylinder", M_IRON, radius=0.04, depth=0.12, location=(0, 0, 3.2), vertices=12)
    add("cone", M_LGLASS, radius1=0.17, radius2=0.26, depth=0.55, location=(0, 0, 3.55), vertices=4,
        rotation=(0, 0, math.radians(45)))
    add("cone", M_IRON, radius1=0.32, radius2=0.02, depth=0.3, location=(0, 0, 3.98), vertices=4,
        rotation=(0, 0, math.radians(45)))
    add("cylinder", M_IRON, radius=0.27, depth=0.03, location=(0, 0, 3.83), vertices=4, rotation=(0, 0, math.radians(45)))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        add("cylinder", M_IRON, radius=0.012, depth=0.56, location=(0.22 * math.cos(a), 0.22 * math.sin(a), 3.55),
            rotation=(0, 0, 0))
    add("uv_sphere", M_IRON, radius=0.04, location=(0, 0, 4.18), segments=12, ring_count=6)
    return c


def cart_template():
    """Zweirädriger Handkarren (Bäcker, Händler): Kasten aus Brettern, Speichenräder, Deichselholme."""
    c = bpy.data.collections.new("Vorlage_Handkarren")
    M_CW = KIT_MATS["wood"]
    wood = plain_material("Karrenholz", lin((0.36, 0.27, 0.18)), 0.75)

    def add(kind, mat, **kw):
        getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(**kw)
        o = bpy.context.active_object
        o.data.materials.append(mat)
        for col in o.users_collection:
            col.objects.unlink(o)
        c.objects.link(o)
        return o

    R = 0.55
    for sx in (-0.62, 0.62):
        add("torus", M_IRON, major_radius=R, minor_radius=0.035, location=(sx, 0, R), rotation=(0, math.radians(90), 0),
            major_segments=32, minor_segments=8)
        add("cylinder", wood, radius=0.09, depth=0.18, location=(sx, 0, R), rotation=(0, math.radians(90), 0))
        for k in range(10):
            a = math.pi * k / 10
            add("cylinder", wood, radius=0.018, depth=2 * R - 0.06, location=(sx, 0, R),
                rotation=(a, 0, 0))
    add("cylinder", M_IRON, radius=0.03, depth=1.35, location=(0, 0, R), rotation=(0, math.radians(90), 0))
    add("cube", wood, size=1, location=(0, 0.05, R + 0.18), scale=(1.1, 1.5, 0.05))
    for sx in (-0.55, 0.55):
        add("cube", wood, size=1, location=(sx, 0.05, R + 0.36), scale=(0.04, 1.5, 0.32))
    for sy in (-0.7, 0.8):
        add("cube", wood, size=1, location=(0, sy, R + 0.36), scale=(1.1, 0.04, 0.32))
    for sx in (-0.42, 0.42):
        add("cylinder", wood, radius=0.03, depth=1.6, location=(sx, 1.4, R - 0.05),
            rotation=(math.radians(100), 0, 0))
    return c


if LANTERNS:
    cc = cart_template()
    rng_k = random.Random(3)
    for p, ang in LANTERNS[1::4]:
        e = bpy.data.objects.new("Handkarren", None)
        e.instance_type = "COLLECTION"; e.instance_collection = cc
        off = Vector((math.cos(ang), math.sin(ang), 0))
        side = Vector((-off.y, off.x, 0))
        q = p + off * 1.3 + side * rng_k.uniform(3.0, 6.0)
        e.location = (q.x, q.y, terrain_z(q.x, q.y))
        e.rotation_euler = (math.radians(-9), 0, ang + math.radians(rng_k.uniform(60, 120)))
        scene.collection.objects.link(e)

if LANTERNS:
    lc = lantern_template()
    for p, ang in LANTERNS:
        e = bpy.data.objects.new("Gaslaterne", None)
        e.instance_type = "COLLECTION"; e.instance_collection = lc
        e.location = p; e.rotation_euler = (0, 0, ang)
        scene.collection.objects.link(e)
    print("Gaslaternen:", len(LANTERNS))

# ---------------------------------------------------------------- Schornsteine auf den Dächern, Brennerei-Schornstein Nr. 22
import fassaden as _fk
chim = _fk.Acc("Schornsteine")


def wbox(acc, x, y, z0, z1, sx, sy, ang, tint=(1, 1, 1)):
    ca, sa = math.cos(ang), math.sin(ang)
    def P(u, v, z):
        return Vector((x + u * ca - v * sa, y + u * sa + v * ca, z))
    cs = [(-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)]
    for i in range(4):
        (u0, v0), (u1, v1) = cs[i], cs[(i + 1) % 4]
        L = math.hypot(u1 - u0, v1 - v0)
        acc.add([P(u0, v0, z0), P(u1, v1, z0), P(u1, v1, z1), P(u0, v0, z1)],
                [(0, z0), (L, z0), (L, z1), (0, z1)], [2, 2, 2, 2], tint, 0.4)
    acc.add([P(*c_, z1) for c_ in cs], [(c_[0], c_[1]) for c_ in cs], [2] * 4, tint, 0.4)


rng_c = random.Random(22)
for b in data["buildings"]:
    roofs = [p for k, p in b["s"] if k == "roof"]
    if not roofs or b["id"] in NO_WINDOWS:
        continue
    pts = [q for p in roofs for q in p]
    cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
    if dist_to_path(cx, cy) > 90:
        continue
    zt = max(q[2] for q in pts)
    ridge = [q for q in pts if q[2] > zt - 0.25]
    a, c_ = ridge[0], max(ridge, key=lambda q: (q[0] - ridge[0][0]) ** 2 + (q[1] - ridge[0][1]) ** 2)
    ang = math.atan2(c_[1] - a[1], c_[0] - a[0])
    for t in ([0.25, 0.75] if rng_c.random() < 0.5 else [rng_c.uniform(0.2, 0.8)]):
        x = a[0] + (c_[0] - a[0]) * t; y = a[1] + (c_[1] - a[1]) * t
        wbox(chim, x, y, zt - 1.5, zt + rng_c.uniform(0.8, 1.6), 0.3, 0.4, ang)
# Brennerei Wiegels, Am Sande 22: 30 m Schornstein um 1865 im Hof
for b in data["buildings"]:
    if JAHR == 1890 and "Am Sande 22" in b.get("addr", []):
        g = [q for k, p in b["s"] if k == "ground" for q in p]
        gx = sum(q[0] for q in g) / len(g); gy = sum(q[1] for q in g) / len(g); gz = min(q[2] for q in g)
        # vom Platz weg nach hinten in den Hof
        d, pnear, _ = __import__("fassaden_analyse").nearest_on_path(gx, gy, AXIS)
        vx, vy = (gx - pnear[0]) / d, (gy - pnear[1]) / d
        x, y = gx + vx * 14, gy + vy * 14
        seg = 16
        for k in range(seg):
            a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
            for z0, z1, r0, r1 in ((gz, gz + 28.5, 1.15, 0.7), (gz + 28.5, gz + 30.0, 0.85, 0.85)):
                P = [Vector((x + r0 * math.cos(a0), y + r0 * math.sin(a0), z0)),
                     Vector((x + r0 * math.cos(a1), y + r0 * math.sin(a1), z0)),
                     Vector((x + r1 * math.cos(a1), y + r1 * math.sin(a1), z1)),
                     Vector((x + r1 * math.cos(a0), y + r1 * math.sin(a0), z1))]
                L0 = r0 * (a1 - a0)
                chim.add(P, [(k * L0, z0), ((k + 1) * L0, z0), ((k + 1) * L0, z1), (k * L0, z1)], [5] * 4, (1, 1, 1), 0.7)
        print("Brennerei-Schornstein bei", round(x), round(y))
        break
chim.to_object(KIT_MATS["brick"], scene.collection)

# ---------------------------------------------------------------- Anbinde-Insel in der Platzmitte
import fassaden as _fk0
hitch = _fk0.Acc("Anbindebalken")
iron = _fk0.Acc("Ringe")
M_WATER = plain_material("Wasser_Traenke", (0.015, 0.02, 0.02), 0.03)
M_HAY = plain_material("Heu", lin((0.55, 0.47, 0.3)), 0.95)
_hn = M_HAY.node_tree.nodes
_hz = _hn.new("ShaderNodeTexNoise"); _hz.inputs["Scale"].default_value = 60.0; _hz.inputs["Detail"].default_value = 8
_hbump = _hn.new("ShaderNodeBump"); _hbump.inputs["Strength"].default_value = 0.8
M_HAY.node_tree.links.new(_hz.outputs["Fac"], _hbump.inputs["Height"])
M_HAY.node_tree.links.new(_hbump.outputs["Normal"], _hn["Principled BSDF"].inputs["Normal"])
_hmix = _hn.new("ShaderNodeMix"); _hmix.data_type = "RGBA"
_hmix.inputs["A"].default_value = (*lin((0.35, 0.28, 0.15)), 1); _hmix.inputs["B"].default_value = (*lin((0.66, 0.57, 0.36)), 1)
M_HAY.node_tree.links.new(_hz.outputs["Fac"], _hmix.inputs["Factor"])
M_HAY.node_tree.links.new(_hmix.outputs["Result"], _hn["Principled BSDF"].inputs["Base Color"])
water = bmesh.new()
WOOD = lin((0.30, 0.21, 0.13))
WOOD_WET = lin((0.2, 0.14, 0.09))
rng_h = random.Random(1890)


def gz(x, y):
    return terrain_z(x, y) - 0.03


def bar(acc, s0, s1, lat, z0, z1, half_w, tint):
    """Balken entlang der Fahrlinie von s0 bis s1 (folgt dem Knick der Linie über die Endpunkte)."""
    xa, ya, _ = path_pt(s0, lat)
    xb, yb, _ = path_pt(s1, lat)
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    L = math.hypot(xb - xa, yb - ya)
    wbox(acc, cx, cy, gz(cx, cy) + z0, gz(cx, cy) + z1, L / 2, half_w, math.atan2(yb - ya, xb - xa), tint)


n_posts = 0
# Insel: gepflasterte Oberfläche 15 cm über der Sandfahrbahn
S0, S1 = ISLAND_S
ib = bmesh.new()
rows = []
ns_, nl_ = int(S1 - S0) + 1, int(2 * ISLAND_W / 0.8) + 1
for i in range(ns_):
    row = []
    for j in range(nl_):
        x, y, _ = path_pt(S0 + (S1 - S0) * i / (ns_ - 1), -ISLAND_W + 2 * ISLAND_W * j / (nl_ - 1))
        row.append(ib.verts.new((x, y, terrain_z(x, y) - 0.05 + 0.15)))
    rows.append(row)
for i in range(ns_ - 1):
    for j in range(nl_ - 1):
        ib.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
ime = bpy.data.meshes.new("Insel")
ib.to_mesh(ime); ib.free()
for nm_, val in (("spur", 10.0), ("sand", 0.0)):
    at_ = ime.attributes.new(nm_, "FLOAT", "POINT")
    at_.data.foreach_set("value", [val] * len(ime.vertices))
ime.materials.append(M_PAVE)
for pl in ime.polygons:
    pl.use_smooth = True
iob = bpy.data.objects.new("Insel", ime)
scene.collection.objects.link(iob)
isub = iob.modifiers.new("Unterteilung", "SUBSURF"); isub.subdivision_type = "SIMPLE"; isub.levels = 0
if hasattr(isub, "use_adaptive_subdivision"):
    isub.use_adaptive_subdivision = True
# Bordstein aus Granit rundum
curb = _fk0.Acc("Bordstein")
GRANIT = lin((0.62, 0.61, 0.58))
for sg in (1, -1):
    s = S0
    while s < S1 - 0.01:
        s2 = min(S1, s + 4.0)
        bar(curb, s, s2, sg * (ISLAND_W + 0.06), -0.2, 0.17, 0.14, GRANIT)
        s = s2
for se in (S0 - 0.06, S1 + 0.06):
    x, y, ang = path_pt(se, 0.0)
    wbox(curb, x, y, gz(x, y) - 0.2, gz(x, y) + 0.17, 0.14, ISLAND_W + 0.2, ang, GRANIT)
curb.to_object(KIT_MATS["stone"], scene.collection)
# Anbindebalken an beiden Längsseiten, Pfosten alle 4,5 m, Lücken zum Durchgehen
for sg in (1, -1):
    lat_r = sg * (ISLAND_W - 0.45)
    s = S0 + 2.5
    while s + 9.0 < S1 - 2.0:
        for k in range(3):
            x, y, ang = path_pt(s + 4.5 * k, lat_r)
            z = gz(x, y) + 0.15
            wbox(hitch, x, y, z, z + 1.18, 0.08, 0.08, ang, WOOD)
            wbox(hitch, x, y, z + 1.18, z + 1.22, 0.1, 0.1, ang, WOOD)
            rx, ry, _ = path_pt(s + 4.5 * k, lat_r + sg * 0.1)
            wbox(iron, rx, ry, z + 0.98, z + 1.08, 0.05, 0.015, ang, (1, 1, 1))
            n_posts += 1
        bar(hitch, s - 0.25, s + 9.25, lat_r, 0.15 + 0.96, 0.15 + 1.08, 0.06, WOOD)
        s += 12.0
# Tränken an beiden Enden der Insel, Heu daneben
for st in (S0 + 3.2, S1 - 3.2, (S0 + S1) / 2):
    x, y, ang = path_pt(st, 0.0)
    z = gz(x, y) + 0.15
    ca, sa_ = math.cos(ang), math.sin(ang)

    def off(u, v):
        return x + u * ca - v * sa_, y + u * sa_ + v * ca
    for u in (-1.0, 1.0):
        px_, py_ = off(u, 0.0)
        wbox(hitch, px_, py_, z, z + 0.25, 0.08, 0.36, ang, WOOD_WET)
    wbox(hitch, x, y, z + 0.25, z + 0.31, 1.3, 0.36, ang, WOOD_WET)
    for v in (-0.33, 0.33):
        px_, py_ = off(0.0, v)
        wbox(hitch, px_, py_, z + 0.25, z + 0.82, 1.3, 0.04, ang, WOOD_WET)
    for u in (-1.27, 1.27):
        px_, py_ = off(u, 0.0)
        wbox(hitch, px_, py_, z + 0.25, z + 0.82, 0.04, 0.33, ang, WOOD_WET)
    vs_ = [water.verts.new((*off(uu, vv), z + 0.72)) for uu, vv in ((-1.23, -0.29), (1.23, -0.29), (1.23, 0.29), (-1.23, 0.29))]
    water.faces.new(vs_)
    for k in range(2):
        hx, hy, _ = path_pt(st + rng_h.uniform(3.5, 6.5) * (1 if k else -1), rng_h.uniform(-1.6, 1.6))
        hb = bmesh.new()
        bmesh.ops.create_uvsphere(hb, u_segments=14, v_segments=8, radius=1.0)
        for v in hb.verts:
            n_ = 1.0 + 0.18 * math.sin(7 * v.co.x + 3 * v.co.y) * math.cos(5 * v.co.z)
            v.co = Vector((v.co.x * 0.7 * n_, v.co.y * 0.55 * n_, max(v.co.z, -0.1) * 0.35 * n_))
        hme = bpy.data.meshes.new("Heu")
        hb.to_mesh(hme); hb.free()
        hme.materials.append(M_HAY)
        for pl in hme.polygons:
            pl.use_smooth = True
        ho = bpy.data.objects.new("Heu", hme)
        ho.location = (hx, hy, gz(hx, hy) + 0.15)
        ho.rotation_euler = (0, 0, rng_h.uniform(0, 6.28))
        scene.collection.objects.link(ho)
hitch.to_object(KIT_MATS["timber"], scene.collection)
iron.to_object(KIT_MATS["metal"], scene.collection)
wme = bpy.data.meshes.new("Traenkwasser")
water.to_mesh(wme); water.free()
wme.materials.append(M_WATER)
scene.collection.objects.link(bpy.data.objects.new("Traenkwasser", wme))
print("Anbinde-Insel:", n_posts, "Pfosten, 3 Tränken")

# ---------------------------------------------------------------- Himmel (echtes HDRI, CC0) mit Sonne
# 27.8.1890, 9 Uhr Ortszeit (Drehbuch: Glockenschlag neun Am Sande): Sonne etwa 31° hoch, Azimut etwa 108° (Ostsüdost)
SUN_EL, SUN_AZ = math.radians(opt("--sun-el", 31.0)), math.radians(opt("--sun-az", 108.0))
world = bpy.data.worlds.new("Himmel")
scene.world = world
world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
wout = wn.nodes.new("ShaderNodeOutputWorld")
bg = wn.nodes.new("ShaderNodeBackground")
env = wn.nodes.new("ShaderNodeTexEnvironment")
if JAHR == 2035:   # eigener blauer Himmel mit Haufenwolken (himmel_2035.py)
    env.image = bpy.data.images.load(os.path.join(HERE, "..", "..", "stadtmodell", "2035", "himmel", "himmel_2035.exr"), check_existing=True)
else:
    env.image = bpy.data.images.load(os.path.join(HERE, "assets", "polyhaven", "himmel_4k.hdr"), check_existing=True)
# Sonne im HDRI finden (hellster Bildpunkt) und das HDRI so drehen, dass sie bei SUN_AZ steht
import numpy as np
w, h = env.image.size
px = np.empty(w * h * 4, dtype=np.float32)
env.image.pixels.foreach_get(px)
lum = px.reshape(h, w, 4)[..., :3].sum(-1)
iy, ix = np.unravel_index(int(lum.argmax()), lum.shape)
u = (ix + 0.5) / w
if JAHR == 2035:   # dieser Himmel hat keine Sonnenscheibe, sie kommt als Licht dazu
    import himmel_2035
    u, iy = himmel_2035.SONNE_U, (himmel_2035.SONNE_EL + 90) / 180 * h
    sonne = bpy.data.lights.new("Sonne_2035", "SUN")
    sonne.energy, sonne.angle, sonne.color = opt("--sonne", 5.0), math.radians(0.6), (1.0, 0.95, 0.87)
    sob = bpy.data.objects.new("Sonne_2035", sonne)
    sob.rotation_euler = (math.radians(90 - himmel_2035.SONNE_EL), 0, math.pi - SUN_AZ)   # scheint aus Richtung SUN_AZ
    scene.collection.objects.link(sob)
# Blender-Equirect: Richtung (x, y) -> u = atan2(y, -x) / 2pi + 0.5
hdri_dir = math.atan2(math.sin(2 * math.pi * (u - 0.5)), -math.cos(2 * math.pi * (u - 0.5)))
want = math.atan2(math.cos(SUN_AZ), math.sin(SUN_AZ))  # Richtung als Winkel in der xy-Ebene (x = Ost, y = Nord)
mapping = wn.nodes.new("ShaderNodeMapping")
mapping.inputs["Rotation"].default_value = (0, 0, want - hdri_dir)
tcw = wn.nodes.new("ShaderNodeTexCoord")
wn.links.new(tcw.outputs["Generated"], mapping.inputs["Vector"])
wn.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
bg.inputs["Strength"].default_value = 1.0
wn.links.new(env.outputs["Color"], bg.inputs["Color"])
wn.links.new(bg.outputs["Background"], wout.inputs["Surface"])
# Blender speichert Bildzeilen von unten nach oben
print("HDRI-Sonne bei u =", round(u, 3), "Höhe", round((iy + 0.5) / h * 180 - 90, 1), "Grad")

# ---------------------------------------------------------------- Kutsche nach Referenzbild (Platzhalter bis MPFB2/Pferdemodell)
rig = bpy.data.objects.new("Kutsche", None)
scene.collection.objects.link(rig)


def fur_material(name, base, dark, sheen=0.0):
    m, nt, bsdf = node_mat(name)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], noise.inputs["Vector"])
    col = mix_rgb(nt, noise.outputs["Fac"], (*dark, 1), (*base, 1))
    L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    if sheen and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 180.0
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    L.new(fine.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


M_FUR = fur_material("Fell_braun", (0.16, 0.07, 0.03), (0.06, 0.025, 0.012), sheen=0.3)
M_MANE = plain_material("Maehne", (0.02, 0.012, 0.008), 0.7)
M_COAT = fur_material("Wollrock", (0.022, 0.022, 0.024), (0.010, 0.010, 0.011))
M_HAT = plain_material("Zylinder", (0.012, 0.012, 0.012), 0.35)
M_SKIN = plain_material("Haut", (0.55, 0.36, 0.27), 0.5)
M_HAIR = plain_material("Haar", (0.06, 0.04, 0.025), 0.6)
M_LEATHER = fur_material("Leder", (0.045, 0.028, 0.018), (0.02, 0.013, 0.009))
M_LEATHER.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42
M_BRASS = plain_material("Messing", (0.75, 0.55, 0.25), 0.25)
M_BRASS.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
M_WOOD = plain_material("Holz_dunkel", (0.04, 0.025, 0.015), 0.45)


def skin_body(name, verts, edges, radii, mat, subdiv=2, parent=rig, loc=(0, 0, 0)):
    """Glatter Körper aus einem Skelett (Skin-Modifier)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    sk = ob.modifiers.new("Skin", "SKIN")
    sk.use_smooth_shade = True
    for i, r in enumerate(radii):
        me.skin_vertices[0].data[i].radius = r if isinstance(r, tuple) else (r, r)
    me.skin_vertices[0].data[0].use_root = True
    ob.modifiers.new("Subsurf", "SUBSURF").levels = subdiv
    ob.modifiers["Subsurf"].render_levels = subdiv
    me.materials.append(mat)
    return ob


def prim(kind, name, mat, parent=rig, **kw):
    getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(**kw)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.parent = parent
    bpy.ops.object.shade_smooth()
    return o


def horse(name, x, y0, ground):
    """Pferd von hinten gesehen, Kopf in +y. Maße eines Kaltblut-Kreuzes, Widerrist etwa 1.6 m."""
    V = [(0, 0, 1.45), (0, 0.3, 1.43), (0, 0.95, 1.40), (0, 1.55, 1.33), (0, 1.75, 1.55),
         (0, 2.05, 1.80), (0, 2.30, 2.02), (0, 2.62, 1.62)]
    R = [(0.26, 0.24), (0.33, 0.33), (0.31, 0.36), (0.29, 0.36), (0.20, 0.22),
         (0.14, 0.22), (0.10, 0.12), (0.07, 0.09)]
    E = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7)]
    for sx in (-0.19, 0.19):
        b = len(V)
        V += [(sx, 0.25, 1.15), (sx * 1.05, 0.05, 0.55), (sx, 0.12, 0.06),  # Hinterbein
              (sx, 1.50, 1.05), (sx, 1.52, 0.50), (sx, 1.55, 0.06)]          # Vorderbein
        R += [0.17, 0.075, 0.065, 0.13, 0.07, 0.065]
        E += [(1, b), (b, b + 1), (b + 1, b + 2), (3, b + 3), (b + 3, b + 4), (b + 4, b + 5)]
    body = skin_body(name, V, E, R, M_FUR, loc=(x, y0, ground))
    # Schweif und Mähne
    tail = skin_body(name + "_Schweif", [(0, 0, 1.45), (0, -0.16, 1.25), (0, -0.2, 0.75)], [(0, 1), (1, 2)],
                     [0.06, 0.07, 0.11], M_MANE, loc=(x, y0, ground))
    mane = skin_body(name + "_Maehne", [(0, 1.78, 1.72), (0, 2.05, 1.98), (0, 2.27, 2.16)], [(0, 1), (1, 2)],
                     [(0.04, 0.09), (0.04, 0.08), (0.03, 0.05)], M_MANE, loc=(x, y0, ground))
    for ex in (-0.06, 0.06):
        skin_body(name + "_Ohr", [(ex, 2.27, 2.08), (ex * 1.3, 2.25, 2.24)], [(0, 1)], [0.035, 0.012], M_FUR,
                  subdiv=1, loc=(x, y0, ground))
    # Kumtgeschirr: Kragen um den Hals, Rückengurt
    prim("torus", name + "_Kumt", M_LEATHER, major_radius=0.30, minor_radius=0.06,
         location=(x, y0 + 1.72, ground + 1.45), rotation=(math.radians(70), 0, 0))
    prim("torus", name + "_Gurt", M_LEATHER, major_radius=0.38, minor_radius=0.025,
         location=(x, y0 + 1.15, ground + 1.35), rotation=(math.radians(90), 0, 0))
    return body


GROUND = -EYE  # Pflaster relativ zur Augenhöhe
if PLATZHALTER:
    horse("Pferd_links", -0.55, 2.1, GROUND)
    horse("Pferd_rechts", 0.55, 2.1, GROUND)
    prim("cylinder", "Deichsel", M_WOOD, radius=0.04, depth=3.2, location=(0, 3.2, GROUND + 1.0),
         rotation=(math.radians(86), 0, 0))

# Bocklehne direkt vor dem Fahrgast, mit Messingstange (wie im Referenzbild)
prim("cube", "Bocklehne", M_LEATHER, size=1, location=(0, 0.62, -0.62), scale=(1.45, 0.10, 0.42))
prim("cylinder", "Messingstange", M_BRASS, radius=0.016, depth=1.5, location=(0, 0.56, -0.36),
     rotation=(0, math.radians(90), 0))
prim("cube", "Bock", M_WOOD, size=1, location=(0, 1.3, -1.0), scale=(1.4, 0.9, 0.5))
prim("cube", "Spritzbrett", M_LEATHER, size=1, location=(0, 1.8, -0.95), scale=(1.3, 0.05, 0.45))

# ---------------------------------------------------------------- Fahrgastkasten (offener Landauer), sichtbar beim Umschauen in der Brille
# Rig-Ursprung = Auge des Fahrgasts, Boden bei GROUND. Sitz etwa 0.8 m unter dem Auge.
M_LACK = plain_material("Lack_Kutsche", (0.012, 0.016, 0.013), 0.22)
M_RAD = plain_material("Rad_rot", (0.16, 0.035, 0.022), 0.45)
M_EISEN = plain_material("Eisen", (0.03, 0.03, 0.03), 0.5)
M_EISEN.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8


def polster_material():
    """Ochsenblutrotes Leder mit Knopfheftung (Voronoi-Mulden) und feiner Narbung."""
    m = fur_material("Polster_Leder", (0.15, 0.040, 0.026), (0.07, 0.018, 0.012))
    nt = m.node_tree; N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.38
    tc = N.new("ShaderNodeTexCoord")
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 9.0
    vor.feature = "SMOOTH_F1"
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    ramp = N.new("ShaderNodeMath"); ramp.operation = "POWER"; ramp.inputs[1].default_value = 0.5
    L.new(vor.outputs["Distance"], ramp.inputs[0])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.01
    L.new(ramp.outputs[0], bump.inputs["Height"])
    old_n = [l_.from_socket for l_ in bsdf.inputs["Normal"].links]
    if old_n:
        L.new(old_n[0], bump.inputs["Normal"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


M_POLSTER = polster_material()


def kasten(name, mat, loc, scale, bevel=0.02):
    o = prim("cube", name, mat, size=1, location=loc, scale=scale)
    bv = o.modifiers.new("Fase", "BEVEL"); bv.width = bevel; bv.segments = 2
    return o


FLOOR = GROUND + 0.78
kasten("Kasten_Boden", M_LACK, (0, -0.05, FLOOR), (1.42, 1.35, 0.06))
for sx in (-1, 1):
    kasten("Kasten_Seite", M_LACK, (sx * 0.72, -0.12, FLOOR + 0.33), (0.05, 1.45, 0.62), 0.025)
    kasten("Armlehne", M_POLSTER, (sx * 0.70, -0.22, FLOOR + 0.66), (0.10, 0.85, 0.05), 0.02)
    prim("cylinder", "Zierleiste", M_BRASS, radius=0.008, depth=1.45, location=(sx * 0.75, -0.12, FLOOR + 0.52),
         rotation=(math.radians(90), 0, 0))
    kasten("Trittbrett", M_EISEN, (sx * 0.86, 0.32, FLOOR - 0.25), (0.22, 0.20, 0.02), 0.005)
# Spritzwand vorn: endet knapp unter der Unterkante der Video-Card, deren Bild das Geländer des Bocks zeigt
kasten("Kasten_Front", M_LACK, (0, 0.62, FLOOR + 0.425), (1.42, 0.05, 0.85), 0.025)
prim("cylinder", "Frontleiste", M_BRASS, radius=0.012, depth=1.40, location=(0, 0.60, FLOOR + 0.85),
     rotation=(0, math.radians(90), 0))
# Sitzbank mit Polster und Lehne, dahinter das gefaltete Verdeck
kasten("Sitzpolster", M_POLSTER, (0, -0.30, FLOOR + 0.30), (1.36, 0.55, 0.16), 0.05)
kasten("Sitzkasten", M_LACK, (0, -0.30, FLOOR + 0.12), (1.36, 0.55, 0.22), 0.02)
kasten("Lehne", M_POLSTER, (0, -0.62, FLOOR + 0.62), (1.36, 0.14, 0.62), 0.06)
kasten("Kasten_Rueck", M_LACK, (0, -0.78, FLOOR + 0.40), (1.42, 0.06, 0.82), 0.025)
verdeck = prim("cylinder", "Verdeck", M_LEATHER, vertices=24, radius=0.32, depth=1.48,
               location=(0, -0.95, FLOOR + 0.86), rotation=(0, math.radians(90), 0))
verdeck.scale = (0.75, 1.0, 1.0)
for sx in (-1, 1):
    prim("torus", "Verdeckbuegel", M_EISEN, major_radius=0.30, minor_radius=0.012,
         location=(sx * 0.70, -0.95, FLOOR + 0.86), rotation=(0, math.radians(90), 0))


def rad(name, x, y, r):
    """Speichenrad mit Eisenreifen; dreht sich passend zur Fahrgeschwindigkeit (Treiber über die Bildnummer)."""
    hub = bpy.data.objects.new(name, None)
    scene.collection.objects.link(hub)
    hub.parent = rig
    hub.location = (x, y, GROUND + r)
    fc = hub.driver_add("rotation_euler", 0)
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = "-frame / %g * %g / %g" % (FPS, SPEED, r)
    prim("torus", name + "_Felge", M_RAD, parent=hub, major_radius=r - 0.035, minor_radius=0.03,
         location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    prim("torus", name + "_Reifen", M_EISEN, parent=hub, major_radius=r - 0.008, minor_radius=0.014,
         location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    prim("cylinder", name + "_Nabe", M_RAD, parent=hub, radius=0.07, depth=0.16, location=(0, 0, 0),
         rotation=(0, math.radians(90), 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi
        prim("cylinder", name + "_Speiche", M_RAD, parent=hub, vertices=6, radius=0.016, depth=r - 0.08,
             location=(0, math.cos(a) * (r / 2), math.sin(a) * (r / 2)),
             rotation=(a - math.pi / 2, 0, 0))
    # Kotflügel über dem Rad
    kf = prim("cylinder", name + "_Kotfluegel", M_LACK, vertices=32, radius=r + 0.06, depth=0.16,
              location=(x, y, GROUND + r), rotation=(0, math.radians(90), 0))
    # nur der obere Bogen bleibt (lokal x < 0 zeigt nach der Drehung nach oben), ohne Deckel
    import bmesh
    b_ = bmesh.new(); b_.from_mesh(kf.data)
    bmesh.ops.delete(b_, geom=[f_ for f_ in b_.faces if len(f_.verts) > 4], context="FACES_ONLY")
    bmesh.ops.delete(b_, geom=[v for v in b_.verts if v.co.x > 0.05], context="VERTS")
    b_.to_mesh(kf.data); b_.free()
    sol = kf.modifiers.new("Dicke", "SOLIDIFY"); sol.thickness = 0.012


for sx in (-1, 1):
    rad("Rad_hinten", sx * 0.92, -0.35, 0.56)
    rad("Rad_vorn", sx * 0.85, 1.55, 0.44)

# Bock, Spritzbrett, Bocklehne: im Clip schon zu sehen, hier nur noch als Schattenwerfer
SCHATTEN_NUR = ("Bocklehne", "Messingstange", "Bock", "Spritzbrett")

if PLATZHALTER:  # Pferde und Kutscher kommen als KI-Video (konzept/pferde-kutscher-video-prompts.md)
    # Kutscher Hinnerk von hinten: Rock, Schultern, Arme zu den Zügeln, Kopf, Zylinder
    K = (-0.38, 1.25, -0.58)  # Kutscher links auf dem Bock, damit die Pferde sichtbar bleiben
    coat = skin_body("Hinnerk_Rock",
                     [(0, 0, 0), (0, 0, 0.32), (0, 0, 0.58), (0, 0.02, 0.74),
                      (-0.23, 0.0, 0.64), (-0.27, 0.22, 0.38), (-0.13, 0.42, 0.34),
                      (0.23, 0.0, 0.64), (0.27, 0.22, 0.38), (0.13, 0.42, 0.34)],
                     [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (5, 6), (2, 7), (7, 8), (8, 9)],
                     [(0.24, 0.20), (0.22, 0.17), (0.25, 0.16), (0.075, 0.075),
                      0.10, 0.075, 0.055, 0.10, 0.075, 0.055], M_COAT, loc=K)
    prim("uv_sphere", "Hinnerk_Kopf", M_SKIN, radius=0.105, location=(K[0], K[1] + 0.02, K[2] + 0.88),
         scale=(0.92, 1.0, 1.08), segments=32, ring_count=16)
    prim("uv_sphere", "Hinnerk_Haar", M_HAIR, radius=0.11, location=(K[0], K[1] + 0.0, K[2] + 0.89),
         scale=(0.95, 0.98, 1.0), segments=32, ring_count=16)
    prim("cylinder", "Hinnerk_Krempe", M_HAT, radius=0.165, depth=0.014, location=(K[0], K[1] + 0.02, K[2] + 0.975))
    prim("cone", "Hinnerk_Zylinder", M_HAT, radius1=0.10, radius2=0.108, depth=0.17,
         location=(K[0], K[1] + 0.02, K[2] + 1.06))

    # Zügel von den Händen zu den Pferdemäulern
    for hx, px_ in ((-0.13, -0.55), (0.13, 0.55)):
        cu = bpy.data.curves.new("Zuegel", "CURVE"); cu.dimensions = "3D"
        cu.bevel_depth = 0.006
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
        a = Vector((K[0] + hx, K[1] + 0.42, K[2] + 0.34)); b = Vector((px_, 2.1 + 2.6, GROUND + 1.62))
        for bp, co in zip(sp.bezier_points, (a, b)):
            bp.co = co; bp.handle_left_type = bp.handle_right_type = "AUTO"
        sp.bezier_points[0].handle_right = a + Vector((0, 0.8, -0.35))
        sp.bezier_points[1].handle_left = b + Vector((0, -0.8, -0.25))
        ob = bpy.data.objects.new("Zuegel", cu); ob.data.materials.append(M_LEATHER)
        scene.collection.objects.link(ob); ob.parent = rig

# ---------------------------------------------------------------- Kamera und Fahrt
cam_data = bpy.data.cameras.new("Fahrgast")
cam_data.type = "PANO"
if hasattr(cam_data, "panorama_type"):
    cam_data.panorama_type = "EQUIRECTANGULAR"
else:  # ältere Blender-Versionen
    cam_data.cycles.panorama_type = "EQUIRECTANGULAR"
cam = bpy.data.objects.new("Fahrgast", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.parent = rig
cam.location = (0, 0, 0)
if MITFAHRT:
    import bus_innen_2035
    bus_innen_2035.kamera(globals(), cam)
# Panorama-Kamera: Blickrichtung +y, oben +z
cam.rotation_euler = (math.radians(90), 0, 0)

# Weg abtasten
seg_len = [math.dist(a, c) for a, c in zip(PATH, PATH[1:])]
total = sum(seg_len)


def point_at(s):
    s = max(0.0, min(total - 0.01, s))
    for (a, c), L in zip(zip(PATH, PATH[1:]), seg_len):
        if s <= L:
            t = s / L
            return a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
        s -= L
    return PATH[-1]


start = opt("--start", 40.0)
for f in range(scene.frame_start, scene.frame_end + 1, max(1, FPS // 2)):
    s = start + (f - 1) / FPS * SPEED
    x, y = point_at(s)
    xa, ya = point_at(s + 6.0)
    z = terrain_z(x, y) + EYE
    rig.location = (x, y, z + (0.0 if MITFAHRT else 0.015 * math.sin(f / FPS * 2 * math.pi * 1.6)))
    rig.rotation_euler = (0, 0, math.atan2(ya - y, xa - x) - math.pi / 2)
    rig.keyframe_insert("location", frame=f)
    rig.keyframe_insert("rotation_euler", frame=f)
print(f"Fahrt: {SECONDS} s, {SPEED * SECONDS:.0f} m von {total:.0f} m Fahrlinie")

# ---------------------------------------------------------------- Kutscher und Pferde als Video-Card (KI-Video, freigestellt)
# Greenscreen-Clip (videos/kutscher_lueneburg.mp4) mit video_freistellen.py als PNG-Folge mit Alpha freigestellt.
# Die Card hängt fest an der Kutsche, in Blickrichtung etwas nach unten geneigt wie die Kamera im Clip.
VIDEO_DIR = os.path.join(HERE, "videos", "kutscher_alpha")
KUTSCHER_VIDEO = JAHR == 1890 and os.path.isdir(VIDEO_DIR) and "--ohne-video" not in argv
VIDEO_FOV = opt("--video-fov", 52.0)    # geschätzter horizontaler Bildwinkel des Clips
VIDEO_TILT = opt("--video-tilt", 9.5)   # so weit blickt die Clip-Kamera nach unten (Grad)
if KUTSCHER_VIDEO:
    frames = sorted(f for f in os.listdir(VIDEO_DIR) if f.endswith(".png"))
    CLIP_FPS = 30
    if FPS != CLIP_FPS:
        # Clip hat 30 Bilder/s; bei anderer Bildrate jedes n-te Bild über Verknüpfungen neu nummerieren,
        # damit Pferde und Kutscher in Echtzeit laufen
        step_dir = os.path.join(HERE, "videos", "kutscher_alpha_%dfps" % FPS)
        os.makedirs(step_dir, exist_ok=True)
        for f_ in os.listdir(step_dir):
            os.remove(os.path.join(step_dir, f_))
        picks = [frames[int(k * CLIP_FPS / FPS)] for k in range(int(len(frames) * FPS / CLIP_FPS))]
        for k, f_ in enumerate(picks):
            os.symlink(os.path.join(VIDEO_DIR, f_), os.path.join(step_dir, "%04d.png" % (k + 1)))
        VIDEO_DIR, frames = step_dir, ["%04d.png" % (k + 1) for k in range(len(picks))]
    vimg = bpy.data.images.load(os.path.join(VIDEO_DIR, frames[0]))
    vimg.source = "SEQUENCE"
    vimg.alpha_mode = "STRAIGHT"
    vm, vnt, vb = node_mat("Kutscher_Video")
    VN, VL = vnt.nodes, vnt.links
    for n_ in [n_ for n_ in VN if n_.type == "BSDF_PRINCIPLED"]:
        VN.remove(n_)
    vtex = VN.new("ShaderNodeTexImage"); vtex.image = vimg
    vtex.image_user.frame_duration = len(frames)
    vtex.image_user.frame_start = 1
    vtex.image_user.use_cyclic = True
    vtex.image_user.use_auto_refresh = True
    vtex.interpolation = "Cubic"
    vem = VN.new("ShaderNodeEmission"); vem.inputs["Strength"].default_value = opt("--video-hell", 1.15)
    # Farbabgleich an das Szenenlicht: etwas weniger Sättigung und Kontrast als das KI-Video, leicht warm
    vhs = VN.new("ShaderNodeHueSaturation")
    vhs.inputs["Saturation"].default_value = opt("--video-sat", 0.88)
    vbc = VN.new("ShaderNodeBrightContrast")
    vbc.inputs["Contrast"].default_value = opt("--video-kontrast", -0.06)
    vwarm = VN.new("ShaderNodeMix"); vwarm.data_type = "RGBA"; vwarm.blend_type = "MULTIPLY"
    vwarm.inputs["Factor"].default_value = 1.0
    vwarm.inputs["B"].default_value = (1.03, 1.0, 0.95, 1.0)
    VL.new(vtex.outputs["Color"], vhs.inputs["Color"])
    VL.new(vhs.outputs["Color"], vbc.inputs["Color"])
    VL.new(vbc.outputs["Color"], vwarm.inputs["A"])
    VL.new(vwarm.outputs["Result"], vem.inputs["Color"])
    vtr = VN.new("ShaderNodeBsdfTransparent")
    vmix = VN.new("ShaderNodeMixShader")
    VL.new(vtex.outputs["Alpha"], vmix.inputs["Fac"])
    VL.new(vtr.outputs["BSDF"], vmix.inputs[1]); VL.new(vem.outputs["Emission"], vmix.inputs[2])
    vout = [n_ for n_ in VN if n_.type == "OUTPUT_MATERIAL"][0]
    VL.new(vmix.outputs["Shader"], vout.inputs["Surface"])
    D = 4.0
    Wc = 2 * D * math.tan(math.radians(VIDEO_FOV) / 2)
    Hc = Wc * 9 / 16
    vme = bpy.data.meshes.new("Kutscher_Video")
    vme.from_pydata([(-Wc / 2, 0, -Hc / 2), (Wc / 2, 0, -Hc / 2), (Wc / 2, 0, Hc / 2), (-Wc / 2, 0, Hc / 2)], [], [(0, 1, 2, 3)])
    uvl = vme.uv_layers.new(name="UVMap")
    for li, uv in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uvl.data[li].uv = uv
    vme.materials.append(vm)
    vob = bpy.data.objects.new("Kutscher_Video", vme)
    scene.collection.objects.link(vob)
    vob.parent = rig
    t_ = math.radians(VIDEO_TILT)
    vob.location = (0, D * math.cos(t_), -D * math.sin(t_))
    vob.rotation_euler = (-t_, 0, 0)
    for attr_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        if hasattr(vob, attr_):
            setattr(vob, attr_, False)
    # Der Clip bringt seinen eigenen Bock samt Lehne mit: die Platzhalter nur noch als Schattenwerfer
    for nm_ in SCHATTEN_NUR:
        if nm_ in bpy.data.objects:
            o_ = bpy.data.objects[nm_]
            for attr_ in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission"):
                setattr(o_, attr_, False)
    print("Kutscher-Video:", len(frames), "Bilder, Bildwinkel", VIDEO_FOV, "Grad")

    # Schattenkörper: unsichtbare Rümpfe, Beine und Köpfe an der Stelle, wo Pferde und Kutscher im Clip stehen.
    # Sie werfen nur Schatten auf den Sand (Kamera, Spiegelung und indirektes Licht sehen sie nicht).
    def shadow_proxy(name, loc, scale, kind="sphere"):
        if kind == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=1.0, depth=1.0)
        o_ = bpy.context.active_object
        o_.name = name
        o_.scale = scale
        o_.parent = rig
        o_.location = loc
        for attr_ in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission",
                      "visible_volume_scatter"):
            setattr(o_, attr_, False)
        o_.visible_shadow = True
        return o_
    G = -EYE   # Boden im Rig-Koordinatensystem (Rig-Ursprung = Auge, +Y = Fahrtrichtung)
    for side in (-0.72, 0.78):
        shadow_proxy("Schatten_Pferd_Rumpf", (side, 4.6, G + 1.28), (0.34, 1.05, 0.36))
        shadow_proxy("Schatten_Pferd_Hals", (side, 5.75, G + 1.62), (0.16, 0.42, 0.30))
        shadow_proxy("Schatten_Pferd_Kopf", (side, 6.15, G + 1.75), (0.13, 0.30, 0.16))
        for fy in (3.85, 5.3):
            for dx in (-0.14, 0.14):
                shadow_proxy("Schatten_Pferd_Bein", (side + dx, fy, G + 0.47), (0.06, 0.06, 0.94), "cyl")
    shadow_proxy("Schatten_Kutscher", (-0.45, 1.35, G + 1.72), (0.30, 0.24, 0.48))
    shadow_proxy("Schatten_Hut", (-0.45, 1.35, G + 2.38), (0.15, 0.15, 0.17), "cyl")
    bpy.ops.object.select_all(action="DESELECT")

# ---------------------------------------------------------------- Requisiten (Poly Haven, CC0) an den Hausfronten
MODELS = os.path.join(HERE, "assets", "polyhaven", "modelle")
prop_colls = {}
if JAHR == 1890 and os.path.isdir(MODELS):
    for name in sorted(os.listdir(MODELS)):
        g = os.path.join(MODELS, name, name + ".gltf")
        if not os.path.exists(g):
            continue
        c = bpy.data.collections.new("Req_" + name)
        scene.collection.children.link(c)
        lc = bpy.context.view_layer.layer_collection.children[c.name]
        bpy.context.view_layer.active_layer_collection = lc
        bpy.ops.import_scene.gltf(filepath=g)
        scene.collection.children.unlink(c)  # nur noch als Vorlage für Instanzen
        prop_colls[name] = c
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection

GROUPS = [["wine_barrel_01"], ["wine_barrel_01", "wicker_basket_01"], ["wicker_basket_02", "wicker_basket_01"],
          ["wine_barrel_01", "wine_barrel_01"], ["wooden_crate_01", "wooden_crate_02"], ["wooden_bucket_01"],
          ["CheeseBox_01", "wooden_crate_01"], ["painted_wooden_bench"], ["wooden_stool_02", "wooden_bucket_02"],
          ["wooden_crate_02", "wicker_basket_01", "wine_barrel_01"]]
placed = 0
if prop_colls:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    s = 0.0
    while s < total:
        x, y = point_at(s)
        xa, ya = point_at(s + 1.0)
        fwd = Vector((xa - x, ya - y, 0)).normalized()
        for side in (-1, 1):
            if random.random() > 0.45:
                continue
            d = Vector((-fwd.y, fwd.x, 0)) * side
            z = terrain_z(x, y)
            o_ = Vector((x, y, z + 1.0))
            for _try in range(8):
                hit, loc, nrm, _i, hob, _m = scene.ray_cast(depsgraph, o_, d, distance=45.0)
                if not hit:
                    break
                s_h, lat_h = path_sl(loc.x, loc.y)
                if ISLAND_S[0] - 2 < s_h < ISLAND_S[1] + 2 and abs(lat_h) < ISLAND_W + 1.5:
                    o_ = loc + d * 0.3   # Insel in der Platzmitte überspringen, Requisiten nur an Hauswände
                    hit = False
                    continue
                break
            if not hit:
                continue
            base = loc + nrm * 0.7
            for k, name in enumerate(random.choice(GROUPS)):
                if name not in prop_colls:
                    continue
                e = bpy.data.objects.new("Req", None)
                e.instance_type = "COLLECTION"
                e.instance_collection = prop_colls[name]
                p = base + fwd * (k * 0.8 + random.uniform(-0.2, 0.2))
                e.location = (p.x, p.y, max(terrain_z(p.x, p.y), loc.z - 1.0 + 0.1))
                if name in ("painted_wooden_bench", "wooden_crate_01", "wooden_crate_02", "CheeseBox_01"):
                    e.rotation_euler = (0, 0, math.atan2(nrm.y, nrm.x) + math.pi / 2 + random.uniform(-0.15, 0.15))
                else:
                    e.rotation_euler = (0, 0, random.uniform(0, 2 * math.pi))
                scene.collection.objects.link(e)
                placed += 1
        s += random.uniform(6.0, 11.0)
print("Requisiten gesetzt:", placed)

# ---------------------------------------------------------------- 2035: Zukunftsbild über denselben Gebäuden
if JAHR == 2035:
    zukunft_2035.Umbau(globals()).bauen()

# ---------------------------------------------------------------- Nachbearbeitung: Morgendunst, Glanz, Objektiv
def compositor():
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    world.mist_settings.start = 15.0
    world.mist_settings.depth = 450.0
    world.mist_settings.falloff = "LINEAR"
    ng = bpy.data.node_groups.new("Nachbearbeitung", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes, ng.links
    rl = N.new("CompositorNodeRLayers")
    out = N.new("NodeGroupOutput")
    # Dunst: Richtung Ferne heller und blasser (Luftperspektive)
    haze = N.new("ShaderNodeMix"); haze.data_type = "RGBA"
    haze.inputs["B"].default_value = (0.62, 0.66, 0.72, 1.0)
    f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY"; f.inputs[1].default_value = opt("--dunst", 0.35)
    L.new(rl.outputs["Mist"], f.inputs[0])
    L.new(f.outputs[0], haze.inputs["Factor"])
    L.new(rl.outputs["Image"], haze.inputs["A"])
    img = haze.outputs["Result"]
    # Sättigung um die Helligkeit herum anheben: AgX und der Dunst machen die Farben sonst stumpf
    luma = N.new("CompositorNodeRGBToBW")
    L.new(img, luma.inputs["Image"])
    sat = N.new("ShaderNodeMix"); sat.data_type = "RGBA"; sat.clamp_factor = False
    sat.inputs["Factor"].default_value = opt("--saettigung", 1.4)
    L.new(luma.outputs[0], sat.inputs["A"])
    L.new(img, sat.inputs["B"])
    img = sat.outputs["Result"]
    gl = N.new("CompositorNodeGlare")
    try:
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Strength"].default_value = 0.25
        gl.inputs["Threshold"].default_value = 1.2
        L.new(img, gl.inputs["Image"])
        img = gl.outputs["Image"]
    except Exception as e:  # noqa: BLE001
        print("Glare nicht gesetzt:", e)
    if "--flat" in argv:
        ld = N.new("CompositorNodeLensdist")
        ld.inputs["Dispersion"].default_value = 0.008
        ld.inputs["Distortion"].default_value = -0.01
        L.new(img, ld.inputs["Image"])
        img = ld.outputs["Image"]
        em = N.new("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.95, 0.9)
        bl = N.new("CompositorNodeBlur"); bl.inputs["Size"].default_value = (300, 300)
        L.new(em.outputs["Mask"], bl.inputs["Image"])
        vg = N.new("ShaderNodeMix"); vg.data_type = "RGBA"; vg.blend_type = "MULTIPLY"
        inv = N.new("ShaderNodeMath"); inv.operation = "MULTIPLY_ADD"
        inv.inputs[1].default_value = 0.35; inv.inputs[2].default_value = 0.65
        L.new(bl.outputs["Image"], inv.inputs[0])
        vg.inputs["Factor"].default_value = 1.0
        L.new(img, vg.inputs["A"])
        cmb = N.new("CompositorNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            L.new(inv.outputs[0], cmb.inputs[k])
        L.new(cmb.outputs["Image"], vg.inputs["B"])
        img = vg.outputs["Result"]
    L.new(img, out.inputs["Image"])
    scene.render.compositor_device = "CPU"
    scene.compositing_node_group = ng


try:
    compositor()
except Exception as e:  # noqa: BLE001
    print("Nachbearbeitung übersprungen:", e)

# ---------------------------------------------------------------- Ausgabe
os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
if "--save" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "am_sande.blend"))
    print("gespeichert: am_sande.blend")
if "--flat" in argv:
    # Normale 16:9-Ansicht aus dem Fahrgastplatz, zum Vergleich mit dem Referenzbild
    cam_data.type = "PERSP"
    cam_data.sensor_fit = "HORIZONTAL"
    # mit Kutscher-Video: Bildwinkel und Neigung wie die Clip-Kamera, dann deckt die Card genau das Bild
    cam_data.angle = math.radians(opt("--fov", VIDEO_FOV if KUTSCHER_VIDEO else 75.0))
    cam.rotation_euler = (math.radians(opt("--tilt", 90.0 - VIDEO_TILT if KUTSCHER_VIDEO else 88.0)), 0,
                          math.radians(opt("--pan", 0.0)))
    scene.render.resolution_x = opt("--res", 1920)
    scene.render.resolution_y = int(scene.render.resolution_x * 9 / 16)
    scene.frame_set(opt("--frame", 1))
    if "--platzblick" in argv:   # gleicher Standpunkt für 1890 und 2035, wie auf dem Foto von heute
        cam.parent = None
        for o_ in rig.children_recursive:
            o_.hide_render = True
        x, y, _ = path_pt(opt("--blick-s", 36.0), opt("--blick-lat", -4.0))
        cam.location = (x, y, terrain_z(x, y) + opt("--blick-h", 3.0))
        cam.rotation_euler = (math.radians(opt("--tilt", 95.0)), 0,
                              math.atan2(-18.0 - y, 247.0 - x) - math.pi / 2 + math.radians(opt("--pan", 8.0)))
        cam_data.angle = math.radians(opt("--fov", 72.0))
    if MITFAHRT and "--pan" not in argv:                  # Kopf dreht sich langsam: "Sekunde:Schwenk:Neigung,..."
        for teil in opt("--blicke", "0:-4:88,3:-6:90,7:-32:90,10:-30:91,13:0:91,16:34:93,19:30:93,22:0:95,24:-4:96").split(","):
            sek, schwenk, neig = map(float, teil.split(":"))
            cam.rotation_euler = (math.radians(neig), 0, math.radians(schwenk))
            cam.keyframe_insert("rotation_euler", frame=1 + sek * FPS)
        scene.frame_set(opt("--frame", 1))
    if "--clip" in argv:         # feste Kamera, bewegter Platz: Bilder --von bis --bis nach render/clip/
        scene.render.use_persistent_data = True
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 95
        scene.render.filepath = os.path.join(HERE, "render", "clip", "c_")
        scene.frame_start, scene.frame_end = opt("--von", 1), opt("--bis", 240)
        scene.frame_step = opt("--schritt", 1)
        scene.render.use_overwrite = "--neu" in argv
        bpy.ops.render.render(animation=True)
        print("Bilder in render/clip/")
        sys.exit(0)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(HERE, "render", opt("--out", "flach") + ".png")
    bpy.ops.render.render(write_still=True)
    print("Flachbild:", scene.render.filepath)
if "--still" in argv:
    scene.frame_set(opt("--frame", scene.frame_end // 2))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(HERE, "render", "still.png")
    bpy.ops.render.render(write_still=True)
    print("Standbild:", scene.render.filepath)
if "--video" in argv:
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = os.path.join(HERE, "render", "frames", "f_")
    # Teilstücke rendern (z. B. nach einer Unterbrechung weitermachen): --von 301 --bis 600
    scene.frame_start = opt("--von", scene.frame_start)
    scene.frame_end = opt("--bis", scene.frame_end)
    scene.render.use_overwrite = "--neu" in argv   # schon fertige Bilder überspringen
    bpy.ops.render.render(animation=True)
    print("Bilder in render/frames/. MP4: ffmpeg -framerate", FPS,
          "-i render/frames/f_%04d.jpg -c:v libx264 -crf 18 -pix_fmt yuv420p render/am_sande_360.mp4")
