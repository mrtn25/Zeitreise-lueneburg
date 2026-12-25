# Häuser für Am Sande 2035 (3D Builds)

Häuser nach der Vorlage und dem Foto von heute (`assets/referenz/zukunft/`), modelliert in Claudes Artefakt-Typ "3D Builds" und als GLB in die Szene übernommen.

| Datei | Inhalt |
|---|---|
| `am-sande-NN.glb` | Haus NN in Metern, Ursprung Mitte der Fassade am Boden. `101` ist Grapengießerstraße 1 |
| `am-sande-NN.json` | Angaben für die Szene: Breite, Baustoffe, Fenster, Blumenkästen, Solarflächen, Wandgrün |
| `am-sande-6/`, `-8/`, `-9/`, `-54/` | Quelltexte der einzeln gebauten Häuser (Partdown, Maße in mm) |
| `st-johannis-turm.glb`, `.json` | eine Turmseite von St. Johannis mit Schallöffnungen, Fries, Rosette und Uhr. Blender stellt sie an alle vier Seiten |
| `haeuser.py`, `bauen.py` | Maße aller übrigen Häuser und der Generator, der daraus Partdown und JSON schreibt |
| `nach_glb.py` | macht aus dem Export von 3D Builds die GLB |

Zum Drehen und Ändern (zunächst nur für den Besitzer sichtbar):

- Am Sande 8 mit Glashaus: https://claude.ai/artifact/XnxekWrCoKPwQPZhdq6aDg
- Am Sande 6, 9 und 54: https://claude.ai/artifact/4cebANfWVMKV5XQ3SMd1ES
- Am Sande 10 bis 16 und 50 bis 53: https://claude.ai/artifact/4VwTE3eLLfTHbw4xQNwyb9
- Turmseite von St. Johannis: https://claude.ai/artifact/MvvkNAeyoYeAY15imq7Ebe

## Wie genau die Häuser sind

- **Aus Foto und Vorlage gemessen:** 6, 8, 9, 10, 11, 12, 13, 15, 16, 50, 51, 52, 53, 54. Die Fassaden wurden entzerrt, die Breiten stützen sich auf LoD2. Verdeckte Teile sind ergänzt [S].
- **Nach Foto und Vorlage gegliedert, Maße aus LoD2:** 27 bis 30 am Platzende und der Turm von St. Johannis (Traufe 44,9 m, Giebelspitze 63,5 m). Die Zeichnung von Rosette, Uhr und Fries folgt der Vorlage.
- **Geschätzt [S]:** 1, 5, 17 bis 22, 24 bis 26, 31 bis 33, 38, 40 bis 49 und Grapengießerstraße 1. Auf den Bildern sind sie klein oder verdeckt. Größe und Dachform kommen aus LoD2, die Einteilung der Fassade ist plausibel, aber nicht belegt. Ladenschilder, Ausleger, Maueranker und Schornsteine sind Zutaten (`schmuck()`).
- **Nr. 23:** Putzfassade von 1881 mit Dreiecksgiebel (`research/1890/02-am-sande-st-johannis.md`), Einteilung geschätzt. In LoD2 steckt das Haus im selben Gebäude wie Nr. 22, daher `teil_von` in der JSON.
- **Noch die einfache Fassade aus dem Baukasten:** 2, 3 und 4 am Westende sowie die Seitenstraßen.

Die Modelle sind für das Bild gemacht und keine Bauplanung.

## Weg nach Blender

1. Einzeln gebautes Haus: Modell in 3D Builds ändern, mit der Kommandozeile `--built alles.json` exportieren. Übrige Häuser und Turm (Nummer 200): Maße in `haeuser.py` ändern, der Generator schreibt den Projektordner für 3D Builds und die JSON.
2. `python3 nach_glb.py alles.json am-sande-9.glb h9_`. Der dritte Wert wählt bei mehreren Häusern in einem Modell die Teile eines Hauses aus.
3. `prototyp/am-sande/haeuser_2035.py` lädt GLB und JSON, ordnet jedem Objekt nach dem Namen ein Material zu und setzt Innenräume, Gardinen und Pflanzen dazu. Bewegt sich das Glashaus, dort `GLAS_Y` und `GLAS_Z` anpassen.

Die Seite selbst exportiert auch STEP, STL und 3MF. Ziegel, Glas und Pflanzen kommen immer aus der Blender-Szene, denn 3D Builds kennt nur einfarbige Teile.
