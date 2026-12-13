"""Fassaden aus LoD2-Wänden ableiten (ohne Blender lauffähig).

Jede Gebäudewand im LoD2-Modell ist in mehrere Vierecke zerlegt. Hier werden die Vierecke einer Gebäudeseite
zu einer Fassade zusammengefasst: Ebene (Ursprung, Richtung entlang, Normale nach außen), Breite, Fußhöhe und
Oberkante als Profil. Daraus erkennt der Baukasten Giebel- oder Traufseite und setzt Fenster, Läden und Giebel.
"""
import math

Z_UP = (0.0, 0.0, 1.0)


def newell(poly):
    nx = ny = nz = 0.0
    for i in range(len(poly)):
        x1, y1, z1 = poly[i]
        x2, y2, z2 = poly[(i + 1) % len(poly)]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / L, ny / L, nz / L


def envelope(polys_uz, which="top", step=0.2):
    """Ober- oder Unterkante mehrerer (u, z)-Polygone als Stützpunktliste [(u, z)]."""
    us = set()
    for p in polys_uz:
        for u, _ in p:
            us.add(round(u, 3))
    if not us:
        return []
    u0, u1 = min(us), max(us)
    n = max(2, int((u1 - u0) / step))
    for k in range(n + 1):
        us.add(round(u0 + (u1 - u0) * k / n, 3))
    out = []
    for u in sorted(us):
        best = None
        for p in polys_uz:
            for i in range(len(p)):
                (ua, za), (ub, zb) = p[i], p[(i + 1) % len(p)]
                lo, hi = min(ua, ub), max(ua, ub)
                if hi - lo < 1e-6:
                    if abs(u - ua) < 1e-3:
                        cand = [za, zb]
                    else:
                        continue
                elif lo - 1e-3 <= u <= hi + 1e-3:
                    t = (u - ua) / (ub - ua)
                    cand = [za + t * (zb - za)]
                else:
                    continue
                for z in cand:
                    if best is None or (z > best if which == "top" else z < best):
                        best = z
        if best is not None:
            out.append((u, best))
    return simplify(out, 0.04)


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    (ua, za), (ub, zb) = pts[0], pts[-1]
    dmax, imax = 0.0, 0
    for i in range(1, len(pts) - 1):
        u, z = pts[i]
        t = (u - ua) / (ub - ua) if ub != ua else 0
        d = abs(z - (za + t * (zb - za)))
        if d > dmax:
            dmax, imax = d, i
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[: imax + 1], tol)[:-1] + simplify(pts[imax:], tol)


def profile_at(prof, u):
    if u <= prof[0][0]:
        return prof[0][1]
    for (ua, za), (ub, zb) in zip(prof, prof[1:]):
        if ua <= u <= ub:
            return za + (u - ua) / (ub - ua) * (zb - za) if ub > ua else max(za, zb)
    return prof[-1][1]


def facades_of(b, min_width=3.0):
    """Fassaden eines Gebäudes aus korridor.json."""
    walls = [p for k, p in b["s"] if k == "wall" and len(p) >= 3]
    if not walls:
        return []
    allp = [q for k, p in b["s"] if k in ("ground", "wall") for q in p]
    cx = sum(q[0] for q in allp) / len(allp)
    cy = sum(q[1] for q in allp) / len(allp)
    groups = []  # [nx, ny, offset, [polys]]
    for p in walls:
        nx, ny, nz = newell(p)
        if abs(nz) > 0.3:
            continue
        L = math.hypot(nx, ny)
        if L < 1e-6:
            continue
        nx, ny = nx / L, ny / L
        mx = sum(q[0] for q in p) / len(p)
        my = sum(q[1] for q in p) / len(p)
        if (mx - cx) * nx + (my - cy) * ny < 0:  # nach außen drehen
            nx, ny = -nx, -ny
        off = mx * nx + my * ny
        for g in groups:
            # Abstand zur Ebene der Gruppe (nicht Offset-Differenz: kleine Winkelfehler × große Koordinaten)
            if g[0] * nx + g[1] * ny > math.cos(math.radians(8)) and abs(g[0] * mx + g[1] * my - g[2]) < 0.6:
                g[3].append(p)
                break
        else:
            groups.append([nx, ny, off, [p]])
    out = []
    for nx, ny, off, polys in groups:
        # Normale und Lage über alle Teile mitteln
        ux, uy = -ny, nx          # U = Z x N
        uz = [[((q[0] * ux + q[1] * uy), q[2]) for q in p] for p in polys]
        umin = min(u for p in uz for u, _ in p)
        umax = max(u for p in uz for u, _ in p)
        if umax - umin < min_width:
            continue
        top = envelope(uz, "top")
        bot = envelope(uz, "bottom")
        out.append({
            "n": (nx, ny), "u": (ux, uy), "off": off,
            "umin": umin, "umax": umax,
            "top": top, "bottom": bot,
            "zb": min(z for _, z in bot), "ztop": max(z for _, z in top),
            "polys": polys,
        })
    return out


def classify(f):
    """Giebelseite (Spitze in der Mitte deutlich über den Ecken) oder Traufseite."""
    W = f["umax"] - f["umin"]
    zl = profile_at(f["top"], f["umin"] + 0.05)
    zr = profile_at(f["top"], f["umax"] - 0.05)
    eave = min(zl, zr)
    apex_u, apex_z = max(f["top"], key=lambda q: q[1])
    rel = (apex_u - f["umin"]) / W
    gable = apex_z - eave > 2.0 and 0.2 < rel < 0.8
    return {"gable": gable, "eave": eave, "apex": apex_z, "apex_u": apex_u, "W": W}


PATH = [(5.0, -66.0), (60.0, -53.0), (120.0, -31.0), (165.0, -18.0), (215.0, -14.0)]


def nearest_on_path(x, y, path=PATH):
    best = (1e9, None, 0.0)
    s0 = 0.0
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        px, py = ax + t * dx, ay + t * dy
        d = math.hypot(x - px, y - py)
        if d < best[0]:
            best = (d, (px, py), s0 + t * math.sqrt(L2))
        s0 += math.sqrt(L2)
    return best


def street_facades(buildings, max_dist=55.0, min_facing=0.55, path=PATH):
    """Fassaden, die zur Fahrlinie zeigen und am Boden stehen: (Gebäude, Fassade, Info)."""
    out = []
    for b in buildings:
        for f in facades_of(b, 3.5):
            um = 0.5 * (f["umin"] + f["umax"])
            cx = f["n"][0] * f["off"] + f["u"][0] * um
            cy = f["n"][1] * f["off"] + f["u"][1] * um
            d, p, s = nearest_on_path(cx, cy, path)
            if d > max_dist or p is None:
                continue
            facing = ((p[0] - cx) * f["n"][0] + (p[1] - cy) * f["n"][1]) / max(d, 1e-6)
            if facing < min_facing:
                continue
            gz = min(q[2] for k, pp in b["s"] if k == "ground" for q in pp) if any(k == "ground" for k, _ in b["s"]) else f["zb"]
            if f["zb"] - gz > 1.5:
                continue
            f["center"] = (cx, cy)
            f["dist"] = d
            f["s"] = s
            out.append((b, f, classify(f)))
    return out


if __name__ == "__main__":
    import json, os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    d = json.load(open(os.path.join(here, "korridor.json")))
    sel = street_facades(d["buildings"])
    sel.sort(key=lambda t: t[1]["s"])
    for b, f, c in sel:
        print("s=%5.1f d=%4.1f %-28s W=%4.1f H=%4.1f eave=%4.1f gable=%s" % (
            f["s"], f["dist"], ",".join(b.get("addr", []))[:28], c["W"], c["apex"] - f["zb"], c["eave"] - f["zb"], c["gable"]))
    print(len(sel))
