# Prototyp: Am Sande 1890 als 360°-Fahrt

Stand 14.12.2026. Ziel: zeigen, dass die ganze Kette ohne Drohne, ohne Dreh und ohne Budget läuft. Echte Hausformen aus freien Landesdaten, darauf Fassaden aus einem eigenen Baukasten (echte Geometrie), Fotomaterialien, echter Himmel, Kutschfahrt, 360°-Bild.

Vorschau: `render/flach.jpg` (16:9 aus dem Fahrgastplatz, Blick nach Osten auf St. Johannis) und `render/still.jpg` (360°).

## Wie es fotorealistisch wird (so machen es auch Spiele)

1. **Form aus Daten:** LoD2-Gebäude des Landes geben Grundriss, Höhe, Dach und Hausnummer.
2. **Fassaden-Baukasten** (`fassaden.py`): Für jede Hausfront zum Platz baut das Skript echte Geometrie: Wand mit Öffnungen, Laibungen, Fensterrahmen mit Sprossen, altes Glas, Raum und Gardinen dahinter, Sohlbänke, Faschen, Gesimse, Staffelgiebel mit Blendnischen, Volutengiebel, Fachwerk, Läden mit Schildbrett und Goldschrift, Markisen, Haustüren mit Stufen, Dachrinnen, Fallrohre, Bürgersteig aus Granitplatten.
3. **Stil je Haus** nach `research/1890/02-am-sande-st-johannis.md` (Tabelle `HAUS` in `fassaden.py`): z. B. Nr. 1 Schütting mit 7-teiligem Staffelgiebel, Nr. 9 Hotel Wellenkamp, Nr. 23 Putzfassade 1881 mit Dreiecksgiebel, Nr. 54 Apotheke. Häuser, die erst nach 1890 gebaut wurden (Nr. 4, 14/15, 19, 32, 49), bekommen einen älteren Vorgängerbau.
4. **Fotomaterialien mit Alterung:** Backstein, Putz, Sandstein, Granit, Hohlpfannen (CC0). Dazu Schmutz in Ecken, Regenspuren und Spritzschmutz am Fuß.
5. **Licht wie draußen:** echtes HDRI-Himmelsfoto, Morgendunst in der Ferne, leichte Objektivfehler im Flachbild.
6. **Pflaster mit echter Höhe** (adaptive Unterteilung, fein nur nahe der Kamera).
7. **Pferde, Kutscher und Menschen** kommen als KI-Videos, siehe `konzept/pferde-kutscher-video-prompts.md`. Mit `--platzhalter` erscheinen die alten Klötzchen.

## Woher die Teile kommen

| Teil | Quelle | Lizenz |
|---|---|---|
| Hausformen (Grundriss, Höhe, Dach, Adresse) | LGLN, 3D-Gebäudemodelle LoD2, Kacheln 593/594 × 5900/5901 | Datenlizenz Deutschland – Namensnennung 2.0. Nennung: "Quelle: LGLN, dl-de/by-2-0" |
| Backstein, Putz, Dachziegel, Kopfsteinpflaster | Poly Haven (Rob Tuytel, Amal Kumar, Charlotte Baglioni) | CC0 |
| Himmel | Poly Haven, kloofendal_48d_partly_cloudy_puresky (Greg Zaal) | CC0 |
| Fässer, Körbe, Kisten, Eimer, Bank | Poly Haven (Modelle) | CC0 |
| Schrift der Schilder | Old Standard TT, UnifrakturMaguntia (Google Fonts) | SIL Open Font License 1.1 |
| Fassadenfotos (nächster Schritt) | Wikimedia Commons, Kategorie "Am Sande (Lüneburg)" | meist CC BY-SA 4.0, je Foto prüfen |

`korridor.json` ist der Ausschnitt der Altstadt (1585 Gebäude, lokale Meter, Ursprung 594000/5900780 in EPSG:25832). Neu erzeugen mit `extract_lod2.py` aus den Original-Kacheln (https://lod2.opengeodata.lgln.niedersachsen.de/LoD2_32_594_5900_1_ni.gml usw.).

## Auf dem Mac ausprobieren

1. Blender installieren (kostenlos, blender.org, Version 4.2 oder neuer).
2. Dieses Repo laden (GitHub: "Code" → "Download ZIP") und entpacken.
3. Im Terminal in den Ordner `prototyp/am-sande` wechseln und die freien Materialien laden:
   `python3 assets_laden.py`
4. Flachbild wie das Referenzbild:
   `/Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --flat --res 1920 --samples 64`
   Ergebnis: `render/flach.png`. Weitere Schalter: `--fov 75`, `--pan 30` (Grad nach rechts), `--frame 300` (Stelle der Fahrt), `--dunst 0.35`.
   Szene bauen und ein 360°-Bild rendern:
   `/Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --save --still`
   Ergebnis: `render/still.png` und `am_sande.blend`.
5. `am_sande.blend` in Blender öffnen. Mit der Taste 0 auf dem Ziffernblock in die Fahrgastkamera, Leertaste spielt die Fahrt ab.
6. Fahrt als Video (40 s): `... -b -P build_scene.py -- --video --res 3840 --samples 48`
   Dann: `ffmpeg -framerate 30 -i render/frames/f_%04d.jpg -c:v libx264 -crf 18 -pix_fmt yuv420p render/am_sande_360.mp4` (ffmpeg über Homebrew: `brew install ffmpeg`).

## Was noch fehlt (ehrlich)

- Die Fassaden sind **nach Hausart** gebaut, nicht nach Foto jedes Hauses. Fensterzahl, Giebelstufen und Farben sind plausibel, aber nicht Haus für Haus geprüft. Nächster Schritt: Commons-Fotos (sobald der Download wieder geht) oder ein iPhone-Rundgang, dann je Haus nachjustieren.
- Nach Fotos abgeglichen sind bisher: der Johannis-Turm (zwei Reihen mit je 4 Spitzbogen-Schallöffnungen, weiße Friese, Giebel mit Maßwerk, Rosette und Uhr) und die Ostseite am Turm (Nr. 20–24 Backstein-Schweifgiebel, Nr. 27 „Sandkrug“ cremefarbener Volutengiebel, weiße Putzhäuser). Grundlage: Postkarten um 1905–1915 und ein heutiges Foto.
- Turmhelm: auf den Postkarten um 1910 dunkel (heute grünes Kupfer). Im Modell dunkel, das genaue Grau 1890 ist **unsicher**.
- Sonne: Das Himmelsfoto hat die Sonne bei etwa 48° Höhe, für 9 Uhr am 27.8. wären es etwa 31°. Für die Endfassung eigenes Sonnenlicht oder anderes HDRI.
- Menschen, Pferde und Kutscher fehlen im Bild, sie kommen als KI-Videos dazu.
- Rückseiten und Seitenstraßen haben weiter das einfache Fensterraster.
