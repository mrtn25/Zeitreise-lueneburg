# Projektplan

## Entscheidungen

- **Zeit:** um 1800 (ca. 1798–1805). Gründe: Das Rathaus hat schon seine heutige Barockfassade (1720), Kaufhaus (1741–45) und der heutige Alte Kran (1797) stehen und sind in Betrieb, die Saline siedet (bis 1980). Viele Bauten stehen heute noch und können als Vorlage gescannt werden.
- **Jahr und Tag (Vorschlag Recherche):** **1802, Spätsommer, ein normaler Markttag** (kein Michaelismarkt). Welche Wochentage Markttage waren, ist nicht belegt; angenommen Mittwoch oder Samstag. Markt Am Sande und auf dem Marktplatz vor dem Rathaus, ruhigere Abschnitte davor und danach.
- **Start und Ziel (verbindlich, beide Fahrten):** das Gebäude **Katzenstraße 1a** (alte Musikschule, heute Utopia Lüneburg). Man tritt aus diesem Gebäude und ist in der anderen Zeit, 1802 oder 2035. Das gilt auch fürs Drehbuch. Baujahr des heutigen Hauses nicht gefunden; 1802 stand dort vermutlich ein Vorgängerbau, dessen Form unbekannt ist (research/1800/00-route.md). Nachfrage beim Stadtarchiv offen.
- **Route (Entwurf, karte/):** eine Runde ab und bis Utopia: Katzenstraße → Saline (Stichfahrt) → Grapengießerstraße → Am Sande nach Osten, Blick auf St. Johannis → Am Berge → Hafen mit Stintmarkt, Altem Kran und Kaufhaus (Stichfahrt) → An den Brodbänken → Markt und Rathaus (Finale) → Große Bäckerstraße → Utopia. Ca. 2,6 km. Die Richtung über Am Sande folgt dem Zukunftsbild (Blick nach Osten). Umkehrbar, falls gewünscht.
- **Zukunftsfahrt: 2035.** Man fährt nicht Kutsche, sondern in einem **futuristischen autonomen Bus**, gleiche Runde. Die Stadt ist **sehr fahrradfreundlich**: Radspuren, viele Radfahrende, kaum Autos.
- **Zukunftsbild:** "Lüneburg 2045" (Reinventing Society & Render Vision, CC BY-NC-SA 4.0) wird Am Sande lebendig, im Film als Stand 2035. Analyse: research/2035/03-zukunftsbild-am-sande.md. Lizenz NC: für kommerzielle Nutzung Erlaubnis nötig.
- **Frühere Stände:** 1891 (research/1891/) und 1590 (research/1590/, mit Faktencheck; drehbuch/ und figuren/ dort nur angefangen) bleiben als Archiv. Die Bauten-Recherche 1590 hilft weiter, weil die gotischen Giebelhäuser um 1800 noch stehen.

## Agent-Team und Modelle

Grundregel: **Opus** für Planung und Aufsicht, **Sonnet** für Schreiben, Recherche und Code, **Haiku** für einfache Such- und Listenarbeit.

| Agent | Datei | Modell | Aufgabe |
|---|---|---|---|
| Regie (Koordinator) | `regie.md` | opus | Plan, Reihenfolge, Abnahme aller Übergaben |
| Faktencheck | `faktencheck.md` | opus | Prüft Drehbuch, Figuren und Modelle gegen die Quellen |
| Recherche 1800 | `recherche-1800.md` | sonnet | Faktenblätter pro Station mit Quellen (Stadt/Bauten und Menschen/Markttag) |
| Recherche 2035 | `recherche-2035.md` | sonnet | Reale Zukunftspläne der Stadt + plausible Utopie |
| Drehbuch | `drehbuch.md` | sonnet | Szenen mit Zeitangaben, Erzähltext, Dialoge |
| Figuren | `figuren.md` | sonnet | Figurenbögen + Prompts für Bild-zu-3D |
| Stadtmodell | `stadtmodell.md` | sonnet | Gebäude/Requisiten mit Sculta → GLB (ein Agent pro Abschnitt) |
| Kamera & Licht | `kamera-licht.md` | sonnet | Kutschenweg, Tageszeit, Licht, 360°-Rendering |
| Zusammenbau | `zusammenbau.md` | sonnet | Szene montieren, rendern, auf der Brille testen |
| Musik & Ton | `musik-ton.md` | haiku | Gemeinfreie Musik und CC0-Geräusche finden |
| Sprecher | `sprecher.md` | haiku | Erzähltext für TTS aufbereiten, Aussprache, Timing |

## Phasen

1. **Grundlagen** (erledigt): Recherche 1891 (Archiv), Recherche 2035, Sculta-Test, Jahreswahl
1b. **Recherche 1590** (erledigt, Faktencheck: bedingt freigegeben)
1c. **Umstellung auf 1802, Markttag** (läuft): Recherche 1800, danach Faktencheck
2. **Inhalt:** Drehbuch und Figuren 1800, Bausteine für den Prototyp Am Sande
3. **Prototyp:** eine Minute Fahrt über den Markt Am Sande um 1800 als 360°-Video
4. **Ausbau:** restliche Stationen, dann die Fahrt 2035
5. **Feinschliff:** Ton, Erzähler, Test auf der Brille

## Regeln für alle Agents

- Nur Fakten mit Quelle. Was unsicher ist, wird als unsicher markiert.
- Bilder und Musik nur mit klarer Lizenz (gemeinfrei, CC0, CC BY mit Nennung).
- Ergebnisse als Markdown im passenden Ordner, Quellen am Ende jeder Datei.
