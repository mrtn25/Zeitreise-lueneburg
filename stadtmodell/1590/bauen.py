#!/usr/bin/env python3
"""Erzeugt die Szenendateien aus lib_1590.sculta + Hauskonfigurationen und exportiert sie.

Sculta kennt kein include. Deshalb schreibt dieses Skript vollstaendige, eigenstaendige
.sculta-Dateien (Bibliothek + Haeuser) und ruft danach das native Sculta-Binary auf.
Aufruf:  python3 bauen.py            (alles)
         python3 bauen.py katalog    (nur lib_1590_katalog)
Nur die Hauskonfigurationen unten aendern, nicht die erzeugten Dateien.
"""
import subprocess, sys, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SCULTA = "/home/user/wrong-nebula/sculta/target/release/sculta"
LIB = open(os.path.join(HERE, "lib_1590.sculta")).read()

# Standardwerte der globalen Parameter (werden je Haus komplett neu gesetzt)
G0 = dict(h0=4.6, hs=3.0, gt=0.45, pitch=1.35, ww=0.85, wh=1.35, sl=0.85, ar=1, nb=3, zw=0,
          bv=0, kr=0.45, fw=0, ag=1, nl=2, uh=1, tm=0, wb=1, dar=2)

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
           w=7.8, d=20, n=3, st=5, gx=[-2.4, 2.4], tr=[(0, 1.8, 0, 3.3)], ut=[], bs=[], mat=("ziegel", 1), g=dict(ar=3, nb=2, zw=1, dar=3, bv=1)),
 "I": dict(desc="Dielenhaus 5 Staffeln, Utlucht links, Dielentor rechts [generisch]",
           w=8.0, d=22, n=3, st=5, gx=[], tr=[(1.9, 3.0, 0, 3.7)], ut=[-2.4], bs=[], mat=("ziegel", 3), g=dict(ar=1, nb=3, dar=2)),
 "J": dict(desc="Dielenhaus 7 Staffeln, Utlucht links, Haustuer mit Beischlag rechts [generisch]",
           w=8.8, d=22, n=3, st=7, gx=[], tr=[(2.0, 1.5, 0.85, 2.8)], ut=[-2.9], bs=[2.0], mat=("ziegel", 2), g=dict(ar=1, nb=3)),
}


def fmt(v):
    return repr(v) if isinstance(v, float) else str(v)


def lst(items):
    def f(x):
        if isinstance(x, tuple):
            return "(" + ",".join(fmt(e) for e in x) + ")"
        return fmt(x)
    return "[" + ",".join(f(i) for i in items) + "]"


def haus(hid, typ, x, y, south=False, ov=None, group=""):
    """Zeilen fuer ein Haus. x: Mitte in Strassenrichtung, y: Lage der Fassadenebene."""
    t = dict(TYPEN[typ])
    t.update(ov or {})
    g = dict(G0)
    g.update(t.get("g", {}))
    if ov and "g" in ov:
        g.update(ov["g"])
    out = [f"# --- Haus {hid} (Typ {typ}): {t['desc']} ---"]
    out += [f"{k} = {fmt(v)}" for k, v in g.items()]
    out.append("gx2 = " + (lst(t["gx"]) if g["zw"] else "[]"))
    args = f"{fmt(float(t['w']))},{fmt(float(t['d']))},{t['n']},{t['st']},{lst(t['gx'])},{lst(t['tr'])},{lst(t['ut'])},{lst(t['bs'])}"
    tf = f"rot(0,0,180) | move({x:.3f},{-y:.3f},0)" if south else f"move({x:.3f},{y:.3f},0)"
    grp = f'group("{group}{hid}")'
    fw = g["fw"]
    if t["mat"][0] == "schwarz":
        wmat = "schwarz(%s)"
    else:
        wmat = "ziegel(%s, " + str(t["mat"][1]) + ")"
    def line(name, expr):
        out.append(f"{hid}_{name} = {expr} | {tf} | {grp}")
    line("wand", wmat % f"wand({args})")
    line("dach", f"dachmat(dach({args}))")
    line("gesims", f"stein(gesims({args}))")
    if not fw:
        line("putz", f"putzmat(putz({args}))")
    line("glas", f"glasmat(glas({args}))")
    line("holz", f"holzmat(holz({args}))")
    if g["bv"]:
        line("blei", f"bleimat(blei({args}))")
    if g["tm"] or t["bs"]:
        line("terra", f"terramat(terra({args}))")
    if fw:
        line("gefach", f"gefachmat(gefach({args}))")
        line("fach", f"fachmat(fach({args}))")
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
def katalog():
    """Alle Haustypen nebeneinander (je 3 m Gasse)."""
    body = "# Katalog der Haustypen A-J (Typbeschreibungen siehe README)\n"
    x = 0.0
    prev = None
    for k, t in TYPEN.items():
        w = t["w"]
        x = x + (0 if prev is None else prev / 2 + w / 2 + 3.0)
        body += haus(f"typ_{k.lower()}", k, x, 0.0, group="katalog/")
        prev = w
    return run("lib_1590_katalog", body, size=2000)


# Platzgeometrie: Fassadenebenen bei y=+-17 (Platzbreite 34 m [B: 30-40 m]), Westende x=0
YF = 17.0
GAP = 0.3
NORD = [("n01", "F", {}), ("n02", "I", dict(d=20)), ("n03", "E", {}), ("n04", "A", {}), ("n05", "D", {}),
        ("n06", "C", {}), ("n07", "H", {}), ("n08", "J", dict(w=9.2)), ("n09", "B", dict(w=8.8, g=dict(ar=1, nb=3, dar=1))), ("n10", "D", dict(w=5.6, g=dict(ar=1, nb=2, h0=4.2, hs=2.8, nl=1)))]
SUED = [("s01", "G", {}), ("s02", "B", {}), ("s03", "A", dict(w=9.4, st=6, d=24, mat=("ziegel", 2))), ("s04", "E", dict(w=7.6, tr=[(-1.7, 2.6, 0, 3.5), (2.2, 1.1, 0, 2.5)])),
        ("s05", "C", dict(w=9.8, mat=("ziegel", 0))), ("s06", "I", dict(w=8.4, mat=("ziegel", 1), st=6)), ("s07", "D", dict(w=5.0)),
        ("s08", "J", dict(w=8.4, tr=[(1.8, 1.5, 0.85, 2.8)], bs=[1.8], mat=("ziegel", 3), st=6)), ("s09", "H", dict(w=7.4, mat=("ziegel", 2), g=dict(ar=3, nb=2, zw=1, dar=3, bv=0))),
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
