# Häuser für Am Sande 2035 (3D Builds)

Häuser nach der Vorlage und dem Foto von heute (`assets/referenz/zukunft/`), modelliert in Claudes Artefakt-Typ "3D Builds" und als GLB in die Szene übernommen.

| Datei | Inhalt |
|---|---|
| `am-sande-8.glb` | Am Sande 8: großer Stufengiebel mit Erker und Kranbalken, kleines Backsteinhaus daneben, Glashaus mit Gründach auf dessen Dach. 22 Objekte, Meter, Ursprung Mitte des großen Giebels am Boden |
| `am-sande-8/*.part.txt`, `main.asm.txt` | Quelltext des Modells (Partdown, Maße in mm) |
| `nach_glb.py` | macht aus dem Export von 3D Builds die GLB |

Zum Drehen und Ändern: https://claude.ai/artifact/XnxekWrCoKPwQPZhdq6aDg (zunächst nur für den Besitzer sichtbar)

Die Maße sind aus dem Foto geschätzt [S], gestützt auf die Hausbreite aus LoD2 (16,4 m) und den First von Nr. 9. Das Modell ist für das Bild gemacht und keine Bauplanung.

## Weg nach Blender

1. Modell in 3D Builds ändern, dort mit der Kommandozeile `--built alles.json` exportieren.
2. `python3 nach_glb.py alles.json am-sande-8.glb`
3. `prototyp/am-sande/haeuser_2035.py` lädt die GLB, ordnet jedem Objekt nach dem Namen ein Material zu und setzt Innenräume, Gardinen und Pflanzen dazu. Bewegt sich das Glashaus, dort `GLAS_Y` und `GLAS_Z` anpassen.

Die Seite selbst exportiert auch STEP, STL und 3MF. Ziegel, Glas und Pflanzen kommen immer aus der Blender-Szene, denn 3D Builds kennt nur einfarbige Teile.
