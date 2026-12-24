"""Export aus dem Artefakt-Typ "3D Builds" (Kommandozeile: --built DATEI.json) als GLB in Metern schreiben.

  python3 nach_glb.py alles.json am-sande-8.glb

Jeder Körper wird ein Objekt mit dem Namen aus main.asm, damit Blender das Material nach dem Namen zuordnen kann.
Braucht bpy (pip install bpy) oder Blender: blender -b -P nach_glb.py -- alles.json am-sande-8.glb
"""
import base64
import json
import os
import struct
import sys

import bpy


def zahlen(text, art):
    roh = base64.b64decode(text)
    return struct.unpack("<%d%s" % (len(roh) // 4, art), roh)


def main(quelle, ziel):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = json.load(open(quelle, encoding="utf-8"))
    for k in d["bodies"]:
        f = d["shapes"][k["shape"]]
        p, idx, m = zahlen(f["positions"], "f"), zahlen(f["indices"], "I"), k["matrix"]     # Matrix spaltenweise, mm
        punkte, nummer, ecke = [], {}, []
        for i in range(0, len(p), 3):
            q = tuple(round(sum(m[4 * s + z] * p[i + s] for s in range(3)) + m[12 + z], 2) / 1000 for z in range(3))
            if q not in nummer:              # gleiche Punkte verschmelzen, der Export trennt sie je Fläche
                nummer[q] = len(punkte)
                punkte.append(q)
            ecke.append(nummer[q])
        drei = [tuple(ecke[j] for j in idx[i:i + 3]) for i in range(0, len(idx), 3)]
        name = k["id"].split("#")[1]
        me = bpy.data.meshes.new(name)
        me.from_pydata(punkte, [], [t for t in drei if len(set(t)) == 3])
        me.validate()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(ziel), export_format="GLB", export_materials="NONE", export_texcoords=False)
    print("Objekte", len(d["bodies"]), "Dreiecke", sum(len(o.data.polygons) for o in bpy.data.objects))


arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
main(*arg[:2])
