# Menschen, Animation, Stimmen: Open-Source-Weg für Zeitreise Lüneburg

Stand: 2026-12-13. Recherche für ein Projekt ohne Budget (Blender, Mac, 360°-VR).

Legende der Prüfung:
- **GEPRÜFT** = Lizenztext oder Doku-Seite auf der Originalquelle (GitHub, PyPI) selbst gelesen. Link steht dabei.
- **NICHT GEPRÜFT, Host blockiert** = die Originalseite war von hier nicht erreichbar (403 vom Proxy). Angaben stammen dann aus dem Gedächtnis des Rechercheurs und sind **unsicher**. Vor der Nutzung selbst prüfen.
- Blockiert waren: static.makehumancommunity.org, huggingface.co, quaternius.com, kenney.nl, polyhaven.com, helpx.adobe.com (Mixamo), mocap.cs.cmu.edu. Ich habe nicht versucht, die Sperre über Umwege (Archiv-Spiegel) zu umgehen.
- Keine Rechtsberatung. Bei Eintritt/Verkauf einmal mit jemandem Fachkundigem sprechen.

---

## 1) Empfehlung

1. **Figuren:** MPFB2 (MakeHuman-Add-on für Blender). Basis, Körper, Texturen, Kleidung, Rigs sind CC0. Die Ausgabe (Renderings, FBX, .blend) gehört dir. GEPRÜFT.
2. **Kleidung 1890:** Dafür gibt es keine geprüfte freie Fertigauswahl. Plane: eigene einfache Kleidung in Blender modellieren (Mantel, Weste, Hose, Mütze, langer Rock, Schal). Das ist für Silhouetten im ruhigen Stil gut machbar.
3. **Animation:** Eigene Gehzyklen aus CC0-/offenen Quellen oder wenige Mixamo-Clips. Mixamo ist kostenlos, aber Adobe-Bedingungen (NICHT GEPRÜFT). CMU-Mocap ist laut Gedächtnis frei nutzbar (NICHT GEPRÜFT). **Bandai-Namco-Daten sind CC BY-NC und damit tabu bei Eintritt.** GEPRÜFT.
4. **Hinnerk (von hinten) und Jule (im Bus):** Wenig Animation nötig. Sitzen, Zügel halten, leichtes Schaukeln, Kopf drehen. Das kann man in Blender per Pose-Keyframes selbst machen. Mocap lohnt kaum.
5. **Passanten:** Wenige Figuren (4 bis 6 Grundtypen) in Geometry Nodes mit Zufallsfarben instanzieren. Ferne Figuren als flache Silhouetten.
6. **Stimmen:** Piper mit CC0-Stimmen: `de_DE-thorsten-medium` (männlich) und `de_DE-kerstin-medium` (weiblich). Beide stehen auf der Piper-Liste für kommerzielle Nutzung. GEPRÜFT. Alternative mit besserer Wirkung: echte Freunde sprechen lassen, mit schriftlicher Einwilligung.
7. **Nicht für Eintritt:** F5-TTS-Modelle (CC-BY-NC) und Coqui XTTS (CPML, nicht-kommerziell). GEPRÜFT bzw. Doku-Link unten.
8. **Lippen:** Rhubarb Lip Sync (MIT). GEPRÜFT. Nur nötig, wenn Jule im Nahbild spricht.

---

## 2) Tabelle

| Werkzeug | wofür | Lizenz (wörtlich) und Quelle | kommerziell | Mac | Aufwand |
|---|---|---|---|---|---|
| **MPFB2** (Blender-Add-on, Code) | Menschen erzeugen | "The MPFB source (as defined per the above) is released under GPLv3." [LICENSE.md](https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.md) GEPRÜFT | ja | ja (Blender 4.2+ laut [README](https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/README.md)) | mittel |
| **MPFB2 Assets** (Basis-Mesh, Targets, Texturen, Kleidung, Rigs, Posen) | Körper, Kleidung, Rigs | "These assets have been released under CC0 1.0 Universal." Und: "the MakeHuman team makes no claim whatsoever over output such as: Exports to files (FBX, OBJ, DAE, MHX2...) ... Renderings ... Saved model files" [LICENSE.md](https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.md), [LICENSE.ASSETS.md](https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.ASSETS.md) GEPRÜFT | ja | ja | niedrig |
| **MPFB2 Zusatz-Assets** (Community-Kleidung, Haare, Download-Seite) | mehr Kleidung/Haare | NICHT GEPRÜFT, Host blockiert (static.makehumancommunity.org). Aus dem Gedächtnis: Das offizielle Asset-Paket ist CC0. Community-Pakete können andere Lizenzen haben (CC-BY u. a.). Jede Datei einzeln prüfen. | unsicher | ja | niedrig |
| **Rokoko Studio Live Blender-Plugin** | Retargeting von Mocap auf Figuren | README-Badge: "License: MIT" [README](https://raw.githubusercontent.com/Rokoko/rokoko-studio-live-blender/master/README.md). Der Volltext der LICENSE-Datei wurde nicht gelesen. Teilweise GEPRÜFT. | ja (laut Badge) | ja (Blender-Add-on) | mittel |
| **Blender Rigify** (in Blender enthalten) | freie Rig-Alternative zu Auto-Rig Pro | GPL (Teil von Blender). NICHT GEPRÜFT, Aussage aus dem Gedächtnis. MPFB kann Rigify-Rigs erzeugen (Gedächtnis). | ja | ja | mittel |
| **Mixamo** (Adobe) | Auto-Rig und Animationen | NICHT GEPRÜFT, Host blockiert (helpx.adobe.com). Aus dem Gedächtnis: kostenlos mit Adobe-ID, Nutzung auch in kommerziellen Projekten erlaubt, Weitergabe der Roh-Assets nicht. Bedingungen können sich ändern. | unsicher | Browser, ja | niedrig |
| **CMU Motion Capture Database** | BVH-Gehzyklen u. a. | NICHT GEPRÜFT, Host blockiert (mocap.cs.cmu.edu). Aus dem Gedächtnis: "free for all uses", Weiterverkauf der Rohdaten nicht erlaubt. Vor Nutzung die Originalseite lesen. | wohl ja | ja (BVH in Blender importieren) | mittel |
| **Bandai-Namco-Research-Motiondataset** | BVH-Daten | "Bandai-Namco-Research-Motiondataset-1: CC BY-NC 4.0 ... Bandai-Namco-Research-Motiondataset-2: CC BY-NC 4.0" [README](https://raw.githubusercontent.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/master/README.md) GEPRÜFT | **nein** | ja | nicht verwenden |
| **FreeMoCap** | Video zu Mocap | PyPI/GitHub: "GNU AFFERO GENERAL PUBLIC LICENSE Version 3" [LICENSE](https://raw.githubusercontent.com/freemocap/freemocap/main/LICENSE). Siehe auch [PyPI](https://pypi.org/project/freemocap/). GEPRÜFT | ja (Ausgabedaten sind deine; AGPL betrifft die Software) | ja, laut [README](https://raw.githubusercontent.com/freemocap/freemocap/main/README.md): "CPU-only on macOS"; PyPI: Python >=3.10,<3.13 | hoch |
| **Quaternius** (Low-Poly-Figuren) | fertige Figuren | NICHT GEPRÜFT, Host blockiert (quaternius.com). Aus dem Gedächtnis: CC0. | wohl ja | ja | niedrig |
| **Kenney** | fertige Figuren/Assets | NICHT GEPRÜFT, Host blockiert (kenney.nl). Aus dem Gedächtnis: CC0. | wohl ja | ja | niedrig |
| **Blender-Studio-Charaktere** | Figuren | NICHT GEPRÜFT (nicht abgefragt). Aus dem Gedächtnis: meist CC-BY, Namensnennung nötig. Stil ist modern/Cartoon. | ja mit Nennung | ja | niedrig |
| **Poly Haven** | HDRIs, Texturen, Modelle | NICHT GEPRÜFT, Host blockiert (polyhaven.com). Aus dem Gedächtnis: CC0. Menschen-Modelle gibt es dort praktisch nicht. | ja | ja | – |
| **Sketchfab CC0** | einzelne Figuren | Nicht geprüft, nicht prüfbar von hier. Pro Modell Lizenz und Urheber ansehen. Bei gescannten Personen kann Persönlichkeitsrecht greifen. | je Modell | ja | je Modell |
| **Piper TTS** (Engine) | Sprachsynthese | PyPI: "GPL-3.0-or-later" [PyPI](https://pypi.org/project/piper-tts/). Repo: [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl). Das alte Repo rhasspy/piper ist umgezogen ("Development has moved"). GEPRÜFT | ja (erzeugtes Audio ist keine GPL-Software) | ja (pip, CPU) | niedrig |
| **Piper-Stimme thorsten-medium** | Hinnerk | Liste: "`de_DE-thorsten-medium` \| CC0" [COMMERCIAL_USE.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) GEPRÜFT (nur die Liste, nicht die MODEL_CARD, Hugging Face blockiert) | ja | ja | niedrig |
| **Piper-Stimme kerstin-medium** | Jule | Liste: "`de_DE-kerstin-medium` \| CC0" [COMMERCIAL_USE.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) GEPRÜFT (nur Liste) | ja | ja | niedrig |
| **Piper-Stimme mls-medium** | weitere Stimmen | Liste: "`de_DE-mls-medium` \| CC BY 4.0" (Namensnennung nötig) [COMMERCIAL_USE.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) GEPRÜFT (nur Liste) | ja mit Nennung | ja | niedrig |
| **Piper-Stimmen sonst** (z. B. thorsten-high) | – | Doku: "Other qualities of the same voices, such as `de_DE-thorsten-high` ..., still descend from lessac or ryan." Nicht auf der Kommerziell-Liste. [COMMERCIAL_USE.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) GEPRÜFT | ungeklärt | ja | meiden |
| **F5-TTS** | Voice Cloning | "Our code is released under MIT License. The pre-trained models are licensed under the CC-BY-NC license due to the training data Emilia" [README](https://raw.githubusercontent.com/SWivid/F5-TTS/main/README.md) GEPRÜFT | **Modelle: nein** | läuft in Python, Mac-Tauglichkeit nicht geprüft | meiden |
| **Coqui TTS** (Code) | Sprachsynthese | README-Badge "License MPL 2.0" [README](https://raw.githubusercontent.com/coqui-ai/TTS/dev/README.md); PyPI-Fork coqui-tts: "MPL-2.0" [PyPI](https://pypi.org/project/coqui-tts/) GEPRÜFT | Code ja | ja | mittel |
| **Coqui XTTS-v2** (Modell) | Voice Cloning | "This model is licensed under [Coqui Public Model License](https://coqui.ai/cpml)." [xtts.md](https://raw.githubusercontent.com/coqui-ai/TTS/dev/docs/source/models/xtts.md). Den CPML-Text konnte ich nicht lesen (Host blockiert). Aus dem Gedächtnis: nicht-kommerziell. | **vermutlich nein** | ja | meiden |
| **Rhubarb Lip Sync** | Lippenbewegung | "Rhubarb Lip Sync is released under the MIT license ... the resulting lip sync data belongs to you alone." [LICENSE.md](https://raw.githubusercontent.com/DanielSWolf/rhubarb-lip-sync/master/LICENSE.md) GEPRÜFT | ja | Mac-Build nicht geprüft (Releases auf GitHub prüfen) | niedrig |

---

## 3) Arbeitsweg: eine Passanten-Figur von 1890

Ziel: Grundtyp "Arbeiter mit Mütze und langem Mantel". Daraus 3 bis 5 Varianten.

1. **Blender 4.2 oder neuer** installieren. MPFB2 als Add-on laden (Anleitung auf der MPFB-Seite, dort blockiert; Download auch über das GitHub-Repo).
2. **Körper erzeugen** in MPFB: Geschlecht, Alter, Größe. Für 1890 eher schmal, kleiner als heute (ca. 165 bis 172 cm Männer). Wetterhart, kein Fitnessstudio-Körper.
3. **Rig wählen.** Für einfache Posen: das Standard-Rig. Für Mocap-Clips: ein Rig, das zum Quell-Skelett passt (in den Daten gibt es Posen für ein "mixamo_unity_fk", also Mixamo-nahe Namen; Details im Add-on prüfen).
4. **Haut und Augen:** CC0-Skin aus MPFB. Stilisiert halten: Farben leicht entsättigen, weiche Schatten.
5. **Kleidung bauen.** Keine geprüfte freie 1890-Kleidung vorhanden.
   - Körper in Blender duplizieren, Kleidungsstücke aus der Körperform extrudieren (Mantel, Weste, Hose, Stiefel, Mütze).
   - Mit Shrinkwrap und Solidify eng anliegen lassen.
   - Rig übertragen mit "Automatische Gewichte" oder Datentransfer der Vertex-Gruppen.
   - Referenz nur aus gemeinfreien Fotos (Commons, Archive). Eigene Zeichnung statt Foto-Kopie.
6. **Material:** Stoff als einfaches Material. Eine Basisfarbe plus Noise-Textur. Farbe als Attribut oder Zufallswert, damit Varianten entstehen.
7. **Animation, drei Wege:**
   - a) Stehen oder warten: 2 Keyframe-Posen, Atmung als Noise-Modifier.
   - b) Gehen: Gehzyklus aus CMU (BVH, nach Prüfung der Seite) oder Mixamo-Clip (nach Prüfung der Bedingungen). In Blender importieren und auf das MPFB-Rig übertragen (Rokoko-Retargeting, MIT-Badge, oder Rigify).
   - c) Selbst keyframen: 8 Posen für einen Zyklus. Aufwand ca. 1 bis 2 Stunden pro Zyklus, dafür rechtlich sauber.
   - Als Cycle in den NLA-Editor legen. Zeitversatz pro Instanz zufällig.
8. **Sammlung bilden.** Jede Variante als Objekt in eine "Passanten"-Collection. Animation vorher "backen" oder als Armature-Instanz belassen.
9. **Crowd in Geometry Nodes:** Punkte auf einem Pfad/einer Fläche verteilen, "Instance on Points" mit "Pick Instance" aus der Collection, Zufalls-Rotation und -Größe (kleine Abweichung ±5 %), Zufallsfarbe über ein Attribut.
10. **Entfernung:** Nah (unter 15 m): volle Figur. Mittel (15 bis 40 m): Low-Poly-Version. Fern: flache Silhouette oder einfache Kapseln mit Farbe. Im 360°-Bild fallen ferne Figuren kaum auf.
11. **Rendern:** Cycles auf dem Mac mit Metal. Panorama-Kamera "Equirectangular". Wenig Samples plus Denoise. Probebild klein vorab. Nah an der Kamera (unter 3 m) bei VR-Stereo prüfen, dass Hände und Gesichter nicht auffallen.
12. **Look:** Leichter Malerei-Look mit Kantenglättung, Farbkorrektur im Compositor, weiche Schärfe. Nicht auf Fotorealismus gehen.

---

## 4) Stimmen

**Empfehlung A (Standard): Piper**
- `pip install piper-tts` (PyPI-Version 1.9.1 gesehen, GPL-3.0-or-later). Läuft laut Pip-Paket auf CPU, also auch auf dem Mac (Lauf auf Mac selbst nicht getestet).
- Hinnerk: `de_DE-thorsten-medium` (CC0). Jule: `de_DE-kerstin-medium` (CC0).
- Wichtig: Die Piper-Doku sagt, das Projekt gibt keine Lizenz auf Stimmen. Die Rechte hängen an den Trainingsdaten. "Whether a trained model is a derivative work of its training corpus is an unsettled legal question." [LICENSING.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md)
- Prüfe nach dem Download die `MODEL_CARD` neben der Stimme. Dort muss "Trained from scratch" oder ein CC0-/CC-BY-Kettenverlauf stehen. Die Kommerziell-Liste nennt "retrained in late 2026"; ältere Kopien können nicht gelten. Lade die Stimme neu.
- Klang: verständlich, aber maschinell. Für Hinnerk als Erzähler im Hintergrund okay. Für Jule im Bus eher Off-Stimme.

**Empfehlung B (besser im Ausdruck): echte Sprecher**
- Freunde oder Studierende bitten. Schriftliche Einverständniserklärung mit Nutzung "öffentlich, auch gegen Eintritt". Das ist kostenlos und rechtlich einfach.
- Aufnahme mit Handy im ruhigen Raum. Rauschen in Audacity (GPL) entfernen.

**Nicht nutzen bei Eintritt**
- F5-TTS-Modelle: CC-BY-NC. GEPRÜFT.
- Coqui XTTS-v2: CPML (nicht-kommerziell laut Gedächtnis). Coqui als Firma hat laut Gedächtnis den Betrieb eingestellt; es gibt also kaum jemanden, der eine Lizenz erteilen könnte.
- Stimmen klonen von echten Personen ohne Einwilligung. Persönlichkeitsrecht.

**Lippen (Rhubarb)**
- Rhubarb liest eine WAV-Datei plus optional Text und gibt Mundformen (A bis H, X) als Zeitliste aus. MIT, Ausgabe gehört dir. GEPRÜFT.
- In Blender: Mundformen als Shape Keys am Gesicht, per Skript die Zeitliste in Keyframes umsetzen. Nur nötig bei Nahbild.
- Bei Hinnerk von hinten und Jule nur als Stimme: nicht nötig.

---

## 5) Risiken

1. **Lizenzketten bei Stimmen.** Piper übernimmt keine Haftung für Trainingsdaten. Rechtlich offen, ob ein Modell ein Werk der Trainingsdaten ist. Nur Stimmen der Kommerziell-Liste nutzen und MODEL_CARD speichern.
2. **Nicht geprüfte Quellen.** Mixamo, CMU, Quaternius, Kenney, Poly Haven, Blender Studio, MPFB-Zusatzassets: Von hier nicht erreichbar. Alle Angaben dazu sind Gedächtnis. Vor Nutzung Lizenztext lesen, Screenshot und Datum ablegen.
3. **Mixamo-Bedingungen** können sich ändern. Adobe-ID nötig. Rohdaten nicht weitergeben. Besser eigene Gehzyklen als Hauptweg.
4. **NC-Daten schleichen sich ein.** Bandai-Namco und F5-TTS sind CC BY-NC. Nicht einbauen, auch nicht "nur zum Test", wenn das Ergebnis im Projekt landet.
5. **Community-Assets in MPFB** haben nicht automatisch CC0. Pro Asset Lizenz notieren. Eine Quellenliste im Projekt führen (Name, Link, Lizenz, Datum).
6. **CC-BY braucht Namensnennung.** Abspann oder Infotafel einplanen (z. B. für `de_DE-mls-medium`).
7. **Historische Treue.** Keine geprüfte freie 1890-Kleidung. Eigene Modelle brauchen Zeit und Gegenprüfung mit gemeinfreien Fotos. Fehler sehen Fachleute (Stadtarchiv) sofort.
8. **FreeMoCap** ist hoch im Aufwand (laut Gedächtnis Mehrkamera-Aufbau empfohlen, Einzelkamera nicht geprüft). Für 2 Hauptfiguren nicht lohnend. AGPL betrifft die Software, nicht deine Daten.
9. **Mac-Stand.** Blender 4.2+ und Cycles/Metal laufen auf Apple Silicon (Gedächtnis). Piper per pip: nicht selbst getestet. Rhubarb-Mac-Build: nicht geprüft.
10. **Look "GTA".** Vermeiden durch wenige Details, Farbpalette begrenzen, weiche Kanten, dezente Gesichter (von hinten, im Gegenlicht, im Bus als Spiegelung).
11. **Persönlichkeitsrechte** bei Fotos als Vorlage und bei realen Sprechern: schriftliche Einwilligung.
12. **GitHub-API und Hugging Face** waren eingeschränkt. Deshalb konnte ich die MPFB-Kleidungsliste und die Piper-MODEL_CARDs nicht selbst lesen.
