# Stadtmodell um 1800: Bausteine Am Sande (Prototyp)

Stand: 13.12.2026. Erzeugt mit Sculta 0.4.6 (natives Binary). Alle Objekte: `WT=ok NM=0` (`--strict --critique`).
Die Dateien sind aus `bauen.py` (Hauskonfigurationen) und `lib_1800.sculta` (Bibliothek) erzeugt; **Hausparameter nur in `bauen.py` ändern**, dann `python3 bauen.py`.
Stand der Recherche: `research/1800/` war beim Bau noch leer. Maße stammen aus `research/1590/10-bauten-fuer-modellierer.md` und `03-am-sande-st-johannis.md` (die gotischen Giebelhäuser stehen 1800 noch), Faktencheck 1590 gilt für die Bausubstanz.

## Dateien
| Datei | Inhalt |
|---|---|
| `lib_1800.sculta` | Bibliothek (Makros, Kopf-Konzept im Dateikopf erklärt) = Stand 1590 + Barock-Variante |
| `lib_1800_katalog.*` | alle 12 Haustypen A–L nebeneinander (Übersicht) |
| `am_sande_nordseite.*`, `am_sande_suedseite.*` | je 10 Häuser, ca. 84–85 m, Boden als Halbfläche bis zur Platzmitte |
| `am_sande_gesamt.*` | beide Seiten + Boden zusammen (Prüfansicht) |
| `st_johannis_platzhalter.*` | Volumen: Hallenkirche, Westturm, Spitzhelm (108,7 m) |
| `siedehaus.*` | Siedehaus-Platzhalter der Saline |
| `markt_requisiten.*` | Holzstand mit Plane, Tisch, Körbe, Fass, Kiste (generisch) |
Zu jeder: `.sculta`, `.glb`, `.svg`, `*_iso.png`, `*_front.png`. **Beste Vorschau:** `am_sande_nordseite_front.png` (Straßenfront) und `am_sande_gesamt_iso.png`.

## Variante um 1800
- **Gotisch (unverändert gültig):** Staffelgiebel 5–7 Stufen, Blendnischen, Utluchten, Beischläge, Dielentor, schwarze Fassade Nr. 1/2, Fachwerk-OG (Typ E; Am Sande 30/52 sind um 1800 alt genug, die Form ist trotzdem generisch).
- **Barock (neu):** `vg=1` Volutengiebel (Typen K, L und Häuser n04, n06, s03; nur als Schweifprofil genähert, ohne Voluten-Zierrat), `sp=1` Zargen-/Sprossenfenster (größer, weiße Sprossen; auch an einigen gotischen Häusern). Belegt: Volutengiebel Nr. 16/22 Mitte 18. Jh.; Zargenfenster um 1800 [Recherche 1590/10]. Die Zuordnung, welches Haus barockisiert ist, ist **Annahme**.
- Nicht dabei: Ladeneinbauten/Schaufenster (19. Jh.), Putzfassaden 19. Jh.

## Belegt / geschätzt
- **Belegt:** Platz ca. 225 m lang, 30–40 m breit (hier 34 m zwischen den Fassaden; Abschnitt 85 m); unbefestigter Sandboden; Staffelgiebel, Utluchten (Vorsprung 1,2–1,5 m), Beischlag mit Wangen und Wappen, Backstein, Ziegeldach, Schütting Nr. 1 (1548, 3 Geschosse, 7 Staffeln, 2 Utluchten, Terrakotten, schwarz), Nr. 2 (1548, 4 Geschosse, 5 Staffeln, Spitzbogenluken); St. Johannis: Hallenkirche, Westturm, 108,7 m.
- **Geschätzt:** alle übrigen Maße (Breiten 5–10,4 m, Tiefen 16–26 m, EG 4,4–4,9 m, OG 2,7–3,1 m, Dachneigung 54 Grad, Fenster 0,85 × 1,35 m, Fugen 0,3 m), Kirchenmaße außer Turmhöhe, Siedehaus 9 × 16 m, Marktstände.
- **Unsicher:** Schütting schwarz glasiert oder gestrichen (Faktencheck Nr. 32); Zuordnung Nr. 1 nördlich/Nr. 2 südlich; Fugennetz (nur als Farbe, nicht als Geometrie); Bleiverglasung (Option `bv`); Fenstergrößen.
- **Abweichungen vom Faktencheck:** keine. Die Barock-Variante ist neu durch die Zeitumstellung.

## Grenzen
- Sculta zählt max. 2048 Makroaufrufe und 8192 Komprehension-Schritte pro Datei und kennt weder Listenindizes noch verschachtelte Komprehensionen. Darum arbeiten die Teile mit globalen Parametern und einem vorgerechneten Haus-Kopf. Eine Datei trägt ca. 20 Häuser.
- Häuser sind massive Blöcke, keine Innenräume; Dächer glatt (keine Ziegel, Gauben, Schornsteine); keine Texturen/UVs; Glas undurchsichtig; Giebel- und Fensterformen polygonal.
- Brunnen Am Sande, Pflaster in Randstreifen, Gefälle zur Johanniskirche und St. Johannis in der Platzszene sind nicht eingebaut. Die Kirche liegt in eigener Datei (Westfront Turm bei x=0, Achse +x); in der Platzszene muss sie am Ostende (x≈225, Platzachse y=0) eingesetzt werden. Der Abschnitt reicht von x=0 (Westende) bis ca. 85 m.
- Der Alte Kran (1797) ist nicht gebaut (Regie: nicht nötig, steht heute noch als Scan-Vorlage).

## Blender: nächste Schritte
GLB importieren (Y-up, Skalierung anwenden), Ziegel/Putz/Sandstein/Holz/Dach als Foto- oder prozedurale Materialien (Objekt-/Box-Mapping, Fugennetz für `ziegel_schwarz_glasiert` per Textur), Glas ersetzen, Haus-Details (Ziegelreliefs, Voluten, Ladenluken-Gerät, Schornsteine) ergänzen, leichte Schiefstellung einzelner Häuser, Platz mit Pflaster/Pfützen/Brunnen, Marktstände und Figuren, Licht/Himmel, Panorama-Kamera entlang Kutschweg. Kamera/Position nach `drehbuch/` (Datei lag beim Bau nicht vor).
