"""Schneidet Gebäude aus den LoD2-Kacheln (LGLN, dl-de/by-2-0) für den Prototyp aus.

Aufruf: python3 extract_lod2.py GML_ORDNER AUSGABE.json
Ergebnis: JSON mit lokalen Koordinaten (Ursprung ORIGIN, Meter, z = Höhe über NN minus Z0).
"""
import json, sys, glob, os
import xml.etree.ElementTree as ET

NS = {"bldg": "http://www.opengis.net/citygml/building/1.0",
      "gml": "http://www.opengis.net/gml",
      "core": "http://www.opengis.net/citygml/1.0"}
ORIGIN = (594000.0, 5900780.0)   # Am Sande, UTM 32N (EPSG:25832)
BOX = (-420.0, -260.0, 420.0, 420.0)  # xmin, ymin, xmax, ymax relativ zu ORIGIN
SURF = {"WallSurface": "wall", "RoofSurface": "roof", "GroundSurface": "ground", "ClosureSurface": "closure"}

def polys(elem):
    out = []
    for pl in elem.iter("{%s}posList" % NS["gml"]):
        v = [float(t) for t in pl.text.split()]
        pts = [(v[i] - ORIGIN[0], v[i + 1] - ORIGIN[1], v[i + 2]) for i in range(0, len(v), 3)]
        if len(pts) > 3 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) >= 3:
            out.append(pts)
    return out

def main(src, dst):
    buildings = []
    for f in sorted(glob.glob(os.path.join(src, "LoD2_32_*_ni.gml"))):
        for ev, el in ET.iterparse(f, events=("end",)):
            if el.tag != "{%s}Building" % NS["bldg"]:
                continue
            # nur oberste Gebäude (BuildingPart steckt darin)
            surfaces = []
            for tag, kind in SURF.items():
                for s in el.iter("{%s}%s" % (NS["bldg"], tag)):
                    for p in polys(s):
                        surfaces.append((kind, p))
            if surfaces:
                xs = [q[0] for _, p in surfaces for q in p]
                ys = [q[1] for _, p in surfaces for q in p]
                cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
                if BOX[0] <= cx <= BOX[2] and BOX[1] <= cy <= BOX[3]:
                    gid = el.get("{%s}id" % NS["gml"])
                    addrs = []
                    for t in el.iter("{urn:oasis:names:tc:ciq:xsdschema:xAL:2.0}Thoroughfare"):
                        nm = t.find("{urn:oasis:names:tc:ciq:xsdschema:xAL:2.0}ThoroughfareName")
                        nr = t.find("{urn:oasis:names:tc:ciq:xsdschema:xAL:2.0}ThoroughfareNumber")
                        addrs.append(((nm.text if nm is not None else "") + " " + (nr.text if nr is not None else "")).strip())
                    buildings.append({"id": gid, "addr": addrs, "s": [[k, [[round(a, 2) for a in q] for q in p]] for k, p in surfaces]})
            el.clear()
    z0 = min(q[2] for b in buildings for k, p in b["s"] if k == "ground" for q in p)
    for b in buildings:
        for s in b["s"]:
            s[1] = [[q[0], q[1], round(q[2] - z0, 2)] for q in s[1]]
    json.dump({"origin_epsg25832": ORIGIN, "z0_nn": z0,
               "source": "LGLN, 3D-Gebäudemodelle LoD2, Datenlizenz Deutschland – Namensnennung – Version 2.0",
               "buildings": buildings}, open(dst, "w"), separators=(",", ":"))
    print(len(buildings), "Gebäude, z0 =", z0)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
