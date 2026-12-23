# Menschen für Am Sande 2035

19 Figuren als GLB mit Skelett und Bewegungsschleife, gebaut von `menschen_bauen.py`. Rollen und Farben folgen `figuren/2035/passanten-saline-und-sande.md` (Leinen, Indigo, Rost, Senf, kein Grün, keine Marken).

| Bewegung | Figuren |
|---|---|
| gehen | spaziergaengerin, spaziergaenger, passantin, passant, mutter, kind |
| stehen | aelterer_herr (zeigt auf den Turm), enkelin, gespraech_1, gespraech_2, gaertner |
| sitzen | gast_1 bis gast_4 |
| liegen | liegend_1, liegend_2 |
| Rad fahren | radfahrerin, radfahrer |

## Herkunft und Lizenz

- Körper, Haut, Haare, Schuhe, Hüte und Kleiderschnitte: MakeHuman und Community-Pakete, **CC0 1.0**. Bezogen als Datenpaket `ara3d-data` 1.4.0 von npm, laut dessen `assets/LICENSE.txt` von Data Collection AB, Joel Palmius, Jonas Hauquier, Margaret Toigo, Elvaerwyn, culturalibre, RehmanPolanski, aethelraed, mindfront und wdg freigegeben. Namensnennung ist nicht nötig.
- Bewegungen, Fahrrad, Tasche und Tasse: selbst gebaut. Es steckt kein Motion Capture darin.
- Es sind erfundene Personen, keine Scans.

## Neu bauen

Nur nötig, wenn Figuren geändert werden sollen. Besetzung, Farben und Haltung stehen unten in `menschen_bauen.py`.

```
curl -L https://registry.npmjs.org/ara3d-data/-/ara3d-data-1.4.0.tgz | tar xz
Blender -b -P menschen_bauen.py -- --daten package/assets --nur gast_1
```

## Grenzen

- Für mittlere Entfernung gedacht. Ab etwa 3 m Nähe sieht man glatte Stoffe, starre Gesichter und einzelne Stellen, an denen Haut durch den Kragen kommt.
- Beim Rad drehen sich Räder und Pedale nicht mit, nur die Beine bewegen sich.
