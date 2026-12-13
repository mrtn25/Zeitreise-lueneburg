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
M_WOOD = plain_material("Holz", (0.12, 0.06, 0.03), 0.55)
M_LEATHER = plain_material("Leder", (0.04, 0.025, 0.02), 0.45)
M_COAT = plain_material("Kutscherrock", (0.03, 0.03, 0.035), 0.8)
M_HORSE = plain_material("Pferd", (0.10, 0.05, 0.025), 0.5)

# ---------------------------------------------------------------- Gebäude
coll = bpy.data.collections.new("Gebaeude_LoD2")
scene.collection.children.link(coll)
built = 0
for b in data["buildings"]:
    pts = [q for _, p in b["s"] for q in p]
    cx = sum(q[0] for q in pts) / len(pts)
    cy = sum(q[1] for q in pts) / len(pts)
    if dist_to_path(cx, cy) > KEEP_RADIUS:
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
        f[eave_layer] = eave_h - 0.6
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

# ---------------------------------------------------------------- Kutsche (einfacher Platzhalter)
rig = bpy.data.objects.new("Kutsche", None)
scene.collection.objects.link(rig)


def box(name, size, loc, mat, parent=rig):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    bpy.ops.object.modifier_add(type="BEVEL")
    o.modifiers["Bevel"].width = 0.02
    o.parent = parent
    return o


# Koordinaten relativ zur Kamera (Fahrgast), +y = Fahrtrichtung, z = 0 auf Augenhöhe
box("Bock_Lehne", (1.3, 0.06, 0.45), (0, 0.9, -0.55), M_WOOD)
box("Bock_Sitz", (1.3, 0.45, 0.08), (0, 1.15, -0.65), M_LEATHER)
box("Spritzbrett", (1.2, 0.05, 0.6), (0, 1.75, -0.95), M_WOOD)
box("Seitenwand_L", (0.05, 1.6, 0.35), (-0.75, 0.3, -0.85), M_WOOD)
box("Seitenwand_R", (0.05, 1.6, 0.35), (0.75, 0.3, -0.85), M_WOOD)
# Kutscher von hinten (nur Silhouette, bis die Figur aus MPFB2 kommt)
body = box("Kutscher_Ruecken", (0.5, 0.32, 0.7), (0.15, 1.2, -0.2), M_COAT)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0.15, 1.2, 0.3))
head = bpy.context.active_object; head.name = "Kutscher_Kopf"; head.data.materials.append(M_COAT); head.parent = rig
bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.03, location=(0.15, 1.2, 0.40))
brim = bpy.context.active_object; brim.name = "Hutkrempe"; brim.data.materials.append(M_COAT); brim.parent = rig
bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.16, location=(0.15, 1.2, 0.49))
hat = bpy.context.active_object; hat.name = "Hut"; hat.data.materials.append(M_COAT); hat.parent = rig
# zwei Pferde als einfache Körper
for sx in (-0.45, 0.45):
    box("Pferd_Rumpf", (0.55, 1.6, 0.65), (sx, 3.4, -0.75), M_HORSE)
    box("Pferd_Hals", (0.3, 0.6, 0.7), (sx, 4.3, -0.35), M_HORSE)
    box("Pferd_Kopf", (0.25, 0.55, 0.28), (sx, 4.65, -0.05), M_HORSE)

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

# ---------------------------------------------------------------- Ausgabe
os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
if "--save" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "am_sande.blend"))
    print("gespeichert: am_sande.blend")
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
