# Häuser für Am Sande 2035 (3D Builds)

Häuser nach der Vorlage und dem Foto von heute (`assets/referenz/zukunft/`), modelliert in Claudes Artefakt-Typ "3D Builds" und als GLB in die Szene übernommen.

| Datei | Inhalt |
|---|---|
| `am-sande-NN.glb` | Haus NN in Metern, Ursprung Mitte der Fassade am Boden. `101` ist Grapengießerstraße 1 |
| `am-sande-NN.json` | Angaben für die Szene: Breite, Baustoffe, Fenster, Blumenkästen, Solarflächen, Wandgrün |
| `am-sande-6/`, `-8/`, `-9/`, `-54/` | Quelltexte der einzeln gebauten Häuser (Partdown, Maße in mm) |
| `haeuser.py`, `bauen.py` | Maße aller übrigen Häuser und der Generator, der daraus Partdown und JSON schreibt |
| `nach_glb.py` | macht aus dem Export von 3D Builds die GLB |

Zum Drehen und Ändern (zunächst nur für den Besitzer sichtbar):

- Am Sande 8 mit Glashaus: https://claude.ai/artifact/XnxekWrCoKPwQPZhdq6aDg
- Am Sande 6, 9 und 54: https://claude.ai/artifact/4cebANfWVMKV5XQ3SMd1ES
- Am Sande 10 bis 16 und 50 bis 53: https://claude.ai/artifact/4VwTE3eLLfTHbw4xQNwyb9

## Wie genau die Häuser sind

- **Aus Foto und Vorlage gemessen:** 6, 8, 9, 10, 11, 12, 13, 15, 16, 50, 51, 52, 53, 54. Die Fassaden wurden entzerrt, die Breiten stützen sich auf LoD2. Verdeckte Teile sind ergänzt [S].
- **Geschätzt [S]:** 1, 5, 17 bis 22, 24, 26 bis 30, 44 bis 49 und Grapengießerstraße 1. Auf den Bildern sind sie nur wenige Punkte groß. Größe und Dachform kommen aus LoD2, die Einteilung der Fassade ist plausibel, aber nicht belegt.
- **Noch die einfache Fassade aus dem Baukasten:** unter anderem 2, 3, 4, 25, 31 bis 33 und 40 bis 43.

Die Modelle sind für das Bild gemacht und keine Bauplanung.

## Weg nach Blender

1. Einzeln gebautes Haus: Modell in 3D Builds ändern, mit der Kommandozeile `--built alles.json` exportieren. Übrige Häuser: Maße in `haeuser.py` ändern, der Generator schreibt den Projektordner für 3D Builds und die JSON.
2. `python3 nach_glb.py alles.json am-sande-9.glb h9_`. Der dritte Wert wählt bei mehreren Häusern in einem Modell die Teile eines Hauses aus.
3. `prototyp/am-sande/haeuser_2035.py` lädt GLB und JSON, ordnet jedem Objekt nach dem Namen ein Material zu und setzt Innenräume, Gardinen und Pflanzen dazu. Bewegt sich das Glashaus, dort `GLAS_Y` und `GLAS_Z` anpassen.

Die Seite selbst exportiert auch STEP, STL und 3MF. Ziegel, Glas und Pflanzen kommen immer aus der Blender-Szene, denn 3D Builds kennt nur einfarbige Teile.
