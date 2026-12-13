# Bauumfang: nur der Sichtkorridor der Route

Stand 13.12.2026 (Regie). Gebaut wird nicht die ganze Stadt, sondern nur, was man von der Kutsche bzw. vom Bus aus sieht. Die Route steht in karte/route.json.

## Regel

1. **Straßen der Route, beide Seiten:** Fassaden der Häuser, an denen man vorbeifährt, plus Dächer, soweit sichtbar. Keine Innenräume (Ausnahme: Raum R, das Klassenzimmer im Schulhaus, und der Flur bis zum Portal).
2. **Einmündungen:** jede Seitenstraße, an der man vorbeifährt, etwa 20 bis 30 m tief (in 360° schaut man hinein). Dahinter eine einfache Kulisse.
3. **Plätze:** Am Sande, Markt, Stintmarkt und Lambertiplatz vollständig rundum, weil man dort hält oder wendet.
4. **Fernsicht:** hohe Bauten, die man über die Dächer sieht, als vereinfachte Silhouetten: St. Johannis, Rathausturm, St. Nicolai (1890 ohne fertigen Turm), Wasserturm nur 2035, Kran, Kaufhaus, Rauch der Saline 1890.
5. **Hintergrund:** Himmel und ferne Dächer als Panorama, keine Geometrie.

## Was das je Fahrt heißt

| Fahrt | Grundlage | Was gebaut wird |
|---|---|---|
| 1890 | Scan der heutigen Route (Gaussian Splatting oder Photogrammetrie) | Rückbau im Korridor: moderne Schilder, Schaufenster, Laternen, Poller, Markierungen entfernen; ergänzen, was 1890 anders war (Saline-Siedehäuser, Gaslaternen, Pflaster, Fassaden vor dem Umbau). Liste: research/1890/10-bauten-fuer-modellierer.md und research/1890/faktencheck.md ("nicht zeigen"). |
| 2035 | 360°-Aufnahme der heutigen Route | Fast nichts bauen: nur VFX-Ergänzungen (Bus, Grün, Radspuren, Wasserlauf, Riesenrad, Solar auf Dächern). Autos und Schilder entfernen. |

## Straßen im Korridor (Reihenfolge der Fahrt)

1. Katzenstraße (Schulhaus/Utopia, Feuerwache 1888, Nr. 2)
2. Neue Sülze, Salzstraße bis Lambertiplatz und Saline (Stichfahrt hin und zurück)
3. Grapengießerstraße
4. Am Sande (ganzer Platz, Blick nach Osten auf St. Johannis)
5. Am Berge
6. Am Stintmarkt, Blick über die Ilmenau auf Alten Kran und Kaufhaus (Stichfahrt)
7. An den Brodbänken
8. Am Markt (ganzer Platz mit Rathaus und Lunabrunnen)
9. Große Bäckerstraße zurück zur Katzenstraße

Länge der Route etwa 2,6 km, davon zwei Stichfahrten. Grob geschätzt [S] liegen 250 bis 350 Hausfassaden im Korridor; die meisten stehen heute noch und kommen aus dem Scan.

## Reihenfolge der Arbeit

1. Machbarkeitsprobe: nur Am Sande (eine Minute Film).
2. Danach Station für Station in der Reihenfolge der Fahrt.
3. Sculta nur für Blockouts und für Bauten, die es heute nicht mehr gibt (Siedehäuser und Schornstein der Saline 1890, St. Nicolai ohne fertigen Turm); Feinarbeit in Blender. St. Lamberti ist 1890 schon abgerissen und wird nicht gebaut.
