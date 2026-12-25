# Prototyp: Am Sande 1890 als 360°-Fahrt

Stand 14.12.2026, Prototyp steht. Ziel: zeigen, dass die ganze Kette ohne Drohne, ohne Dreh und ohne Budget läuft. Echte Hausformen aus freien Landesdaten, darauf Fassaden aus einem eigenen Baukasten (echte Geometrie), Fotomaterialien, echter Himmel, Kutschfahrt, 360°-Bild.

**Ergebnis:** eine Minute Kutschfahrt über Am Sande als 360°-Video mit Ton: `render/am_sande_360.mp4` (2048 × 1024, 60 s, im Repo). Dazu ein Player für Browser und VR-Brille (`player/`). Gerechnet mit `fahrt_rendern.py` auf 4 CPU-Kernen in gut 9 Stunden (900 Bilder, 15 Bilder/s, auf 30 Bilder/s verdoppelt).

Vorschau-Bilder: `render/flach.jpg` (16:9 aus dem Fahrgastplatz, Blick nach Osten auf St. Johannis) und `render/still.jpg` (360°).

## Was drin ist

- **Platz um 1905 nach Postkarte:** Fahrbahn aus Sand mit Radspuren und Hufabdrücken, in der Mitte eine längliche gepflasterte Anbinde-Insel mit Holmen, Eisenringen, Tränken und Heu. Die Kutsche fährt rechts an der Insel vorbei.
- **Kutscher Hinnerk und zwei Pferde** als KI-Video (`videos/kutscher_lueneburg.mp4`), vor Greenscreen erzeugt und mit `video_freistellen.py` freigestellt. Das Video hängt als Fläche vor der Kutsche, fährt mit und läuft als nahtlose 8-Sekunden-Schleife. Unsichtbare Schattenkörper werfen die Schatten von Pferden und Kutscher auf den Sand.
- **Offener Landauer** um den Fahrgast: Kasten, Polsterbank aus Leder, gefaltetes Verdeck, vier Speichenräder, die sich mit der Fahrt drehen. Wer in der Brille nach unten oder zur Seite schaut, sitzt in einer Kutsche.
- **Ton:** Hufschlag aus dem Kutscher-Clip (passend zur Video-Schleife), leise Stimmen in der Altstadt und ferne Möwen (beide Freesound, CC0). Gemischt mit `ton_mischen.py`.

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
| Kutscher und Pferde (Video) | eigener KI-Clip des Projekts, `videos/kutscher_lueneburg.mp4` | Projekt |
| Stimmen in der Altstadt | Freesound 725605, WhiteNoiseSleeper | CC0 |
| Möwen in der Ferne | Freesound 450529, etienne.leplumey | CC0 |
| 360°-Player | three.js (`player/three.module.min.js`) | MIT |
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
6. Kutscher-Video freistellen (einmalig, etwa 2 Minuten, braucht `pip3 install numpy pillow`):
   `python3 video_freistellen.py videos/kutscher_lueneburg.mp4 videos/kutscher_alpha --schleife 8`
7. **Die ganze Fahrt als 360°-Video mit Ton** (ffmpeg über Homebrew: `brew install ffmpeg`):
   `python3 fahrt_rendern.py --gut`
   Auf einem Mac mit Apple-Chip rendert Blender über die Grafikeinheit (Metal): 4096 px, 30 Bilder/s. Ohne `--gut` entsteht die schnellere Vorschau (2048 px, 15 Bilder/s, so wurde die Fassung im Repo auf 4 CPU-Kernen gerechnet). Bricht es ab, einfach neu starten: fertige Bilder bleiben.
   Ergebnis: `render/am_sande_360.mp4`.
8. **Ansehen:**
   - Mac: im Ordner `prototyp/am-sande` `python3 -m http.server 8000` starten, dann im Browser `http://localhost:8000/player/` öffnen. Mit der Maus ziehen oder Pfeiltasten zum Umschauen, Mausrad zoomt.
   - VR-Brille (z. B. Meta Quest): Mac und Brille im selben WLAN, im Quest-Browser `http://<IP des Macs>:8000/player/` öffnen und „Brille (VR)“ drücken. Oder die MP4 auf die Brille kopieren und in einem 360°-Player (z. B. Skybox, Meta Quest TV) als „360° mono“ abspielen; das `_360` im Dateinamen erkennen viele Player.

## Variante 2035

`zukunft_2035.py` setzt das Zukunftsbild über dieselben Häuser, mit derselben Fahrlinie und Kamera wie 1890. Ohne Schalter entsteht weiter 1890.

- Standbild vom Westende des Platzes: `... -b -P build_scene.py -- --jahr 2035 --flat --platzblick --sun-az 205 --dunst 0.15`. Ohne `--jahr 2035` entsteht derselbe Blick für 1890.
- 360°-Bild oder Fahrt: `--jahr 2035 --still` oder `--jahr 2035 --video`. `--bus-start` legt fest, wo der entgegenkommende Bus startet. Die Menschen verteilen sich zur Mitte der Fahrt am besten, das Vorschaubild ist deshalb mit `--frame 600 --bus-start 126` gerendert. `--video` schreibt nach `render/frames/` und überspringt vorhandene Bilder, deshalb die Bilder von 1890 vorher wegräumen.
- Vorlage ist "Lüneburg 2045" (Reinventing Society & Render Vision, CC BY-NC-SA 4.0). Die Szene ist eine Ableitung davon, siehe `assets/referenz/zukunft/LIZENZ.md`.
- Fassadengrün: `wandgruen()` lässt Laub, Blauregen oder weiße Kletterrosen an den Häusern hochwachsen. Fenster und Türen bleiben frei, die Dichte ist je Haus verschieden (`dichte`).
- Häuser nach der Vorlage: `haeuser_2035.py` ersetzt 45 Häuser rund um den Platz durch eigene Modelle, dazu den Turm von St. Johannis und das bepflanzte Glashaus auf Am Sande 8. Schmale Schlitze zwischen Nachbarn schließt `fugen()`. Welche davon gemessen und welche geschätzt sind, steht in `stadtmodell/2035/haeuser/README.md`. Standpunkt wie in der Vorlage: `--platzblick --blick-s 2 --blick-lat 1 --pan -1 --tilt 97 --fov 78`.
- Bewegtes Bild mit fester Kamera: `--jahr 2035 --flat --platzblick --clip --fps 24 --von 440 --bis 631 --bus-start 177 --bus-tempo 6 --sun-az 205 --dunst 0.15` und der Standpunkt von oben schreibt Einzelbilder nach `render/clip/`. Bus, Räder, Menschen, Wasser und Blütenblätter laufen mit; `--bus-tempo` ist in m/s.
- Mitfahrt im autonomen Bus: `--jahr 2035 --mitfahrt` setzt die Kamera als Fahrgast in den Bus, `bus_innen_2035.py` baut den Innenraum (Sitze, klare Scheiben, Haltestangen, Holz, Pflanzen, Anzeige, kein Lenkrad). Als Film: `--flat --clip --fps 20 --seconds 24 --tempo 5 --start 18 --bus-start 165 --bus-tempo 5 --fov 82 --belichtung 0.4 --von 1 --bis 480`. Der Blick wandert langsam, einstellbar mit `--blicke "Sekunde:Schwenk:Neigung,..."`. Mit `--video` statt `--flat --clip` entsteht dieselbe Fahrt als 360°-Bild. Der Bus hat innen zwei Änderungen gegenüber dem Modell: ein Fenster gegenüber der Tür und eine Frontscheibe ohne Querbalken. Die Bank vorn rechts bleibt für Jule frei.
- Solarmodule liegen als einzelne Tafeln auf Schienen über den Dachziegeln, Häuser siehe `SOLAR_HAEUSER`.
- Himmel: `himmel_2035.py` rechnet das kräftige Blau mit Haufenwolken selbst, das Ergebnis liegt in `stadtmodell/2035/himmel/`. Die Sonne ist ein eigenes Licht, Stärke mit `--sonne 5`. Andere Wolken: `SAAT` ändern und neu rechnen. 1890 behält das Himmelsfoto.
- Menschen: rund 230 Personen aus 19 Figuren gehen, stehen, sitzen im Café, liegen im Liegestuhl oder fahren Rad. Wer wo ist, steht am Ende von `zukunft_2035.py`. Figuren und Herkunft: `stadtmodell/2035/menschen/README.md`. Sie sind für mittlere Entfernung gedacht, die Sprechrollen aus dem Drehbuch kommen weiter als Film dazu.
- Es fehlen noch: heutige Fassaden für die nach 1890 gebauten Häuser, die gefilmten Sprechrollen.

## Was noch fehlt (ehrlich)

- Die Fassaden sind **nach Hausart** gebaut, nicht nach Foto jedes Hauses. Fensterzahl, Giebelstufen und Farben sind plausibel, aber nicht Haus für Haus geprüft. Nächster Schritt: Commons-Fotos (sobald der Download wieder geht) oder ein iPhone-Rundgang, dann je Haus nachjustieren.
- Nach Fotos abgeglichen sind bisher: der Johannis-Turm (zwei Reihen mit je 4 Spitzbogen-Schallöffnungen, weiße Friese, Giebel mit Maßwerk, Rosette und Uhr) und die Ostseite am Turm (Nr. 20–24 Backstein-Schweifgiebel, Nr. 27 „Sandkrug“ cremefarbener Volutengiebel, weiße Putzhäuser). Grundlage: Postkarten um 1905–1915 und ein heutiges Foto.
- Turmhelm: auf den Postkarten um 1910 dunkel (heute grünes Kupfer). Im Modell dunkel, das genaue Grau 1890 ist **unsicher**.
- Sonne: Das Himmelsfoto hat die Sonne bei etwa 48° Höhe, für 9 Uhr am 27.8. wären es etwa 31°. Für die Endfassung eigenes Sonnenlicht oder anderes HDRI.
- Pferde und Kutscher sind als flaches Video eingesetzt: von vorn überzeugend, beim Umschauen zur Seite merkt man, dass es eine Fläche ist. Für die Endfassung: Clip mit breiterem Bildwinkel oder echtes 3D-Pferd.
- Licht im Kutscher-Clip ist flach, in der Szene kommt die Sonne von links vorn. Farbe ist angeglichen, Schatten aus Häusern fallen aber nicht auf Pferde und Kutscher. Neuer Clip mit „sunlight from the left, late morning“ hilft.
- Die Schleife des Clips ist 8 Sekunden lang und wiederholt sich. Ein längerer Clip (30 s) wäre besser.
- Menschen auf dem Platz fehlen noch. Angebundene Pferde an der Insel kommen dazu, sobald die Clips aus `konzept/pferde-kutscher-video-prompts.md` (Abschnitt 6) da sind.
- Der Fahrgast hat keinen Körper; schaut man nach unten, sieht man die leere Bank.
- Ton ist Stereo, nicht räumlich. Hinnerks Stimme fehlt noch (Sprecher oder TTS nach `drehbuch/01-fahrt-1890.md`).
- Die Vorschau im Repo hat 2048 px und 15 Bilder/s, in der Brille wirkt das weich. Die volle Qualität braucht `--gut` auf dem Mac.
- Rückseiten und Seitenstraßen haben weiter das einfache Fensterraster.
