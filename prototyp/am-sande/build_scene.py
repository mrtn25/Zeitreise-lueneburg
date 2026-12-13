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
"""
import json, math, os, random, sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default):
    if name in argv:
        return type(default)(argv[argv.index(name) + 1])
    return default


RES = opt("--res", 4096)
SAMPLES = opt("--samples", 64)
SECONDS = opt("--seconds", 40)
FPS = opt("--fps", 30)
SPEED = 2.2           # m/s, Kutsche im Schritt
EYE = 1.9             # Augenhöhe auf der Kutschbank über dem Pflaster
KEEP_RADIUS = 170.0   # Gebäude in diesem Abstand zur Fahrlinie werden gebaut

# Fahrlinie Am Sande, lokale Meter (Ursprung 594000 / 5900780, EPSG:25832), West -> Ost
PATH = [(5.0, -66.0), (60.0, -53.0), (120.0, -31.0), (165.0, -18.0), (215.0, -14.0)]

random.seed(1890)

# ---------------------------------------------------------------- Szene leeren
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = int(SECONDS * FPS)
scene.render.resolution_x = RES
scene.render.resolution_y = RES // 2
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.0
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

    b_col, b_rgh, b_nor = pbr_set(nt, "medieval_red_brick", scaled(nt, uv, 2.0))
    p_col, p_rgh, p_nor = pbr_set(nt, "plastered_wall_02", scaled(nt, uv, 2.23))
    tint = N.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].color = (0.95, 0.78, 0.52, 1)
    tint.color_ramp.elements[1].color = (0.85, 0.84, 0.80, 1)
    L.new(rnd, tint.inputs["Fac"])
    p_tinted = N.new("ShaderNodeMix"); p_tinted.data_type = "RGBA"; p_tinted.blend_type = "MULTIPLY"
    p_tinted.inputs["Factor"].default_value = 1.0
    L.new(p_col, p_tinted.inputs["A"]); L.new(tint.outputs["Color"], p_tinted.inputs["B"])

    is_plaster = mth(nt, "GREATER_THAN", rnd, 0.78)
    wall_col = mix_rgb(nt, is_plaster, b_col, p_tinted.outputs["Result"])
    hsv = N.new("ShaderNodeHueSaturation")
    vr = N.new("ShaderNodeMapRange"); vr.inputs["To Min"].default_value = 0.8; vr.inputs["To Max"].default_value = 1.15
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
    m, nt, bsdf = node_mat("Dach")
    uv = nt.nodes.new("ShaderNodeUVMap").outputs["UV"]
    c, r, n = pbr_set(nt, "clay_roof_tiles_02", scaled(nt, uv, 2.5))
    nt.links.new(c, bsdf.inputs["Base Color"])
    nt.links.new(r, bsdf.inputs["Roughness"])
    nt.links.new(n, bsdf.inputs["Normal"])
    return m


def pavement_material():
    m, nt, bsdf = node_mat("Pflaster")
    tc = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    c, r, n = pbr_set(nt, "cobblestone_floor_08", scaled(nt, tc, 2.0))
    # großflächige Schmutz-Variation gegen Kachelmuster
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.05
    nt.links.new(tc, noise.inputs["Vector"])
    dirt = nt.nodes.new("ShaderNodeMix"); dirt.data_type = "RGBA"; dirt.blend_type = "MULTIPLY"
    dirt.inputs["Factor"].default_value = 0.35
    nt.links.new(c, dirt.inputs["A"]); nt.links.new(noise.outputs["Color"], dirt.inputs["B"])
    nt.links.new(dirt.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(r, bsdf.inputs["Roughness"])
    nt.links.new(n, bsdf.inputs["Normal"])
    return m


def plain_material(name, rgb, rough=0.6):
    m, nt, bsdf = node_mat(name)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


M_FACADE = facade_material()
M_ROOF = roof_material()
M_PAVE = pavement_material()

# ---------------------------------------------------------------- Gebäude
# Kirchen ohne Fensterraster; was es 1890 noch nicht gab, wird nicht gebaut (research/1890/faktencheck.md)
NO_WINDOWS = {"DENILD8700002yTP", "DENILD8700002A7h"}   # St. Johannis, St. Nicolai
NOT_IN_1890 = {"DENILD8700002wzU"}                       # Wasserturm (1907)
coll = bpy.data.collections.new("Gebaeude_LoD2")
scene.collection.children.link(coll)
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
    zmin = min(q[2] for q in pts)
    walls_top = [q[2] for k, p in b["s"] if k == "wall" for q in p]
    eave_h = (max(walls_top) - zmin) if walls_top else 0.0
    for kind, poly in b["s"]:
        if kind in ("closure", "ground"):
            continue
        verts = [bm.verts.new((q[0], q[1], q[2])) for q in poly]
        try:
            f = bm.faces.new(verts)
        except ValueError:
            continue
        f.material_index = 0 if kind == "wall" else 1
        f[eave_layer] = -1.0 if b["id"] in NO_WINDOWS else eave_h - 0.6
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
    ob = bpy.data.objects.new(me.name, me)
    coll.objects.link(ob)
    built += 1
print("Gebäude gebaut:", built)

# ---------------------------------------------------------------- Gelände (Pflaster)
xs = [p[0] for p in PATH]
ys = [p[1] for p in PATH]
x0, x1 = min(xs) - KEEP_RADIUS, max(xs) + KEEP_RADIUS
y0, y1 = min(ys) - KEEP_RADIUS, max(ys) + KEEP_RADIUS
step = 4.0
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
me.materials.append(M_PAVE)
for p in me.polygons:
    p.use_smooth = True
ground = bpy.data.objects.new("Pflaster", me)
scene.collection.objects.link(ground)

# ---------------------------------------------------------------- Himmel (echtes HDRI, CC0) mit Sonne
# 27.8.1890, 10 Uhr Ortszeit: Sonne etwa 40° hoch, Azimut etwa 130° (Südost)
SUN_EL, SUN_AZ = math.radians(40.0), math.radians(130.0)
world = bpy.data.worlds.new("Himmel")
scene.world = world
world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
wout = wn.nodes.new("ShaderNodeOutputWorld")
bg = wn.nodes.new("ShaderNodeBackground")
env = wn.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(HERE, "assets", "polyhaven", "himmel_4k.hdr"), check_existing=True)
# Sonne im HDRI finden (hellster Bildpunkt) und das HDRI so drehen, dass sie bei SUN_AZ steht
import numpy as np
w, h = env.image.size
px = np.empty(w * h * 4, dtype=np.float32)
env.image.pixels.foreach_get(px)
lum = px.reshape(h, w, 4)[..., :3].sum(-1)
iy, ix = np.unravel_index(int(lum.argmax()), lum.shape)
u = (ix + 0.5) / w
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
print("HDRI-Sonne bei u =", round(u, 3), "Höhe", round(90 - (iy + 0.5) / h * 180, 1), "Grad")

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
M_LEATHER = plain_material("Leder_schwarz", (0.012, 0.010, 0.009), 0.3)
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


start = 40.0
for f in range(scene.frame_start, scene.frame_end + 1, max(1, FPS // 2)):
    s = start + (f - 1) / FPS * SPEED
    x, y = point_at(s)
    xa, ya = point_at(s + 6.0)
    z = terrain_z(x, y) + EYE
    rig.location = (x, y, z + 0.015 * math.sin(f / FPS * 2 * math.pi * 1.6))
    rig.rotation_euler = (0, 0, math.atan2(ya - y, xa - x) - math.pi / 2)
    rig.keyframe_insert("location", frame=f)
    rig.keyframe_insert("rotation_euler", frame=f)
print(f"Fahrt: {SECONDS} s, {SPEED * SECONDS:.0f} m von {total:.0f} m Fahrlinie")

# ---------------------------------------------------------------- Requisiten (Poly Haven, CC0) an den Hausfronten
MODELS = os.path.join(HERE, "assets", "polyhaven", "modelle")
prop_colls = {}
if os.path.isdir(MODELS):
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
          ["wooden_lantern_01"], ["wine_barrel_01", "wine_barrel_01"], ["Lantern_01", "wicker_basket_02"]]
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
            hit, loc, nrm, *_ = scene.ray_cast(depsgraph, Vector((x, y, z + 1.0)), d, distance=45.0)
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
                e.location = (p.x, p.y, terrain_z(p.x, p.y))
                e.rotation_euler = (0, 0, random.uniform(0, 2 * math.pi))
                scene.collection.objects.link(e)
                placed += 1
        s += random.uniform(6.0, 11.0)
print("Requisiten gesetzt:", placed)

# ---------------------------------------------------------------- Ausgabe
os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
if "--save" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "am_sande.blend"))
    print("gespeichert: am_sande.blend")
if "--flat" in argv:
    # Normale 16:9-Ansicht aus dem Fahrgastplatz, zum Vergleich mit dem Referenzbild
    cam_data.type = "PERSP"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.angle = math.radians(opt("--fov", 85.0))
    cam.rotation_euler = (math.radians(86), 0, 0)
    scene.render.resolution_x = opt("--res", 1920)
    scene.render.resolution_y = int(scene.render.resolution_x * 9 / 16)
    scene.frame_set(opt("--frame", scene.frame_end // 2))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(HERE, "render", "flach.png")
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
    bpy.ops.render.render(animation=True)
    print("Bilder in render/frames/. MP4: ffmpeg -framerate", FPS,
          "-i render/frames/f_%04d.jpg -c:v libx264 -crf 18 -pix_fmt yuv420p render/am_sande_360.mp4")
