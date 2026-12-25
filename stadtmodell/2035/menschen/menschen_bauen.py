#!/usr/bin/env python3
"""Baut die Menschen für Am Sande 2035 als GLB mit Skelett und Bewegungsschleife.

Körper, Haare, Schuhe und Kleiderschnitte stammen aus MakeHuman (CC0). Gelesen werden die Daten aus dem
npm-Paket "ara3d-data" (nur Daten, es wird kein Code daraus ausgeführt). Die Bewegungen sind selbst gerechnet
(Schrittzyklus mit Zwei-Knochen-IK), es steckt kein Motion Capture darin.

  curl -L https://registry.npmjs.org/ara3d-data/-/ara3d-data-1.4.0.tgz | tar xz      # entpackt nach ./package
  Blender -b -P menschen_bauen.py -- --daten package/assets [--nur NAME,NAME]

Einheiten Meter, z oben, Blick nach +x, Boden bei z = 0. Gehende und Radfahrende treten auf der Stelle,
ihr Tempo in m/s steht als Eigenschaft "tempo" am Skelett. Damit gleiten die Füße in der Szene nicht.
"""
import bpy, gzip, json, math, os, struct, sys, tempfile
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HIER = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name, sonst):
    return argv[argv.index(name) + 1] if name in argv else sonst


DATEN = option("--daten", os.path.join(HIER, "package", "assets"))
FPS = 30
N_KOERPER = 13380            # Eckpunkte des Körpers, danach kommen die Hilfsformen von MakeHuman


def pack(datei):
    b = gzip.decompress(open(os.path.join(DATEN, datei), "rb").read())
    n = struct.unpack("<I", b[4:8])[0]
    kopf = json.loads(b[8:8 + n])
    typ = {"Uint32Array": "<u4", "Uint16Array": "<u2", "Uint8Array": "u1", "Float32Array": "<f4"}
    a = {x["name"]: np.frombuffer(b, typ[x["type"]], x["length"], 8 + n + x["offset"]) for x in kopf["arrays"]}
    return kopf["meta"], a


BASIS, BA = pack("base.pack")
ZIELE, ZA = pack("targets.pack")
KATALOG = json.load(open(os.path.join(DATEN, "catalog.json")))


def ziel(v, name, w):
    if w <= 0:
        return
    t = ZIELE["targets"][name]
    a, n, sk = t[0], t[1], t[2]
    i = np.cumsum(ZA["idx"][a:a + n].astype(np.int64))          # Nummern und Werte liegen als Differenzen vor
    for k, c in enumerate("xyz"):
        roh = (ZA[c + "lo"][a:a + n].astype(np.uint16) | (ZA[c + "hi"][a:a + n].astype(np.uint16) << 8)).astype(np.int16)
        v[i, k] += np.cumsum(roh.astype(np.int64)).astype(np.int16) * sk * w


def koerper(g, alter, gewicht=0.0, groesse=0.0, herkunft="caucasian"):
    """MakeHuman-Makros: alter als Mischung child/young/old, gewicht und groesse von -1 bis 1."""
    v = BA["positions"].reshape(-1, 3).astype(np.float64).copy()
    gw = [("averageweight", 1 - abs(gewicht)), ("maxweight" if gewicht > 0 else "minweight", abs(gewicht))]
    for a, wa in alter.items():
        ziel(v, "macrodetails/%s-%s-%s" % (herkunft, g, a), wa)
        for w, ww in gw:
            ziel(v, "macrodetails/universal-%s-%s-averagemuscle-%s" % (g, a, w), wa * ww)
            ziel(v, "macrodetails/height/%s-%s-averagemuscle-%s-%s" % (g, a, w, "maxheight" if groesse > 0 else "minheight"),
                 wa * ww * abs(groesse))
            ziel(v, "macrodetails/proportions/%s-%s-averagemuscle-%s-idealproportions" % (g, a, w), wa * ww * 0.4)
    return v


def welt(v):
    """MakeHuman (y oben, z vorn, Dezimeter) nach Blender (z oben, x vorn, Meter)."""
    return np.asarray(v)[..., [2, 0, 1]] * 0.1


# ---------------------------------------------------------------- Materialien
TMP = tempfile.mkdtemp()


def bild(datei, px, farbe=None):
    """Textur verkleinert laden, auf Wunsch einfärben (Helligkeit bleibt, Farbton kommt von farbe)."""
    im = bpy.data.images.load(os.path.join(DATEN, "textures", datei))
    b, h = im.size
    im.scale(min(px, b), min(px, h))
    if farbe:
        p = np.array(im.pixels[:], np.float32).reshape(-1, 4)
        l = p[:, :3] @ np.array((0.3, 0.59, 0.11), np.float32)
        m = l[p[:, 3] > 0.5].mean() if (p[:, 3] > 0.5).any() else l.mean()
        p[:, :3] = np.clip((0.35 + 0.65 * (l / max(m, 0.02))[:, None] ** 0.8) * np.array(farbe, np.float32), 0, 1)
        im.pixels = p.ravel().tolist()
    im.file_format = "PNG" if datei.endswith(".png") else "JPEG"
    im.filepath_raw = os.path.join(TMP, "%s_%d.%s" % (os.path.splitext(datei)[0], len(bpy.data.images), datei[-3:]))
    im.save()
    im.pack()
    return im


def linear(c):
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]


def material(name, farbe=None, textur=None, normal=None, rau=0.8, maske=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rau
    if farbe and not textur:
        b.inputs["Base Color"].default_value = (*linear(farbe), 1)
    if textur:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = textur
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if maske:
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = normal; t.image.colorspace_settings.name = "Non-Color"
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], n.inputs["Color"]); nt.links.new(n.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- Figur aufbauen
class Figur:
    def __init__(self, name, g, alter, haut, haar, haarfarbe, kleid, oben, unten=None, schuhe="shoes03", hut=None,
                 gewicht=0.0, groesse=0.0, herkunft="caucasian", muster=False, tasse=False, tasche=None):
        self.name = name
        self.V, self.F, self.UV, self.MI, self.W, self.mats = [], [], [], [], [], []
        v = koerper(g, alter, gewicht, groesse, herkunft)
        teile = [("outfits", kleid), ("hair", haar), ("shoes", schuhe)] + ([("hats", hut)] if hut else [])
        eintraege = [(k, next(o for o in KATALOG[k] if o["id"] == i)) for k, i in teile if i]
        eintraege += [("brauen", KATALOG["eyebrows"][0 if g == "female" else 5])]
        geladen = [(k, e, *pack(e["file"])) for k, e in eintraege]
        augen = pack("proxies/eyes_low-poly.pack")
        weg = np.zeros(len(v), bool)
        for k, e, m, a in geladen:
            weg[a["deleteVerts"]] = True
        boden = v[:N_KOERPER, 1].min()
        # Körper: Flächen unter der Kleidung weglassen
        skin = next(o for o in KATALOG["skins"] if o["id"] == haut)["material"]["diffuse"]
        fv = BA["faceVerts"].reshape(-1, 4); fu = BA["faceUVs"].reshape(-1, 4)
        sicht = ~weg[fv].any(1)
        gew = self.koerpergewichte()
        self.teil(v[:N_KOERPER], [tuple(f) for f in fv[sicht]], fu[sicht].ravel(), BA["uvs"], gew[:N_KOERPER],
                  material(name + "_haut", textur=bild(skin, 1024), rau=0.55))
        self.gew = gew
        for k, e, m, a in geladen + [("augen", None, *augen)]:
            p = self.anlegen(v, m, a)
            if k == "shoes":
                boden = min(boden, p[:, 1].min())
            fl, uvi = self.flaechen(a)
            w = self.erben(a, gew)
            mt = e["material"] if e else {}
            if k == "outfits":
                p = self.weite_hose(p, v)
                nor = bild(mt["normal"], 512) if mt.get("normal") else None
                if muster:
                    tx = bild(mt["diffuse"], 512, oben)
                    self.teil(p, fl, uvi, a["uvs"], w, material(name + "_stoff", textur=tx, rau=0.9, maske=mt["alpha"] == "mask"))
                else:
                    # Oberteil und Hose: Trennung an der Hüfte, je zusammenhängendem Stoffstück
                    huefte = v[BASIS["joints"]["upperleg01.L____head"], 1].mean() + 0.6
                    st = self.stuecke(len(p), fl)
                    hoehe = {}
                    for i, q in enumerate(st):
                        hoehe.setdefault(q, []).append(p[i, 1])
                    unten_st = {q for q, h in hoehe.items() if np.mean(h) < huefte}
                    zwei = [f for f in range(len(fl)) if st[fl[f][0]] in unten_st]
                    if len(zwei) in (0, len(fl)):
                        zwei = [f for f in range(len(fl)) if p[list(fl[f]), 1].mean() < huefte]
                    zw = set(zwei)
                    self.teil(p, fl, uvi, a["uvs"], w, material(name + "_oben", farbe=oben, normal=nor, rau=0.9),
                              material(name + "_unten", farbe=unten or oben, normal=nor, rau=0.9), zw)
            elif k == "hair":
                if hut:                       # unter dem Hut nur die Haare bis zur Krempe
                    hp = self.anlegen(v, *next((m2, a2) for k2, _, m2, a2 in geladen if k2 == "hats"))
                    grenze = np.quantile(hp[:, 1], 0.25)
                    beh = [i for i, f in enumerate(fl) if p[list(f), 1].max() < grenze]
                    anf = np.concatenate(([0], np.cumsum([len(f) for f in fl])))
                    uvi = np.concatenate([uvi[anf[i]:anf[i + 1]] for i in beh]); fl = [fl[i] for i in beh]
                self.teil(p, fl, uvi, a["uvs"], w, material(name + "_haar", textur=bild(mt.get("dye") or mt["diffuse"], 512, haarfarbe), rau=0.6, maske=mt["alpha"] == "mask"))
            elif k == "brauen":
                self.teil(p, fl, uvi, a["uvs"], w, material(name + "_brauen", textur=bild(mt["diffuse"], 256, [c * 0.7 for c in haarfarbe]), maske=True))
            elif k == "augen":
                self.teil(p, fl, uvi, a["uvs"], w, material(name + "_augen", textur=bild("eyes_brown.png", 256), rau=0.1))
            elif k == "hats":
                self.teil(p, fl, uvi, a["uvs"], w, material(name + "_hut", farbe=(0.86, 0.77, 0.58), rau=0.9))
            else:
                self.teil(p, fl, uvi, a["uvs"], w, material(name + "_schuhe", farbe=(0.80, 0.77, 0.70) if schuhe == "shoes03" else (0.36, 0.25, 0.17), rau=0.6))
        self.boden = boden
        self.gelenk = {n: Vector(welt(v[i].mean(0) - (0, boden, 0))) for n, i in BASIS["joints"].items()}
        if tasse:
            self.tasse()
        if tasche:
            self.tasche(tasche)
        self.bauen()

    def koerpergewichte(self):
        o, b, w = BA["wOff"], BA["wBone"], BA["wVal"]
        g = np.zeros((len(o) - 1, len(BASIS["bones"])), np.float32)
        i = np.repeat(np.arange(len(o) - 1), np.diff(o.astype(np.int64)))
        np.add.at(g, (i, b), w)
        return g

    @staticmethod
    def anlegen(v, m, a):
        r = a["refs"].reshape(-1, 3); w = a["weights"].reshape(-1, 3); d = a["offsets"].reshape(-1, 3)
        s = [abs(v[q[0], k] - v[q[1], k]) / q[2] for k, q in enumerate(m["scale"])] if m.get("scale") else (1, 1, 1)
        return (v[r] * w[..., None]).sum(1) + d * np.array(s)

    @staticmethod
    def weite_hose(p, v):
        """Hosenbeine nach unten weiter stellen, damit die Schuhe nicht durch den Saum stoßen."""
        p = p.copy()
        for s in "LR":
            kn = v[BASIS["joints"]["foot.%s____head" % s]].mean(0); knie = v[BASIS["joints"]["lowerleg01.%s____head" % s]].mean(0)
            i = (np.sign(p[:, 0]) == np.sign(kn[0])) & (p[:, 1] < knie[1])
            t = np.clip((knie[1] - p[i, 1]) / (knie[1] - kn[1]), 0, 1.2)[:, None]
            achse = knie + (kn - knie) * t
            d = p[i] - achse; d[:, 1] = 0
            p[i] += d * 0.32 * t + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * 0.08 * t
        return p

    @staticmethod
    def erben(a, gew):
        r = a["refs"].reshape(-1, 3); w = np.clip(a["weights"].reshape(-1, 3), 0, None)
        g = (gew[r] * w[..., None]).sum(1)
        return g / np.maximum(g.sum(1, keepdims=True), 1e-6)

    @staticmethod
    def flaechen(a):
        fl, uvi, k = [], [], 0
        for n in a["faceSizes"].astype(int):
            f = [int(x) for x in a["faceVerts"][k:k + n]]; u = [int(x) for x in a["faceUVs"][k:k + n]]
            if len(f) == 4 and f[3] == f[0]:
                f, u = f[:3], u[:3]
            fl.append(tuple(f)); uvi += u; k += n
        return fl, np.array(uvi)

    @staticmethod
    def stuecke(n, fl):
        p = list(range(n))

        def w(i):
            while p[i] != i:
                p[i] = p[p[i]]; i = p[i]
            return i
        for f in fl:
            for q in f[1:]:
                p[w(q)] = w(f[0])
        return [w(i) for i in range(n)]

    def teil(self, p, fl, uvi, uvs, w, mat, mat2=None, zwei=()):
        i0 = sum(len(x) for x in self.V)
        m0 = len(self.mats)
        self.mats += [mat] + ([mat2] if mat2 else [])
        self.V.append(np.asarray(p, float)); self.W.append(w)
        self.F += [tuple(int(q) + i0 for q in f) for f in fl]
        self.MI += [m0 + (1 if k in zwei else 0) for k in range(len(fl))]
        self.UV.append(uvs.reshape(-1, 2)[uvi])

    def zusatz(self, P, F, knochen, mat):
        """Requisit in Weltkoordinaten, fest an einem Knochen."""
        n = [b["name"] for b in BASIS["bones"]].index(knochen)
        w = np.zeros((len(P), len(BASIS["bones"])), np.float32); w[:, n] = 1
        p = np.array([(q[1], q[2], q[0]) for q in P]) * 10 + (0, self.boden, 0)
        self.teil(p, F, np.zeros(sum(len(f) for f in F), int), np.zeros(2), w, mat)

    def tasse(self):
        g = self.gelenk
        mitte = (g["finger3-1.R____head"] + g["finger1-3.R____tail"]) / 2 if "finger1-3.R____tail" in g else g["finger3-1.R____head"]
        achse = (g["finger2-1.R____head"] - g["finger5-1.R____head"]).normalized()
        a = achse.orthogonal().normalized(); b = achse.cross(a)
        P = [mitte + achse * z + (a * math.cos(t) + b * math.sin(t)) * r for z, r in ((-.045, .028), (.045, .036))
             for t in [k * math.pi / 6 for k in range(12)]]
        F = [(k, (k + 1) % 12, 12 + (k + 1) % 12, 12 + k) for k in range(12)] + [tuple(range(11, -1, -1)), tuple(range(12, 24))]
        self.zusatz(P, F, "wrist.R", material(self.name + "_tasse", farbe=(0.93, 0.91, 0.86), rau=0.3))

    def tasche(self, farbe):
        """Umhängetasche an der rechten Hüfte mit Gurt über die linke Schulter."""
        h = self.gelenk["upperleg01.R____head"]; s = self.gelenk["upperarm01.L____head"]
        c = h + Vector((0.0, -0.17, 0.06)); P, F = [], []
        for x in (-.15, .15):
            for y in (-.04, .04):
                for z in (-.13, .11):
                    P.append(c + Vector((x, y * (1 if z < 0 else .5), z)))
        F += [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)]
        self.zusatz(P, F, "spine05", material(self.name + "_tasche", farbe=farbe, rau=0.9))

    def bauen(self):
        sc = bpy.context.scene
        P = welt(np.concatenate(self.V) - (0, self.boden, 0))
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(P.tolist(), [], self.F)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(self.UV).astype(np.float32).ravel())
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.MI)
        me.shade_smooth()
        ob = bpy.data.objects.new(self.name, me)
        sc.collection.objects.link(ob)
        W = np.concatenate(self.W)
        ar = bpy.data.armatures.new(self.name + "_skelett")
        self.rig = rig = bpy.data.objects.new(self.name + "_skelett", ar)
        sc.collection.objects.link(rig)
        # Gesicht und Zehen steif: Gewichte an den nächsten behaltenen Knochen weitergeben
        eltern = {b["name"]: b["parent"] for b in BASIS["bones"]}
        namen = [b["name"] for b in BASIS["bones"]]

        def behalten(n):
            return n.startswith(("root", "spine", "neck", "head", "clavicle", "shoulder", "upperarm", "lowerarm", "wrist",
                                 "pelvis", "upperleg", "lowerleg", "foot", "finger"))
        self.elter = {}
        for n in namen:
            if behalten(n):
                e = eltern[n]
                while e and not behalten(e):
                    e = eltern[e]
                self.elter[n] = e
        for j, n in enumerate(namen):
            if not behalten(n) and W[:, j].any():
                e = n
                while not behalten(e):
                    e = eltern[e]
                W[:, namen.index(e)] += W[:, j]; W[:, j] = 0
        for j, n in enumerate(namen):
            i = np.nonzero(W[:, j] > 0.004)[0]
            if n in self.elter:
                vg = ob.vertex_groups.new(name=n)
                for q in i:
                    vg.add([int(q)], float(W[q, j]), "REPLACE")
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for b in BASIS["bones"]:
            n = b["name"]
            if n in self.elter:
                e = ar.edit_bones.new(n); e.head = self.gelenk[b["head"]]; e.tail = self.gelenk[b["tail"]]
        for n, e in self.elter.items():
            if e:
                ar.edit_bones[n].parent = ar.edit_bones[e]
        bpy.ops.object.mode_set(mode="OBJECT")
        d = ob.modifiers.new("Weniger", "DECIMATE"); d.ratio = 0.5          # halbe Dreieckszahl, sonst wird die Datei zu groß
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier="Weniger")
        ob.parent = rig
        ob.modifiers.new("Skelett", "ARMATURE").object = rig
        self.kopf = {n: ar.bones[n].head_local.copy() for n in self.elter}
        self.M = {n: ar.bones[n].matrix_local.to_quaternion() for n in self.elter}
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"

    # ------------------------------------------------------------ Haltung
    def haltung(self, bild_nr, dreh, ort, ik):
        """dreh: absolute Drehungen (Figurkoordinaten) je Knochen, Rest erbt. ort: Lage des Beckens.
        ik: {(oben, unten, ende): (Zielpunkt, Polrichtung, Drehung des Endes oder None)}"""
        R, P = {}, {}
        ketten = {}
        for (o, u, e), z in ik.items():
            ketten[o] = (u, e, z)
        for n in self.reihe():
            e = self.elter[n]
            if e is None:
                P[n] = Vector(ort)
            else:
                P[n] = P[e] + R[e] @ (self.kopf[n] - self.kopf[e])
            if n in ketten:
                u, en, (zp, pol, ed) = ketten[n]
                a = self.kopf[u] - self.kopf[n]; b = self.kopf[en] - self.kopf[u]
                la, lb = a.length, b.length
                d = Vector(zp) - P[n]
                L = min(d.length, (la + lb) * 0.998); d.normalize()
                ca = max(-1, min(1, (la * la + L * L - lb * lb) / (2 * la * L)))
                quer = (Vector(pol) - d * Vector(pol).dot(d)).normalized()
                knie = d * ca * la + quer * math.sqrt(max(0, 1 - ca * ca)) * la
                Re = R[e]
                R[n] = (Re @ a).rotation_difference(knie) @ Re
                R[u] = (R[n] @ b).rotation_difference(d * L - knie) @ R[n]
                if ed is not None:
                    R[en] = ed
            elif n in dreh and n not in R:
                R[n] = dreh[n]
            elif n not in R:
                R[n] = R[e].copy() if e else Quaternion()
        for n in self.reihe():
            e = self.elter[n]
            q = (R[e].inverted() @ R[n]) if e else R[n]
            pb = self.rig.pose.bones[n]
            pb.rotation_quaternion = self.M[n].inverted() @ q @ self.M[n]
            pb.keyframe_insert("rotation_quaternion", frame=bild_nr)
            if e is None:
                pb.location = self.M[n].inverted() @ (Vector(ort) - self.kopf[n])
                pb.keyframe_insert("location", frame=bild_nr)
        return P, R

    def reihe(self):
        if not hasattr(self, "_reihe"):
            r = []
            while len(r) < len(self.elter):
                r += [n for n, e in self.elter.items() if n not in r and (e is None or e in r)]
            self._reihe = r
        return self._reihe

    def finger(self, dreh_grad=22):
        """Finger locker gekrümmt: fester Zusatz auf die geerbte Drehung, nach dem Setzen der Haltung."""
        for s in "LR":
            for f in range(2, 6):
                for g in range(1, 4):
                    n = "finger%d-%d.%s" % (f, g, s)
                    if n in self.kopf:
                        achse = (self.kopf["finger2-1." + s] - self.kopf["finger5-1." + s]).normalized()
                        q = Quaternion(achse, math.radians(dreh_grad) * (1 if s == "L" else -1))
                        pb = self.rig.pose.bones[n]
                        pb.rotation_quaternion = self.M[n].inverted() @ q @ self.M[n]
                        for fr in (1, self.ende):
                            pb.keyframe_insert("rotation_quaternion", frame=fr)

    BEIN = {s: ("upperleg01." + s, "lowerleg01." + s, "foot." + s) for s in "LR"}
    ARM = {s: ("upperarm01." + s, "lowerarm01." + s, "wrist." + s) for s in "LR"}

    def haengend(self, s, schwung=0.0, beuge=0.25, ab=0.10):
        """Handziel für einen hängenden Arm, relativ zur Schulter."""
        sg = 1 if s == "L" else -1
        l = (self.kopf["wrist." + s] - self.kopf["upperarm01." + s]).length * (1 - 0.12 * beuge)
        return Vector((math.sin(schwung) * l, sg * ab * l, -math.cos(schwung) * l))

    def gehen(self, tempo=1.25, takt=1.04, schwung=0.38, kopf=0.0, haltung=0.05):
        k = self.kopf
        lb = (k["lowerleg01.L"] - k["upperleg01.L"]).length + (k["foot.L"] - k["lowerleg01.L"]).length
        takt = takt * math.sqrt(lb / 0.82); tempo = tempo * math.sqrt(lb / 0.82)
        n = 16; self.ende = 1 + round(takt * FPS)
        L = tempo * takt; kn = k["foot.L"].z; fuss = 0.62 * 0.25 * lb / 0.82
        huefte = k["upperleg01.L"]; dz = k["root"].z - huefte.z

        def schritt(p):
            p %= 1
            if p < 0.6:
                x = 0.3 * L - p * L
                pit = -0.35 * (1 - p / 0.1) if p < 0.1 else (0.0 if p < 0.36 else 0.95 * ((p - 0.36) / 0.24) ** 1.6)
                z = 0
            else:
                q = (p - 0.6) / 0.4
                x = -0.3 * L + 0.6 * L * (q - math.sin(2 * math.pi * q) / (2 * math.pi) * 0.8)
                pit = 0.95 * (1 - q) ** 1.4 - 0.35 * q ** 2
                z = 0.05 * math.sin(math.pi * q)
            if pit > 0:
                x += fuss * (1 - math.cos(pit)); z += fuss * math.sin(pit)
            else:
                z += 0.05 * math.sin(-pit)
            return x, z, pit
        # Beckenhöhe: so hoch, wie die stehenden Beine reichen, über den Schritt geglättet
        def reicht(p):
            h = [math.sqrt((lb * 0.996) ** 2 - x * x) + kn + z for x, z, _ in (schritt(q) for q in (p, p + 0.5) if q % 1 < 0.6)]
            return min(h + [k["upperleg01.L"].z]) + dz
        roh = [reicht(i / 48) for i in range(48)]
        hoehe = [sum(roh[(i + q) % 48] for q in range(-5, 6)) / 11 - 0.008 for i in range(48)]
        for j in range(n + 1):
            p = j / n; fr = 1 + p * (self.ende - 1)
            g = 2 * math.pi * p
            becken = Quaternion((0, 0, 1), 0.09 * math.cos(g))
            brust = Quaternion((0, 0, 1), -0.10 * math.cos(g)) @ Quaternion((0, 1, 0), haltung)
            kopfq = Quaternion((0, 0, 1), kopf) @ Quaternion((0, 1, 0), haltung * 0.4)
            ort = Vector((0, 0.018 * math.sin(g), hoehe[(j * 3) % 48]))
            ik = {}
            for s, ph in (("L", 0.0), ("R", 0.5)):
                x, z, pit = schritt(p + ph)
                y = k["foot." + s].y * 0.62
                ik[self.BEIN[s]] = (Vector((x, y, kn + z)), (1, (0.06 if s == "L" else -0.06), 0), Quaternion((0, 1, 0), pit))
                a = -schwung * math.cos(g + 2 * math.pi * ph) + 0.05
                P0 = self.schulter(ort, becken, brust, s)
                ik[self.ARM[s]] = (P0 + self.haengend(s, a, 0.4 + 0.6 * max(0, a)), (-1, (0.3 if s == "L" else -0.3), 0), None)
            self.haltung(fr, {"root": becken, "spine03": brust, "neck01": kopfq}, ort, ik)
        self.finger()
        self.rig["tempo"] = tempo

    def schulter(self, ort, becken, brust, s):
        k = self.kopf
        return Vector(ort) + becken @ (k["spine03"] - k["root"]) + brust @ (k["upperarm01." + s] - k["spine03"])

    def ruhe(self, ort, becken, brust, beine, haende, kopf=(0.0, 0.0), blick=0.25, dauer=5.0, geste=None, atmen=0.012):
        """Stehen, Sitzen, Liegen: Atem, Kopfwenden, auf Wunsch eine bewegte Hand."""
        self.ende = 1 + round(dauer * FPS)
        n = 10
        for j in range(n + 1):
            g = 2 * math.pi * j / n; fr = 1 + j / n * (self.ende - 1)
            br = brust @ Quaternion((0, 1, 0), atmen * math.sin(2 * g))
            kq = Quaternion((0, 0, 1), kopf[0] + blick * math.sin(g)) @ Quaternion((0, 1, 0), kopf[1] + 0.05 * math.sin(2 * g))
            ik = {}
            for s in "LR":
                ik[self.BEIN[s]] = beine[s]
                z, pol = haende[s][:2]
                if z == "hängt":
                    z = self.schulter(ort, becken, br, s) + self.haengend(s, 0.06)
                z = Vector(z)
                if geste and geste[0] == s:
                    z = z + Vector(geste[1]) * math.sin(2 * g + 0.6)
                ik[self.ARM[s]] = (z, pol, haende[s][2] if len(haende[s]) > 2 else None)
            self.haltung(fr, {"root": becken, "spine03": br, "neck01": kq}, ort, ik)
        self.finger()
        self.rig["tempo"] = 0.0

    def stehen(self, kopf=(0.0, 0.0), arme=None, **kw):
        k = self.kopf; e = Quaternion()
        beine = {s: (Vector((0.03 if s == "L" else -0.05, k["foot." + s].y * 0.8, k["foot." + s].z)), (1, 0.15 if s == "L" else -0.15, 0),
                     Quaternion((0, 0, 1), 0.2 if s == "L" else -0.2)) for s in "LR"}
        haende = {s: ("hängt", (-1, 0.3 if s == "L" else -0.3, 0)) for s in "LR"}
        for s, (dx, dy, dz) in (arme or {}).items():
            haende[s] = (self.schulter((0, 0, k["root"].z), e, e, s) + Vector((dx, dy, dz)), (-0.5, 0.5 if s == "L" else -0.5, -1))
        self.ruhe(Vector((0, 0.012, k["root"].z - 0.012)), e, e, beine, haende, kopf, **kw)

    def sitzen(self, sitz=0.47, arme="tisch", kopf=(0.0, 0.0), lehne=-0.08, **kw):
        k = self.kopf
        ort = Vector((0, 0, sitz + 0.075 + k["root"].z - k["upperleg01.L"].z))
        becken = Quaternion((0, 1, 0), lehne - 0.05); brust = Quaternion((0, 1, 0), 0.12 if arme == "tisch" else lehne)
        ob = (k["lowerleg01.L"] - k["upperleg01.L"]).length; un = (k["foot.L"] - k["lowerleg01.L"]).length
        fz = max(k["foot.L"].z, sitz + 0.06 - un)            # Kinder: Füße baumeln
        beine = {s: (Vector((ob * 0.93 + (0.05 if s == "L" else -0.04), sg * 0.13, fz)), (1, sg * 0.2, 1), Quaternion((0, 0, 1), sg * 0.12))
                 for s, sg in (("L", 1), ("R", -1))}
        tz = 0.79
        A = {"tisch": ((0.42, 0.10, tz), (0.40, -0.12, tz)), "tasse": ((0.40, 0.12, tz), (0.30, -0.10, sitz + 0.56)),
             "reden": ((0.40, 0.12, tz), (0.42, -0.24, sitz + 0.50)), "schoss": ((0.30, 0.08, sitz + 0.17), (0.30, -0.08, sitz + 0.17))}[arme]
        haende = {s: (Vector(A[i]), (-0.6, sg * 0.7, -1)) for i, (s, sg) in enumerate((("L", 1), ("R", -1)))}
        self.ruhe(ort, becken, brust, beine, haende, kopf, geste=("R", (0.04, 0.03, 0.05)) if arme == "reden" else None, **kw)

    def liegen(self, **kw):
        """Halb liegend im Liegestuhl (Vorlage Z_Liege: Lehne nach -x aus Sicht der Figur)."""
        k = self.kopf
        q = Quaternion((0, 1, 0), -0.72)
        ort = Vector((-0.17, 0, 0.45))
        beine = {s: (Vector((0.64 + (0.08 if s == "L" else 0), sg * 0.12, 0.53)), (0.4, sg * 0.15, 1), Quaternion((0, 1, 0), -0.15)) for s, sg in (("L", 1), ("R", -1))}
        haende = {"L": (Vector((0.02, 0.10, 0.66)), (-0.4, 1, -0.4)), "R": (Vector((0.05, -0.06, 0.66)), (-0.4, -1, -0.4))}
        self.ruhe(ort, q, Quaternion((0, 1, 0), -0.68), beine, haende, (0.0, -0.32), blick=0.3, **kw)

    def radeln(self, tempo=3.6, farbe=(0.20, 0.27, 0.42)):
        k = self.kopf
        ob = (k["lowerleg01.L"] - k["upperleg01.L"]).length; un = (k["foot.L"] - k["lowerleg01.L"]).length
        tl = Vector((0, 0, 0.29)); r = 0.165
        sattel = Vector((-0.24, 0, tl.z - r + (ob + un) * 0.955))
        ort = sattel + Vector((0, 0, k["root"].z - k["upperleg01.L"].z + 0.02))
        self.ende = 1 + round(1.0 * FPS); n = 12
        for j in range(n + 1):
            g = 2 * math.pi * j / n
            br = Quaternion((0, 1, 0), 0.30)
            ik = {}
            for s, sg, ph in (("L", 1, 0), ("R", -1, math.pi)):
                w = g + ph; pit = 0.22 + 0.18 * math.sin(w)
                ped = tl + Vector((r * math.sin(w), 0, r * math.cos(w)))
                ik[self.BEIN[s]] = (ped + Vector((-0.11, sg * 0.10, 0.10)), (1, sg * 0.05, 0.3), Quaternion((0, 1, 0), pit))
                ik[self.ARM[s]] = (Vector((0.36, sg * 0.25, 1.06)), (-0.5, sg * 1, -0.6), None)
            self.haltung(1 + j / n * (self.ende - 1), {"root": Quaternion((0, 1, 0), 0.12), "spine03": br, "neck01": Quaternion((0, 1, 0), 0.05)}, ort, ik)
        self.finger(45)
        self.rig["tempo"] = tempo
        self.rad(sattel, farbe)

    def rad(self, sattel, farbe):
        """Stadtrad mit Korb, steht fest unter der Figur."""
        V, F, MI = [], [], []

        def rohr(P, r, m, zu=False, seg=8):
            i0, n = len(V), len(P)
            for a, p in enumerate(P):
                t = (Vector(P[(a + 1) % n if zu else min(a + 1, n - 1)]) - Vector(P[a - 1 if zu or a else 0])).normalized()
                u = t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))).normalized(); w = t.cross(u)
                V.extend(Vector(p) + (u * math.cos(2 * math.pi * q / seg) + w * math.sin(2 * math.pi * q / seg)) * r for q in range(seg))
            for a in range(n if zu else n - 1):
                b = (a + 1) % n
                for q in range(seg):
                    F.append((i0 + a * seg + q, i0 + a * seg + (q + 1) % seg, i0 + b * seg + (q + 1) % seg, i0 + b * seg + q)); MI.append(m)
        rr = 0.34
        for x in (-0.50, 0.60):
            rohr([(x + rr * math.cos(t), 0, rr + rr * math.sin(t)) for t in [k * math.pi / 18 for k in range(36)]], 0.018, 1, True)
            for k in range(9):
                t = k * math.pi / 9
                rohr([(x - .33 * math.cos(t), 0, rr - .33 * math.sin(t)), (x + .33 * math.cos(t), 0, rr + .33 * math.sin(t))], 0.0018, 2, seg=4)
            rohr([(x + (rr + .035) * math.cos(t), 0, rr + (rr + .035) * math.sin(t)) for t in [math.radians(20 + 14 * k) for k in range(11)]], 0.014, 0)
        so = Vector(sattel) - Vector((0, 0, 0.04)); tl = (0, 0, .29); st = (0.40, 0, 0.86)
        rohr([tl, so], .017, 0); rohr([tl, (.36, 0, .70)], .02, 0); rohr([(-.08, 0, .55), st], .018, 0)
        for y in (-.05, .05):
            rohr([tl, (-.5, y, rr)], .010, 0); rohr([(-.14, 0, .70), (-.5, y, rr)], .009, 0); rohr([(.43, y * .6, .74), (.6, y, rr)], .012, 0)
        rohr([(.36, 0, .70), (.33, 0, 1.06)], .015, 2)
        rohr([(.28, -.29, 1.02), (.36, -.16, 1.06), (.36, .16, 1.06), (.28, .29, 1.02)], .012, 2)
        rohr([so + Vector((-.13, 0, .03)), so + Vector((-.02, 0, .035)), so + Vector((.13, 0, .03))], .045, 1)
        for z in (.80, .92, 1.04):
            rohr([(.50, -.17, z), (.78, -.17, z), (.78, .17, z), (.50, .17, z)], .011, 3, True)
        for k in range(12):
            t = k / 12 * 4; q = [(.50, -.17), (.78, -.17), (.78, .17), (.50, .17), (.50, -.17)]; a, b = q[int(t)], q[int(t) + 1]; f = t % 1
            x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            rohr([(x, y, .80), (x, y, 1.04)], .008, 3)
        me = bpy.data.meshes.new(self.name + "_rad"); me.from_pydata([tuple(v) for v in V], [], F)
        for m in (material(self.name + "_rahmen", farbe, rau=0.35), material(self.name + "_gummi", (0.07, 0.07, 0.07), rau=0.8),
                  material(self.name + "_metall", (0.7, 0.7, 0.7), rau=0.3), material(self.name + "_korb", (0.60, 0.44, 0.27), rau=0.8)):
            me.materials.append(m)
        me.polygons.foreach_set("material_index", MI); me.shade_smooth()
        o = bpy.data.objects.new(self.name + "_rad", me); bpy.context.scene.collection.objects.link(o); o.parent = self.rig


# ---------------------------------------------------------------- Besetzung (figuren/2035/passanten-saline-und-sande.md)
HAFER, SAND, INDIGO, ROST, SENF = (0.85, 0.79, 0.67), (0.76, 0.67, 0.52), (0.19, 0.25, 0.42), (0.62, 0.32, 0.20), (0.80, 0.61, 0.22)
HEIDE, ROSA, CREME, ZIEGEL, ANTHRAZIT, BRAUN = (0.52, 0.39, 0.58), (0.78, 0.58, 0.57), (0.92, 0.89, 0.81), (0.66, 0.28, 0.20), (0.24, 0.25, 0.27), (0.33, 0.24, 0.17)
BLOND, DUNKEL, ROT, GRAU, SCHWARZ = (0.62, 0.47, 0.28), (0.20, 0.13, 0.09), (0.45, 0.20, 0.10), (0.66, 0.65, 0.63), (0.07, 0.06, 0.06)
JUNG, MITTE, ALT, KIND = {"young": 1.0}, {"young": 0.62, "old": 0.38}, {"young": 0.18, "old": 0.82}, {"child": 0.9, "young": 0.1}
REIFER = {"child": 0.62, "young": 0.38}

BESETZUNG = {
    "spaziergaengerin": (dict(g="female", alter=JUNG, haut="young_caucasian_female", haar="ponytail01", haarfarbe=BLOND, kleid="female_casualsuit01", oben=CREME, unten=INDIGO, tasche=SENF), lambda f: f.gehen(1.25)),
    "spaziergaenger": (dict(g="male", alter=MITTE, haut="middleage_caucasian_male", haar="short04", haarfarbe=DUNKEL, kleid="male_casualsuit03", oben=ROST, unten=SAND, schuhe="shoes02", groesse=0.05), lambda f: f.gehen(1.2, kopf=0.35)),
    "passantin": (dict(g="female", alter=MITTE, haut="middleage_caucasian_female", haar="bob02", haarfarbe=ROT, kleid="toigo_dress_with_tiered_skirt", oben=HEIDE, muster=True, schuhe="shoes01"), lambda f: f.gehen(1.15)),
    "passant": (dict(g="male", alter=JUNG, haut="young_african_male", haar="afro01", haarfarbe=SCHWARZ, herkunft="african", kleid="male_casualsuit04", oben=SENF, unten=ANTHRAZIT, groesse=0.08), lambda f: f.gehen(1.4)),
    "aelterer_herr": (dict(g="male", alter=ALT, haut="old_caucasian_male", haar="short02", haarfarbe=GRAU, kleid="male_casualsuit05", oben=HAFER, unten=BRAUN, schuhe="shoes02", hut="fedora01", groesse=0.02), lambda f: f.stehen(kopf=(0.1, -0.12), arme={"R": (0.50, -0.06, 0.12)}, blick=0.12)),
    "enkelin": (dict(g="female", alter=KIND, haut="young_caucasian_female", haar="braid01", haarfarbe=BLOND, kleid="female_casualsuit01", oben=ZIEGEL, unten=HAFER), lambda f: f.stehen(kopf=(0.0, -0.25), blick=0.2)),
    "mutter": (dict(g="female", alter=JUNG, haut="young_asian_female", haar="long01", haarfarbe=SCHWARZ, herkunft="asian", kleid="aethelraed_flapper_dress", oben=ROSA, muster=True, schuhe="shoes01", groesse=0.12), lambda f: f.gehen(1.0, schwung=0.25)),
    "kind": (dict(g="male", alter=KIND, haut="young_asian_male", haar="short01", haarfarbe=SCHWARZ, herkunft="asian", kleid="male_casualsuit04", oben=SENF, unten=INDIGO), lambda f: f.gehen(1.25, takt=1.0, schwung=0.5)),
    "gast_1": (dict(g="male", alter=MITTE, haut="middleage_caucasian_male", haar="short01", haarfarbe=GRAU, kleid="male_casualsuit03", oben=INDIGO, unten=SAND, schuhe="shoes02", tasse=True), lambda f: f.sitzen(arme="tasse", kopf=(0.3, 0.0))),
    "gast_2": (dict(g="female", alter=JUNG, haut="young_caucasian_female2", haar="bob01", haarfarbe=DUNKEL, kleid="female_casualsuit01", oben=HEIDE, unten=CREME), lambda f: f.sitzen(arme="reden", kopf=(-0.3, 0.0))),
    "gast_3": (dict(g="female", alter=ALT, haut="old_caucasian_female", haar="short03", haarfarbe=GRAU, kleid="female_elegantsuit01", oben=CREME, unten=ANTHRAZIT, schuhe="shoes01", tasse=True), lambda f: f.sitzen(arme="tasse", kopf=(0.1, 0.05))),
    "gast_4": (dict(g="male", alter=JUNG, haut="young_african_male", haar="short04", haarfarbe=SCHWARZ, herkunft="african", kleid="male_casualsuit02", oben=HAFER, unten=INDIGO, groesse=0.05), lambda f: f.sitzen(arme="tisch", kopf=(-0.2, 0.05))),
    "liegend_1": (dict(g="male", alter=MITTE, haut="middleage_caucasian_male", haar="short02", haarfarbe=DUNKEL, kleid="male_casualsuit04", oben=HAFER, unten=SAND, hut="fedora01", gewicht=0.3), lambda f: f.liegen()),
    "liegend_2": (dict(g="male", alter=JUNG, haut="young_caucasian_male", haar="short04", haarfarbe=BLOND, kleid="male_casualsuit06", oben=INDIGO, unten=HAFER), lambda f: f.liegen(dauer=6.0)),
    "gespraech_1": (dict(g="female", alter=MITTE, haut="middleage_african_female", haar="rehmanpolanski_hair_bun_brown", haarfarbe=SCHWARZ, herkunft="african", kleid="female_casualsuit01", oben=SENF, unten=ANTHRAZIT, tasche=ROST), lambda f: f.stehen(arme={"R": (0.30, -0.02, -0.18)}, geste=("R", (0.05, 0.04, 0.06)), blick=0.15)),
    "gespraech_2": (dict(g="male", alter=JUNG, haut="young_caucasian_male2", haar="short01", haarfarbe=ROT, kleid="male_casualsuit03", oben=CREME, unten=INDIGO, groesse=0.08), lambda f: f.stehen(blick=0.15, dauer=6.0)),
    "gaertner": (dict(g="male", alter=ALT, haut="old_caucasian_male", haar="short02", haarfarbe=GRAU, kleid="male_worksuit01", oben=INDIGO, unten=INDIGO, schuhe="shoes02", hut="fedora01", gewicht=0.2), lambda f: f.stehen(kopf=(0.0, 0.45), arme={"L": (0.38, 0.0, -0.32), "R": (0.40, 0.02, -0.34)}, geste=("R", (0.05, 0.05, 0.03)), blick=0.1)),
    "radfahrerin": (dict(g="female", alter=JUNG, haut="young_caucasian_female", haar="ponytail01", haarfarbe=DUNKEL, kleid="female_casualsuit01", oben=ROSA, unten=INDIGO), lambda f: f.radeln(3.8, (0.62, 0.24, 0.17))),
    "radfahrer": (dict(g="male", alter=MITTE, haut="middleage_caucasian_male", haar="short04", haarfarbe=GRAU, kleid="male_casualsuit04", oben=ZIEGEL, unten=HAFER), lambda f: f.radeln(4.2, (0.20, 0.27, 0.42))),
}

if __name__ == "__main__":
    nur = option("--nur", "")
    for name, (person, tun) in BESETZUNG.items():
        if nur and name not in nur.split(","):
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps = FPS
        f = Figur(name, **person)
        tun(f)
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, f.ende
        z = os.path.join(option("--ziel", HIER), name + ".glb")
        bpy.ops.export_scene.gltf(filepath=z, export_format="GLB", export_extras=True, export_yup=True, export_animations=True,
                                  export_frame_range=False, export_image_format="AUTO", export_jpeg_quality=80,
                                  export_optimize_animation_size=True, export_def_bones=False)
        print("FERTIG", name, "%.0f kB" % (os.path.getsize(z) / 1024), "Höhe %.2f m" % max(f.gelenk["head____tail"]), "Tempo %.2f" % f.rig["tempo"])
