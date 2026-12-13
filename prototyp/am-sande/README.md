# Prototyp: Am Sande 1890 als 360°-Fahrt

Stand 13.12.2026. Ziel: zeigen, dass die ganze Kette ohne Drohne, ohne Dreh und ohne Budget läuft. Echte Hausformen aus freien Landesdaten, Fotomaterialien, echter Himmel, Kutschfahrt, 360°-Bild.

Vorschau: `render/still.jpg` (360°-Panorama, mitten in der Fahrt, Blick nach Osten auf St. Johannis).

## Woher die Teile kommen

| Teil | Quelle | Lizenz |
|---|---|---|
| Hausformen (Grundriss, Höhe, Dach, Adresse) | LGLN, 3D-Gebäudemodelle LoD2, Kacheln 593/594 × 5900/5901 | Datenlizenz Deutschland – Namensnennung 2.0. Nennung: "Quelle: LGLN, dl-de/by-2-0" |
| Backstein, Putz, Dachziegel, Kopfsteinpflaster | Poly Haven (Rob Tuytel, Amal Kumar, Charlotte Baglioni) | CC0 |
| Himmel | Poly Haven, kloofendal_48d_partly_cloudy_puresky (Greg Zaal) | CC0 |
| Fassadenfotos (nächster Schritt) | Wikimedia Commons, Kategorie "Am Sande (Lüneburg)" | meist CC BY-SA 4.0, je Foto prüfen |

`korridor.json` ist der Ausschnitt der Altstadt (1585 Gebäude, lokale Meter, Ursprung 594000/5900780 in EPSG:25832). Neu erzeugen mit `extract_lod2.py` aus den Original-Kacheln (https://lod2.opengeodata.lgln.niedersachsen.de/LoD2_32_594_5900_1_ni.gml usw.).

## Auf dem Mac ausprobieren

1. Blender installieren (kostenlos, blender.org, Version 4.2 oder neuer).
2. Dieses Repo laden (GitHub: "Code" → "Download ZIP") und entpacken.
3. Im Terminal in den Ordner `prototyp/am-sande` wechseln und die freien Materialien laden:
   `python3 assets_laden.py`
4. Szene bauen und ein 360°-Bild rendern (auf einem M-Mac etwa eine Minute):
   `/Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene.py -- --save --still`
   Ergebnis: `render/still.png` und `am_sande.blend`.
5. `am_sande.blend` in Blender öffnen. Mit der Taste 0 auf dem Ziffernblock in die Fahrgastkamera, Leertaste spielt die Fahrt ab.
6. Fahrt als Video (40 s): `... -b -P build_scene.py -- --video --res 3840 --samples 48`
   Dann: `ffmpeg -framerate 30 -i render/frames/f_%04d.jpg -c:v libx264 -crf 18 -pix_fmt yuv420p render/am_sande_360.mp4` (ffmpeg über Homebrew: `brew install ffmpeg`).

## Was noch fehlt (ehrlich)

- Fassaden sind noch ein Fensterraster auf echter Hausform. Nächster Schritt: Commons-Fotos je Hausnummer entzerren und auf die Hausfront legen.
- Die Landesdaten haben einfache Dachformen. Lüneburger Treppengiebel fehlen noch.
- Kutscher und Pferde sind Platzhalter-Klötze. Geplant: MPFB2-Figur (CC0) nach KI-Referenzbild, Pferd aus freiem Modell.
- Heutige Hausformen. Was 1890 anders war (research/1890/10-bauten-fuer-modellierer.md), ist noch nicht zurückgebaut.
