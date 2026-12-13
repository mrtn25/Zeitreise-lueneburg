#!/usr/bin/env python3
"""Erzeugt die Szenendateien aus lib_1800.sculta + Hauskonfigurationen und exportiert sie.

Sculta kennt kein include. Deshalb schreibt dieses Skript vollstaendige, eigenstaendige
.sculta-Dateien (Bibliothek + Haeuser) und ruft danach das native Sculta-Binary auf.
Aufruf:  python3 bauen.py            (alles)
         python3 bauen.py katalog    (nur lib_1800_katalog)
Nur die Hauskonfigurationen unten aendern, nicht die erzeugten Dateien.
"""
import subprocess, sys, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ZARGEN = dict(vg=0, sp=1, ww=1.0, wh=1.7, sl=0.8, ar=0)
BAROCK = dict(vg=1, sp=1, ww=1.0, wh=1.7, sl=0.8, ar=0, wb=1)
SCULTA = "/home/user/wrong-nebula/sculta/target/release/sculta"
LIB = open(os.path.join(HERE, "lib_1800.sculta")).read()

# Standardwerte der globalen Parameter (werden je Haus komplett neu gesetzt)
G0 = dict(h0=4.6, hs=3.0, gt=0.45, pitch=1.35, ww=0.85, wh=1.35, sl=0.85, ar=1, nb=3, zw=0,
          bv=0, kr=0.45, fw=0, ag=1, nl=2, uh=1, tm=0, wb=1, dar=2, vg=0, sp=0)

# Haustypen. mat: ('ziegel', ton) oder ('schwarz',)
TYPEN = {
 "A": dict(desc="Dielenhaus, 7-teiliger Staffelgiebel, zwei Utluchten, Beischlag (Typ Am Sande 16/44/46) [generisch]",
           w=9.0, d=22, n=3, st=7, gx=[], tr=[(0, 1.6, 0.85, 2.9)], ut=[-3.2, 3.2], bs=[0], mat=("ziegel", 0), g=dict(ar=1, nb=3)),
 "B": dict(desc="Dielenhaus mit grossem Dielentor (Segmentbogen), Utlucht und Haustuer, 6 Staffeln [generisch]",
           w=9.2, d=24, n=3, st=6, gx=[], tr=[(-2.9, 3.0, 0, 3.7), (3.6, 1.2, 0, 2.6)], ut=[0.9], bs=[], mat=("ziegel", 2), g=dict(ar=1, nb=3, dar=1)),
 "C": dict(desc="Speicher-/Brauhaus mit Dielentor, Ladeluke im Lagergeschoss, Windenbalken (Typ Am Sande 22) [generisch]",
           w=10.4, d=26, n=3, st=7, gx=[-3.9, 3.9], tr=[(0, 3.4, 0, 3.9), (0, 1.0, 5.0, 1.7)], ut=[], bs=[], mat=("ziegel", 1), g=dict(ar=0, nb=4, h0=4.9, hs=2.8)),
 "D": dict(desc="Kleines Handwerkerhaus, schmal, 2 Geschosse, 5 Staffeln [generisch]",
           w=5.2, d=16, n=2, st=5, gx=[-1.3], tr=[(1.3, 1.1, 0, 2.5)], ut=[], bs=[], mat=("ziegel", 3), g=dict(ar=0, nb=2, h0=4.0, hs=2.7, nl=1)),
 "E": dict(desc="Dielenhaus mit Fachwerk-Obergeschossen auf Knaggen, GENERISCHE Variante [U]",
           w=7.2, d=18, n=3, st=5, gx=[], tr=[(-1.6, 2.6, 0, 3.5), (1.9, 1.1, 0, 2.5)], ut=[], bs=[], mat=("ziegel", 3), g=dict(ar=0, nb=2, fw=1, hs=2.9, wb=0)),
 "F": dict(desc="Schuetting Am Sande 1 (1548): schwarze Fassade, 7 Staffeln, zwei Utluchten, Terrakotten; Masse geschaetzt",
           w=10.2, d=26, n=3, st=7, gx=[], tr=[(0, 3.4, 0, 3.9)], ut=[-3.7, 3.7], bs=[], mat=("schwarz",), g=dict(ar=1, nb=3, tm=1, bv=1, h0=4.8, hs=3.1)),
 "G": dict(desc="Am Sande 2 (1548): schwarze Fassade, 4 Geschosse, 5 Staffeln, Spitzbogenluken; Masse geschaetzt",
           w=8.6, d=24, n=4, st=5, gx=[], tr=[(-2.0, 3.0, 0, 3.8), (2.6, 1.2, 0, 2.6)], ut=[], bs=[], mat=("schwarz",), g=dict(ar=1, nb=3, tm=1, ag=3, nl=3, h0=4.4, hs=2.7, pitch=1.3)),
 "H": dict(desc="Haus mit Zwillingsfenstern und Spitzbogen, 5 Staffeln (Typ Am Sande 53, ohne Glasur) [generisch]",
           w=7.8, d=20, n=3, st=5, gx=[-2.4, 2.4], tr=[(0, 1.8, 0, 3.3)], ut=[], bs=[], mat=("ziegel", 1), g=dict(ar=1, nb=2, zw=1, dar=2, bv=1)),
 "I": dict(desc="Dielenhaus 5 Staffeln, Utlucht links, Dielentor rechts [generisch]",
           w=8.0, d=22, n=3, st=5, gx=[], tr=[(1.9, 3.0, 0, 3.7)], ut=[-2.4], bs=[], mat=("ziegel", 3), g=dict(ar=1, nb=3, dar=2)),
 "J": dict(desc="Dielenhaus 7 Staffeln, Utlucht links, Haustuer mit Beischlag rechts [generisch]",
           w=8.8, d=22, n=3, st=7, gx=[], tr=[(2.0, 1.5, 0.85, 2.8)], ut=[-2.9], bs=[2.0], mat=("ziegel", 2), g=dict(ar=1, nb=3)),
}


def fmt(v):
    if isinstance(v, float):
        return repr(round(v, 4))
    return str(v)


def lst(items):
    def f(x):
        if isinstance(x, tuple):
            return "(" + ",".join(fmt(e) for e in x) + ")"
        return fmt(x)
    return "[" + ",".join(f(i) for i in items) + "]"


def kopf(t, g):
    """Haus-Kopf: Parameter, abgeleitete Werte und Werkzeuge (siehe Kommentar in lib_1800.sculta)."""
    W, D, N, ST = float(t["w"]), float(t["d"]), t["n"], t["st"]
    h0, hs, pitch, ww, wh, sl = g["h0"], g["hs"], g["pitch"], g["ww"], g["wh"], g["sl"]
    nb, zw, fw, kr, ar = g["nb"], g["zw"], g["fw"], g["kr"], g["ar"]
    GX, TR, UT, BS = t["gx"], t["tr"], t["ut"], t["bs"]
    HT = h0 + (N - 1) * hs
    HB = h0 + (1 - fw) * (N - 1) * hs
    RHW = 0.5 * W * pitch
    SHS = RHW / ST
    NHH = min(1.3, 1.7 * SHS - 0.3)
    LP = ww + 0.14
    FWD = ww + zw * LP
    rise = {0: 0.0, 1: 0.15, 2: 0.5, 3: 0.866}[ar]
    RVV = (ww - 0.1) * rise
    EP = [(x, 1.2) for x in GX]
    UP = [(-W / 2 + W * ((j % nb) + 0.5) / nb, h0 + (j // nb) * hs + sl) for j in range(nb * (N - 1))]
    UPB = [] if fw else UP
    UPF = UP if fw else []
    ZP = (EP + UPB) if zw else []
    ZPF = UPF if zw else []
    LI = [(x - zw * LP / 2, 0.25, 1.25) for x in GX] + ([(x + LP / 2, 0.25, 1.25) for x in GX] if zw else [])
    nl_ = 1 + zw
    LI += [(-W / 2 + W * (((j // nl_) % nb) + 0.5) / nb + ((j % nl_) - zw / 2) * LP, 0.25 - kr * fw, h0 + ((j // nl_) // nb) * hs + sl + 0.05)
           for j in range(nl_ * nb * (N - 1))]
    NP = [] if (fw or g['vg']) else [((1 - 2 * (j % 2)) * (W * (1 - (j // 2 + 1) / ST) / 2 - 0.5), HT + (j // 2) * SHS + 0.15) for j in range(2 * (ST - 2))]
    o = []
    o.append("# Kopf: Hausparameter")
    o += [f"{k} = {fmt(v)}" for k, v in g.items()]
    o.append(f"W = {fmt(W)}\nD = {fmt(D)}\nN = {N}\nST = {ST}")
    o.append(f"GX = {lst(GX)}\nGX2 = {lst(GX) if zw else '[]'}\nTR = {lst(TR)}\nUT = {lst(UT)}\nBS = {lst(BS)}")
    o.append("# Kopf: abgeleitete Werte (in Python vorgerechnet, spart Sculta-Komprehensionsschritte)")
    o.append(f"HT = {fmt(HT)}\nHB = {fmt(HB)}\nRHW = {fmt(RHW)}\nSHS = {fmt(SHS)}\nNHH = {fmt(NHH)}\nFWD = {fmt(FWD)}\nLP = {fmt(LP)}\nRVV = {fmt(RVV)}")
    o.append(f"EP = {lst(EP)}\nUPB = {lst(UPB)}\nUPF = {lst(UPF)}\nZP = {lst(ZP)}\nZPF = {lst(ZPF)}\nLI = {lst(LI)}\nNP = {lst(NP)}")
    o.append("# Kopf: Werkzeuge")
    o.append(f"_wt = otool(FWD,wh,0.4,ar) | move(0,0.3,0)")
    o.append(f"_pane = otool(ww-0.1,wh-0.1,0.03,ar)")
    o.append(f"_nich = otool(0.5,NHH,0.3,2) | move(0,0.12,0)")
    o.append(f"_nichp = otool(0.46,NHH-0.04,0.07,2) | move(0,0.13,0)")
    o.append(f"_l1 = otool(0.95,1.4,0.4,ag) | move(0,0.3,0.45)\n_l2 = otool(0.8,1.1,0.4,ag) | move(0,0.3,2.15)\n_l3 = otool(0.65,0.8,0.4,ag) | move(0,0.3,3.85)")
    o.append(f"_l1h = otool(0.85,1.3,0.06,ag) | move(0,0.3,0.5)\n_l2h = otool(0.7,1.0,0.06,ag) | move(0,0.3,2.2)\n_l3h = otool(0.55,0.7,0.06,ag) | move(0,0.3,3.9)")
    ztop = h0 - 0.45 + (g["uh"] - 1) * hs
    o.append(f"_utk = extrude2d([(-1.3,0.05),(1.3,0.05),(0.85,-0.85),(-0.85,-0.85)], 0.9, {fmt(ztop)})")
    o.append("_utsock = extrude2d([(-1.34,0.05),(1.34,0.05),(0.89,-0.89),(-0.89,-0.89)], 0, 0.9)")
    o.append(f"_utslab = extrude2d([(-1.38,0.08),(1.38,0.08),(0.92,-0.92),(-0.92,-0.92)], {fmt(ztop)}, {fmt(ztop + 0.12)})")
    o.append(f"_utdach = loft([({fmt(ztop + 0.12)}, [(-1.4,0.1),(1.4,0.1),(0.95,-0.95),(-0.95,-0.95)]), ({fmt(ztop + 1.02)}, [(-0.45,-0.28),(0.45,-0.28),(0.3,-0.55),(-0.3,-0.55)])])")
    o.append(f"_dsolid = extrude2d([({fmt(-W/2+0.25)},0),({fmt(W/2-0.25)},0),(0,{fmt(RHW-0.45)})], {fmt(-(D+0.4))}, -0.35) | rot(90,0,0) | move(0,0,{fmt(HT)})")
    zl = 0.07
    o.append(f"_dfw = extrude2d([({fmt(-W/2+0.05)},{zl+0.04}),(0,{fmt(RHW+0.04)}),({fmt(W/2-0.05)},{zl+0.04}),({fmt(W/2-0.05)},{zl+0.30}),(0,{fmt(RHW+0.30)}),({fmt(-W/2+0.05)},{zl+0.30})], {fmt(-(D+0.4))}, {fmt(kr+0.4)}) | rot(90,0,0) | move(0,0,{fmt(HT)})")
    import math
    pts = [(W / 2 * u, RHW * 0.5 * (1 + math.cos(math.pi * u))) for u in [i / 16 for i in range(16, 0, -1)]]
    prof = [(-W / 2 + 0.05, -0.05), (W / 2 - 0.05, -0.05)] + [(x, z) for (x, z) in pts if x < W / 2 - 0.05 or True][1:] + [(0.0, RHW)] + [(-x, z) for (x, z) in reversed(pts)][:-1]
    o.append(f"_vg = extrude2d({lst(prof)}, 0, gt) | rot(90,0,0) | move(0,gt,HT)")
    if g["sp"]:
        o.append("_grid = union([box(0.03,0.04,wh-0.12, at=(0,-0.02,(wh-0.12)/2+0.01))] + [box(ww-0.12,0.04,0.03, at=(0,-0.02,(j+1)*(wh-0.12)/3+0.01)) for j in range(2)])")
    elif g["bv"]:
        o.append("_grid = union([box(0.012,0.03,wh-0.12-RVV, at=((j-2)*(ww-0.1)/6, -0.02, (wh-0.12-RVV)/2+0.01)) for j in range(5)] + [box(ww-0.12,0.03,0.012, at=(0,-0.02,(j+1)*(wh-0.12-RVV)/8+0.01)) for j in range(7)])")
    if fw:
        o.append("_wtf = otool(FWD,wh,0.4,ar) | move(0,0.3-kr,0)")
        o.append("_gfa = box(W, D+kr, (N-1)*hs, at=(0,(D-kr)/2,h0+(N-1)*hs/2))")
        o.append(f"_gfg = extrude2d([({fmt(-W/2+0.05)},0),({fmt(W/2-0.05)},0),(0,{fmt(RHW-0.05)})], {fmt(kr-0.25)}, kr) | rot(90,0,0) | move(0,0,{fmt(HT)})")
        o.append("_lf1 = otool(0.95,1.4,0.4,ag) | move(0,0.3-kr,0.5)")
        o.append("_lf2 = otool(0.7,1.0,0.4,ag) | move(0,0.3-kr,2.2)")
    return "\n".join(o)


def haus(hid, typ, x, y, south=False, ov=None, group=""):
    """Zeilen fuer ein Haus. x: Mitte in Strassenrichtung, y: Lage der Fassadenebene."""
    t = dict(TYPEN[typ])
    t.update(ov or {})
    g = dict(G0)
    g.update(t.get("g", {}))
    if ov and "g" in ov:
        g.update(ov["g"])
    out = [f"# ===== Haus {hid} (Typ {typ}): {t['desc']} =====", kopf(t, g)]
    tf = f"rot(0,0,180) | move({x:.3f},{-y:.3f},0)" if south else f"move({x:.3f},{y:.3f},0)"
    grp = f'group("{group}{hid}")'
    fw = g["fw"]
    wmat = "schwarz(%s)" if t["mat"][0] == "schwarz" else "ziegel(%s, " + str(t["mat"][1]) + ")"
    def line(name, expr):
        out.append(f"{hid}_{name} = {expr} | {tf} | {grp}")
    line("wand", wmat % "wand(0)")
    line("dach", "dachmat(dach(0))")
    line("gesims", "stein(gesims(0))")
    if not fw:
        line("putz", "putzmat(putz(0))")
    line("glas", "glasmat(glas(0))")
    line("holz", "holzmat(holz(0))")
    if g["bv"] or g["sp"]:
        line("blei", ("weissmat" if g["sp"] else "bleimat") + "(blei(0))")
    if g["tm"] or t["bs"]:
        line("terra", "terramat(terra(0))")
    if fw:
        line("gefach", "gefachmat(gefach(0))")
        line("fach", "fachmat(fach(0))")
    return "\n".join(out) + "\n"


def run(name, body, extra_views=("iso", "front"), size=1600, lib=True):
    path = os.path.join(HERE, name + ".sculta")
    with open(path, "w") as f:
        f.write(body if not lib else LIB + "\n" + body)
    cmd = [SCULTA, "eval", "--strict", "--critique", "--scene", "--out", name + ".glb",
           "--draw", name + ".svg", path]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    txt = r.stdout + r.stderr
    wt = len(re.findall(r"WT=ok", txt)); bad = [l for l in txt.splitlines() if ("WT=" in l and "WT=ok" not in l) or "ERR" in l]
    nm = re.findall(r"NM=(\d+)", txt)
    print(f"[{name}] rc={r.returncode} WT=ok:{wt} Fehler:{bad[:3]} NM!=0:{[n for n in nm if n != '0']} ")
    for l in txt.splitlines():
        if l.startswith("OK"):
            print("   ", l)
    for v in extra_views:
        s = size
        c2 = [SCULTA, "render", "--scene", "--view", v, "--size", str(s), "--out", f"{name}_{v}.png", path]
        subprocess.run(c2, capture_output=True, text=True, cwd=HERE)
    return txt


# --------------------------------------------------------------------------
TYPEN["K"] = dict(desc="BAROCKISIERT: Dielenhaus mit Volutengiebel, Zargen-/Sprossenfenstern, zwei Utluchten, Beischlag (Typ Am Sande 16, Giebel Mitte 18. Jh.)",
           w=9.0, d=22, n=3, st=7, gx=[], tr=[(0, 1.6, 0.85, 2.9)], ut=[-3.2, 3.2], bs=[0], mat=("ziegel", 1), g=dict(BAROCK, nb=3, dar=2))
TYPEN["L"] = dict(desc="BAROCKISIERT: Speicher-/Brauhaus mit Volutengiebel und Zargenfenstern (Typ Am Sande 22)",
           w=10.4, d=26, n=3, st=7, gx=[-3.9, 3.9], tr=[(0, 3.4, 0, 3.9), (0, 1.0, 5.0, 1.7)], ut=[], bs=[], mat=("ziegel", 2), g=dict(BAROCK, nb=4, h0=4.9, hs=2.8))


def katalog():
    """Alle Haustypen nebeneinander (je 3 m Gasse)."""
    body = "# Katalog der Haustypen A-L (Typbeschreibungen siehe README)\n"
    x = 0.0
    prev = None
    for k, t in TYPEN.items():
        w = t["w"]
        x = x + (0 if prev is None else prev / 2 + w / 2 + 3.0)
        body += haus(f"typ_{k.lower()}", k, x, 0.0, group="katalog/")
        prev = w
    return run("lib_1800_katalog", body, size=2000)


# Platzgeometrie: Fassadenebenen bei y=+-17 (Platzbreite 34 m [B: 30-40 m]), Westende x=0
YF = 17.0
GAP = 0.3
NORD = [("n01", "F", {}), ("n02", "I", dict(d=20, g=dict(ZARGEN, nb=3, dar=2))), ("n03", "E", {}), ("n04", "A", dict(g=dict(BAROCK, nb=3, dar=2))), ("n05", "D", {}),
        ("n06", "C", dict(g=dict(BAROCK, nb=4, h0=4.9, hs=2.8))), ("n07", "H", {}), ("n08", "J", dict(w=9.2)), ("n09", "B", dict(w=8.8, g=dict(ar=1, nb=3, dar=1))), ("n10", "D", dict(w=5.6, g=dict(ar=0, nb=2, h0=4.2, hs=2.8, nl=1, sp=1, ww=0.95, wh=1.6, sl=0.8)))]
SUED = [("s01", "G", {}), ("s02", "B", dict(g=dict(ZARGEN, nb=3, dar=1))), ("s03", "A", dict(w=9.4, st=6, d=24, mat=("ziegel", 2), g=dict(BAROCK, nb=3, dar=2))), ("s04", "E", dict(w=7.6, tr=[(-1.7, 2.6, 0, 3.5), (2.2, 1.1, 0, 2.5)])),
        ("s05", "C", dict(w=9.8, mat=("ziegel", 0))), ("s06", "I", dict(w=8.4, mat=("ziegel", 1), st=6)), ("s07", "D", dict(w=5.0)),
        ("s08", "J", dict(w=8.4, tr=[(1.8, 1.5, 0.85, 2.8)], bs=[1.8], mat=("ziegel", 3), st=6, g=dict(ZARGEN, nb=3, dar=2))), ("s09", "H", dict(w=7.4, mat=("ziegel", 2), g=dict(ar=1, nb=2, zw=1, dar=2, bv=0))),
        ("s10", "A", dict(w=8.6, st=5, mat=("ziegel", 1), g=dict(ar=1, nb=3, nl=1, h0=4.4)))]


def zeile(liste, south):
    x = 0.0
    body = ""
    prev = None
    breite = 0.0
    for hid, typ, ov in liste:
        w = ov.get("w", TYPEN[typ]["w"])
        x = (w / 2) if prev is None else x + prev / 2 + GAP + w / 2
        body += haus(hid, typ, x, YF, south=south, ov=ov, group="sued/" if south else "nord/")
        prev = w
    breite = x + prev / 2
    return body, breite


SAND = 'mat("sand_festgetreten", color=(0.60,0.50,0.35), roughness=1.0)'


def boden(L, south):
    # Halbe Platzflaeche bis zur Mittellinie y=0 und Hinterland hinter den Haeusern
    yc = -(0 + YF + 30) / 2 if south else (0 + YF + 30) / 2
    return (f"# Boden: festgetretener Sand/Erde (Am Sande unbefestigt [B]); Pflaster in Randstreifen nicht belegt [U]\n"
            f"boden_{'sued' if south else 'nord'} = box({L+4:.2f}, {YF+30:.2f}, 0.3, at=({L/2:.2f}, {yc:.2f}, -0.15)) | {SAND} | group(\"{'sued' if south else 'nord'}/boden\")\n")


def seiten():
    b, L1 = zeile(NORD, False)
    run("am_sande_nordseite", boden(L1, False) + b, size=2000)
    b, L2 = zeile(SUED, True)
    run("am_sande_suedseite", boden(L2, True) + b, size=2000)
    # Gesamtszene zum Pruefen (beide Seiten + Boden), Kirche folgt in st_johannis
    bn, _ = zeile(NORD, False)
    bs_, _ = zeile(SUED, True)
    L = max(L1, L2)
    body = boden(L, False) + boden(L, True) + bn + bs_
    run("am_sande_gesamt", body, size=2200)
    return L1, L2


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "alles"
    if what in ("katalog", "alles"):
        katalog()
    if what in ("seiten", "alles"):
        print(seiten())
