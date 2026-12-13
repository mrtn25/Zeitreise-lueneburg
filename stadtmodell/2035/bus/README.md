# Autonomer Kleinbus 2035 und Haltestellen-Stele (Sculta)

Vorlage: `assets/referenz/zukunft/bus-2035_vorlage_auftraggeberin.png`, Gestaltungsnotiz `research/2035/04-bus-design.md`. Alle Maße sind Schätzungen [S] nach der Notiz und dem Bild.
Gebaut mit dem nativen Sculta-Binary (`sculta eval --strict --critique --scene --out X.glb --render X.png --draw X.svg X.sculta`). Ergebnis: `WT=ok NM=0` für alle Objekte.

## Dateien

| Datei | Inhalt |
|---|---|
| `bus_2035.sculta` / `.glb` / `.svg` / `.png` | Bus, Quelle, Export, Blaupause, Vierfach-Vorschau |
| `bus_2035_front.png`, `bus_2035_seite.png`, `bus_2035_iso.png` | Vorschauen: Front, Seite (Türseite), Schrägansicht |
| `haltestelle_stele.sculta` / `.glb` / `.svg` / `.png` | Info-Stele |

## Maße und Orientierung

- Bus: 5,0 m lang, 2,1 m breit, 2,6 m hoch (Rahmen und Lichtband stehen je ca. 2 cm vor, Bbox 5,04 × 2,14 × 2,62 m). Meter, Z-up im Quelltext, GLB ist wie üblich Y-up.
- Vorne = +x, Doppeltür auf der -y-Seite (Mitte, x = -0,3 bis 1,1 m), Ursprung Mitte am Boden. Radstand 3,2 m, Raddurchmesser 0,66 m, Bodenfreiheit 0,25 m, Einstiegskante 0,32 m.
- Innen: 7 Sitze (5 an der Wand gegenüber der Tür, 2 hinter der Tür), **kein Lenkrad, kein Fahrersitz**. Ab x = 1,3 m nach vorn ist der Platz frei (ca. 1,1 × 1,5 m) für Kinderwagen und Gepäck.
- Stele: 0,6 (y) × 0,3 (x) × 2,4 m, Bildschirm zeigt nach +x.

## Objektnamen und Materialvorschläge

| Objekt | Sculta-Material | Vorschlag in Blender |
|---|---|---|
| `karosserie` | karosserie_silber_weiss | Lack: silberweiß, Metallic ca. 0,6, Roughness 0,2, Clearcoat 1 |
| `glas` | glas_getoent | Glas BSDF, leicht getönt blaugrau, IOR 1,45, Roughness 0 |
| `rahmen` | rahmen_dunkel | Mattschwarz/Graphit, Roughness 0,4 (Fensterrahmen, Türrahmen, Mittelstreben) |
| `lichtband` | emissive blau | Emission blau (0,2 / 0,5 / 1,0), Stärke 5 bis 10, Bloom/Glare im Compositor |
| `raeder` | reifen_schwarz | Gummi, Roughness 0,85 |
| `radkappen` | radkappe_hell | helles Metall/Kunststoff, Roughness 0,3 |
| `sitze` | sitz_grau_blau | Stoff blau, Roughness 0,8 (Filz/Textur möglich) |
| `boden` | boden_filz_grau | Filz oder Holz, Roughness 0,9 |
| `stele` | stele_dunkel | dunkles Metall/Kunststoff |
| `stele_bildschirm` | bildschirm_emissive | Emission mit Bild (Liniennummer, Fahrplan) als Textur, in Blender UVs setzen |

## Abweichungen von der Vorlage und Gründe

- **Kein Lenkrad, kein Fahrersitz, kein Bedienpult** (Drehbuch Szene 1). Stattdessen freier Platz vorne.
- **Silber-weiß mit blauem Licht** nach der Notiz, nicht hellblau wie im Zukunftsbild 2045.
- **Lichtband:** Rahmen um Front und Heck als Rechteck mit scharfen Ecken, dazu Leiste am Stoßfänger und Leuchtpunkt vorne. Das Bild hat abgerundete Ecken und die dünnen Lichtlinien an der Dachkante fehlen. Grund: Das Band wird aus Booleans mit Kästen geschnitten. Rundung und Dachlinien sind in Blender (Kurve mit Emission) nachzuziehen.
- **Frontscheibe** ist eine Box-Öffnung, sie geht nach oben ins Dach über, hat aber keine gekrümmte, trapezförmige Form wie im Bild. Das Dachglas ist eine schmale Öffnung mitten im Dach (kein durchgehendes Glasdach).
- **Heck:** fast wie die Front (Lichtband und Fenster), nur mit kleinerem Fenster und ohne Dachfenster.
- **Räder** sind einfache Zylinder mit Radkappenzylinder. Die Radhäuser sind nur Aussparungen in der Karosserie, ohne Radkasten innen. Die Räder ragen innen etwas über Bodenhöhe.
- **Weggelassen:** Seitenspiegel, Griffe, Sensoren, Türschienen, Haltestangen, Pflanzen, Bild auf dem Bildschirm, Fahrradbügel und Straßenmarkierungen der Vorlage. Die Sitze sind einfache Blöcke ohne Kopfstütze, ohne Gurt.

## Was in Blender passieren muss

1. GLB importieren, Skalierung anwenden (Ctrl+A), Achsen prüfen (Sculta ist Y-up in der GLB, die Front zeigt nach +X im Quelltext).
2. **Glas:** `glas` bekommt ein echtes Glas-Material (Transmission, getönt). Im Export ist es nur ein Material mit `alpha` 0,35 und `transmission` 0,8. `glas` ist eine dünne Schale (ca. 3 cm) und liegt innerhalb der Fensteröffnungen.
3. **Glanz:** Lack auf `karosserie` (Metallic, Clearcoat), Reflexion über HDRI, damit das Silber lebt.
4. **Emission:** `lichtband` und `stele_bildschirm` sind Emission. Stärke an die Tageszeit anpassen, Glare für den Leuchteffekt. Bildschirmtextur (Liniennummer 25 o. ä., UVs ergänzen).
5. **Rundungen glätten:** Smooth Shading oder Weighted Normals auf `karosserie`, `rahmen`, `lichtband`, `glas`, Auto Smooth/Winkel ca. 35 Grad. Die Rundungen sind Polygone (5 Segmente je Ecke).
6. Optional: Subdivision nur auf `sitze`; Dichtungen und feine Details als Normal Map.

## Qualität und Grenzen (Sculta)

- `--strict --critique`: alle Objekte `WT=ok NM=0`. Die Warnungen sind erwartet (PART_INTERSECTION, FLOATING_SHELL bei mehrteiligen Teilen wie Rahmen, Lichtband, Sitze, THIN_WALL bei `rahmen` und `lichtband`, da sie 1,5 bis 2 cm dünne Häute sind).
- Keine UVs, keine Texturen, kein Licht. Die Vorschau ist ein einfacher Studio-Render.
- Werte wie Maße der Türen und Fenster sind nach Augenmaß aus dem Bild geschätzt.
