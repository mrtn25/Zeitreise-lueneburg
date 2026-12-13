# Sculta-Machbarkeitstest: Lüneburger Backsteingiebelhäuser

Stand: 2026-12-13. Getestet mit Sculta 0.4.6 (Repo `/home/user/wrong-nebula/sculta`, Commit `ad920b8`), Ubuntu 24.04, 4 CPU, 16 GB RAM.

## Ergebnis in Kürze

Sculta taugt für die **Rohbau-Geometrie** der Gebäude (Baukörper, Treppengiebel, Fenster- und Türöffnungen, Spitzbögen, Gesimse, Dach) und exportiert saubere, wasserdichte GLB-Dateien in Metern. Es liefert **keine Ziegeltexturen, kein Licht und kein Rendering** (nur eine einfache Studio-Vorschau). Texturen, Licht und der 360°-Render passieren in Blender. Empfehlung: **ja, für Version 1 einsetzen**, mit den Einschränkungen unten.

## 1. Installation

| Weg | Ergebnis |
|---|---|
| Rust war bereits installiert (`cargo 1.97.0`) | nichts zu installieren |
| `cargo build --release` (nativ) | **funktioniert**, 76 s Wandzeit (2 min 17 s CPU), crates.io erreichbar. Alle Abhängigkeiten wurden geladen. |
| Binärgröße | `target/release/sculta` **4,06 MB**, `sculta-mcp` 4,06 MB (die Doku nennt ca. 1,7 MB; das gilt hier nicht, `strip` ändert nichts). Das Verzeichnis `target/` hat 66 MB. |
| `npx -y sculta-3d` (npm/WASM) | startet, aber die **WASM-Sprachversion ist älter als der Rust-Quelltext**: `%`, `floor()` und `min()` fehlen (`ERR: unexpected character '%'`, `floor(): unknown function`). Das gilt auch für das im Repo eingecheckte `wasm/sculta.wasm`. Meine Bausteinbibliothek läuft deshalb **nur mit dem nativen Binary**. Einfache Skripte laufen auch in WASM. |

Das Binary liegt in `/home/user/wrong-nebula/sculta/target/release/sculta`. Im Sculta-Repo wurde nichts committet; `target/` ist per `.gitignore` ausgeschlossen (`git status` sauber).

Laufzeiten: Ein Haus (6 Teile) wird in 9–24 ms ausgewertet, die ganze Zeile aus vier Häusern mit Export in GLB, PNG und SVG in unter 0,2 s.

## 2. Was gebaut wurde

Ordner: `/home/user/zeitreise-lueneburg/stadtmodell/1891/test/`

| Datei | Inhalt |
|---|---|
| `lib_giebelhaus.sculta` | Wiederverwendbare Bausteine (Parameter-Makros), kein eigenes Modell |
| `haus_a.sculta` … `haus_d.sculta` | je ein Haus = Bibliothek + ein Aufruf |
| `zeile.sculta` | Häuserzeile aus allen vier Varianten (je 0,3 m Traufgasse) |
| `*.glb` | Export, je `haus_x.glb` und `zeile.glb` |
| `haus_x.png`, `zeile_quad.png` | Vorschau mit vier Ansichten (Front, Seite, Draufsicht, Iso) |
| `zeile_iso.png`, `zeile_front.png` | größere Einzelansichten der Zeile (1400 px) |
| `*.svg` | Dreiseiten-Blaupause je Haus und Zeile |

**Beste Vorschau:** `zeile_iso.png` (Schrägansicht der ganzen Zeile) und `zeile_front.png` (Straßenfront).

### Die Bausteine

Jedes Teil hat dieselbe Signatur: `teil(w, d, n, st, arch, nb, gx, dx, dw, ut, utx)`.

| Parameter | Bedeutung |
|---|---|
| `w`, `d` | Fassadenbreite und Haustiefe in m |
| `n` | Geschosse bis zur Traufe (Erdgeschoss plus n−1 Obergeschosse), darüber der Giebel |
| `st` | Anzahl der Stufen des Treppengiebels |
| `arch` | 0 = Rechteckfenster/-tür, 1 = gotischer Spitzbogen |
| `nb` | Fensterachsen in den Obergeschossen |
| `gx` | Liste der x-Positionen der Erdgeschossfenster |
| `dx`, `dw` | Mitte und Breite der Tür (1,3 m Haustür, 2,6 m Dielentor) |
| `ut`, `utx` | Utlucht ja/nein (1/0) und deren x-Mitte |

Teile: `wand` (Backstein mit Giebel, Fenster-, Tür- und Blendnischen-Einschnitten, Utlucht, Fiale), `dach`, `gesims` (Sockel, Geschossgesimse, Giebelabdeckungen, Fensterbänke, Utluchtdach, Türstufe), `glas`, `rahmen` (Sprossenkreuz), `tuer` (Tür und Ladeluke). Die Teile sind getrennte benannte Objekte, damit jedes Material bekommt und in Blender einzeln greifbar ist. `ziegel(m, tone)` liefert vier leicht verschiedene Ziegeltöne.

Die vier Varianten: A (7,4 m, Rechteckfenster, Utlucht, Haustür, 5 Stufen), B (8,6 m, Spitzbögen, Dielentor, 6 Stufen), C (7,0 m, vier Geschosse, 4 Stufen, Rechteckfenster), D (8,2 m, Spitzbögen, Utlucht, 5 Stufen). Giebelhöhe 15–19 m inklusive Fiale.

Die Maße sind eine **plausible Annahme, nicht gemessen**. Sie müssen vor der Verwendung gegen die Faktenblätter und historische Fotos geprüft werden (Geschosshöhen `h0 = 4,0 m`, `hs = 3,2 m`, Dachneigung `pitch = 1,3`, Giebelwandstärke `gt = 0,45 m`).

### Einschränkungen der Sprache, die ich beim Bau fand

- Ein `def` braucht den Körper **in derselben Zeile** wie das `=`; mit Zeilenumbruch danach kommt `macro 'wand' requires a body expression`. Folgezeilen dürfen mit `|` beginnen.
- `cut(tool, at=[...])` erwartet 3er-Tupel; leere Listen sind erlaubt. Das nutze ich als „if“: `[... for i in range(ut)]` ist leer bei `ut = 0`.
- Ein Teil ohne `--scene` zu exportieren, liefert nur das zuletzt geänderte Teil. Für Zeilen immer `--scene`.
- Es gibt keine Include-Anweisung; die Haus-Dateien enthalten deshalb eine Kopie der Bibliothek (per `cat` erzeugt).

## 3. Prüfung der GLB (`sculta inspect`, plus eigene Auswertung des GLB-JSON)

`zeile.glb`:

- **Größe:** 310 KB; ein einzelnes Haus 59–97 KB.
- **Dreiecke:** 7 386 für vier Häuser (rund 1 850 je Haus), 21 Meshes, 28 Nodes. Das ist sehr leicht.
- **Wasserdicht:** `WT=ok NM=0` für alle 24 Teile, auch mit `--strict`. Alle Teile sind geschlossene Körper.
- **Maßstab:** Meter (`asset.extras.sculta_unit = "m"`). Die Zeile misst 32,2 × 13,4 × 19,1 m, das passt zu den Eingaben.
- **Achsen:** Die GLB ist wie glTF üblich **Y-up** (Modell-Z wird zu glTF-Y; die Fassade zeigt nach +Z). `sculta inspect` rechnet automatisch zurück auf Z-up. Der Blender-glTF-Importer wandelt Y-up üblicherweise in Z-up um (nicht getestet).
- **Materialien:** 9 PBR-Materialien (`ziegel_0..3`, `dachpfanne`, `sandstein_putz`, `fensterglas`, `fensterrahmen_weiss`, `holz_dunkel`), sRGB-Farben werden korrekt in lineare Farben umgerechnet.
- **Attribute:** nur `POSITION` und `NORMAL`; **keine UVs, keine Texturen, keine Bilder**.
- **Hierarchie:** `group("haus_a")` ergibt einen Eltern-Node pro Haus. Gleiche Meshes werden automatisch geteilt, z. B. teilen sich die vier Dächer ein Mesh. Die Nodes tragen dann leicht ungleichmäßige Skalierung (z. B. 1,17 × 1,18 × 1,0). Das ist gültig, kann aber in Blender störend sein (Skalierung anwenden mit Ctrl+A).
- **`--critique`:** Die Warnungen sind erwartbar: `PART_INTERSECTION` (Teile überlappen bewusst, z. B. Rahmen in Glas, Türblatt in der Wand), `THIN_WALL` und `EXTREME_ASPECT` für Glas, Türblatt und Rahmen (dünne Scheiben von 3–6 cm), `FLOATING_SHELL` für mehrteilige Teile wie Fensterrahmen oder Gesimse. Keine Fehler.

Nicht getestet (kein Blender): der Import der GLB in Blender, der Export `.blend` über die Blender-Brücke (`bin/blend-bridge.mjs`).

## 4. Grenzen

- **Keine Ziegeltextur.** Die Wände sind einfarbig. `unwrap()` erzeugt UVs, aber als LSCM-Atlas mit vielen kleinen Inseln (eine Hauswand ergab 103 Charts, 80 % Auslastung), was für ein **kachelndes Ziegelmuster ungeeignet** ist. Texturen deshalb in Blender per Objektkoordinaten oder Box-Projektion.
- **Rundungen** nur als Polygone: Spitzbogen aus 2 × 7 Segmenten, Fiale aus 8 Segmenten. Für die Fahrt auf Entfernung reicht das. Wirkliche Rundbögen, Fassadenornamente, Taustäbe, Backsteinreliefs und Maßwerk sind nicht modelliert und müssten über Normal-/Displacement-Maps oder Handarbeit kommen.
- **Detailgrad:** bewusst Fassaden mit Einschnitten, keine Innenräume, keine Gaupen, Schornsteine oder Dachziegel. Die Dächer sind glatte Prismen. Schiefe Häuser des Senkungsgebiets sind nicht eingebaut; machbar über `rot()` auf das ganze Haus oder `deform(...)` (nicht getestet).
- **Glas ist undurchsichtig** (dunkle Fläche, kein `alpha`/`transmission` gesetzt). Das lässt sich in Blender ersetzen.
- **Vorschau** (`--render`) ist ein flacher Studio-Render ohne Schatten, ohne Himmel, ohne Texturen, nur zur Formkontrolle.
- **Keine Animation, kein Fotorealismus**, das gibt die Doku selbst an.
- **Sprachversion:** nur das native Binary hat den vollen Sprachumfang (siehe Abschnitt 1).
- **Performance** ist kein Problem: Millisekunden je Haus. Bei vielen Häusern (eine Straße mit 50) bleibt die Auswertung im Bereich von Sekunden; das habe ich nicht gemessen, nur extrapoliert.

## 5. Blender im Container

`apt-cache policy blender` (nach `apt-get update`, vorher waren die Paketlisten leer): Kandidat **4.0.2+dfsg-1ubuntu8** aus `noble/universe`. `apt-get -s install blender` (Simulation, nichts installiert): 68 neue Pakete, 25,6 MB Download für Blender selbst, 77 MB installiert für das Hauptpaket. Blender ist also **installierbar**, aber nur die Ubuntu-Version 4.0.2 und ohne GPU. Cycles läuft damit nur auf der CPU (4 Kerne); für den 360°-Stereo-Render ganzer Fahrten ist das langsam. Ein Test des Renderns wurde nicht gemacht. Für die Endrenders empfiehlt sich eine stärkere Maschine oder eine GPU-Instanz.

Hinweis: Für diesen Test wurde `apt-get update` ausgeführt (ändert nur die Paketlisten, installiert nichts).

## 6. Empfehlung und Arbeitsweise für die stadtmodell-Agents

**Empfehlung:** Sculta für alle Baukörper mit Einschnitten und Dach verwenden, Gebäude als wiederverwendbare Parameter-Bausteine pflegen. Texturen, Details, Licht und Render in Blender.

Arbeitsweise:

1. Natives Binary bauen oder nutzen (`/home/user/wrong-nebula/sculta/target/release/sculta`), nicht die npm-WASM-Version.
2. Pro Straßenabschnitt `lib_giebelhaus.sculta` kopieren und Häuser mit `block`-ähnlichen Aufrufen anlegen: je Haus sechs Zeilen `name_teil = material(teil(w, d, n, st, arch, nb, gx, dx, dw, ut, utx)) | move(x0,0,0) | group("name")`. Siehe `zeile.sculta` als Vorlage.
3. Maße immer aus den Faktenblättern (`research/`) und historischen Fotos ableiten und die Quelle im Kommentar nennen; die Standardwerte der Bibliothek sind nur Platzhalter.
4. Jedes Objekt wird so geprüft und exportiert:
   `sculta eval --strict --critique --scene --out X.glb --render X.png --draw X.svg X.sculta`
   Erst weiterarbeiten, wenn `WT=ok NM=0` steht. Danach `sculta inspect X.glb` und die PNG ansehen.
5. Neue Bausteine (Utlucht in anderer Form, Dachgaube, Schornstein, Taustab) als neue `def`s in die Bibliothek aufnehmen, mit derselben Signatur, und im Test eines Hauses prüfen.
6. Pro Objekt ablegen: `.sculta`-Quelle, `.glb`, `.png` (und `.svg`).

### Was später in Blender passieren muss

- GLB importieren, Skalierung auf Nodes anwenden, Achsen prüfen (Fassade zeigt in glTF nach +Z).
- **Ziegel-Material** (Cycles): Procedural Brick oder Foto-Textur (CC0) mit Objekt-/Box-Mapping auf `ziegel_*`; Fugen per Bump/Normal. Dach-, Sandstein- und Holzmaterialien analog. Glas als echtes Glas.
- **Zusatzdetails** per Normal-Maps, Displacement oder Handmodellierung (Ziegelrelief, Taustäbe, Maßwerk, Schornsteine, Gaupen, Schilder).
- **Schiefe Häuser** (Senkungsgebiet) durch leichte Rotation oder Verformung.
- **Licht:** Sonne und Himmel (Tageszeit), Schatten.
- **Kamera:** Panorama-Kamera (equirectangular, Cycles), Kutschenpfad, Stereo für VR; Render als MP4.
- Umgebung, Straße, Figuren, Pferd und Kutsche werden aus anderen Quellen eingesetzt (Figuren-Agent, Scans).

## Quellen

- Sculta-Repo, `README.md`, `SKILL.md`, `llms.txt`, `sculta spec` (lokal gelesen)
- Eigene Läufe und Ausgaben der obigen Befehle
