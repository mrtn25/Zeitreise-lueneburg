# Projektplan

## Entscheidungen

- **Zeit:** um 1800 (ca. 1798–1805). Gründe: Das Rathaus hat schon seine heutige Barockfassade (1720), Kaufhaus (1741–45) und der heutige Alte Kran (1797) stehen und sind in Betrieb, die Saline siedet (bis 1980). Viele Bauten stehen heute noch und können als Vorlage gescannt werden.
- **Jahr und Tag:** **1890, Spätsommer, ein normaler Markttag**, Vorschlag Faktencheck: **Mittwoch, 27. August 1890**. Faktencheck: research/1890/faktencheck.md (bedingt freigegeben); wo er von den Faktenblättern abweicht, gilt der Faktencheck. Grund: Das Startgebäude (Schulbau 1877/78) steht dann schon und ist eine Schule, die Saline siedet noch. Das Salz fährt seit der Bahn (1847) vor allem per Zug, der Alte Kran ist seit etwa 1860 außer Betrieb. Auf der Ilmenau fahren aber noch Kähne mit Salz, Kalk, Torf und Baustoffen, der Ilmenaukanal (1886–89) ist neu. Die Saline hat ihren Gleisanschluss beschlossen und vermessen (1888/89), gebaut wird er erst 1891. Recherche: research/1890/ (läuft); Grundlagen aus research/1800/ (Bauten, Saline) und research/1891/ (Archiv). Frühere Stände 1590, 1802 und 1835 bleiben als Archiv.
- **Start und Ziel (verbindlich, beide Fahrten):** das Gebäude **Katzenstraße 1a** (heute Utopia Lüneburg; Schulbau 1877/78 von Stadtbaumeister Maske, später Jugendzentrum). Man tritt aus diesem Haus und ist in der anderen Zeit: 1890 tritt man aus einer Schule, und die Kutsche wartet; 2035 aus dem Utopia, und der autonome Bus wartet. Das gilt auch fürs Drehbuch (Quelle: research/1800/00-route.md, Nachtrag).
- **Route (Entwurf, karte/):** eine Runde ab und bis Utopia: Katzenstraße → Saline (Stichfahrt) → Grapengießerstraße → Am Sande nach Osten, Blick auf St. Johannis → Am Berge → Hafen mit Stintmarkt, Altem Kran und Kaufhaus (Stichfahrt) → An den Brodbänken → Markt und Rathaus (Finale) → Große Bäckerstraße → Utopia. Ca. 2,6 km. Die Richtung über Am Sande folgt dem Zukunftsbild (Blick nach Osten). Umkehrbar, falls gewünscht.
- **Zukunftsfahrt: 2035.** Man fährt nicht Kutsche, sondern in einem **futuristischen autonomen Bus**, gleiche Runde. Die Stadt ist **sehr fahrradfreundlich**: Radspuren, viele Radfahrende, kaum Autos.
- **Zukunftsbild:** "Lüneburg 2045" (Reinventing Society & Render Vision, CC BY-NC-SA 4.0) wird Am Sande lebendig, im Film als Stand 2035. Analyse: research/2035/03-zukunftsbild-am-sande.md. Lizenz NC: für kommerzielle Nutzung Erlaubnis nötig.
- **Erlebnis vor Ort (verbindlich):** ein durchgehendes immersives Erlebnis im Utopia: Ankommen im echten Raum, Übergang in VR (Klassenzimmer 1890 im selben Haus), Fahrt 1890, Utopia 2035 mit Gründerteams, Fahrt 2035, Rückkehr in den echten Raum, Nachklang. Eine **Erzählfigur aus 2035** führt durch das Ganze und ersetzt die Busstimme. Details: konzept/erlebnis.md.
- **Erzählweise 2035 (verbindlich):** normativ. 2035 ist einfach so, ohne Relativieren: begrünt, komplett erneuerbar, Maßnahmen nach GermanZero umgesetzt, KI selbstverständlich im Alltag. Kurz erzählt wird, wie es dazu kam: Naturkatastrophen als prägende Präzedenzfälle, schnellere Entscheidungen, weniger Bürokratie, geänderte Denkmalschutzregeln für Solar und Grün. Niemand staunt über die eigene Gegenwart (kein "Der Bus hat kein Lenkrad!"). Intern bleibt markiert, was real, geplant oder erfunden ist (research/2035/05-normative-zukunft.md).
- **Erzählfigur 2035:** eine Studentin der Leuphana aus dem Jahr 2035, die im Utopia gründet. Name im Drehbuch: Jule Harms, 22. Studiengang: **B.Sc. Transformation & KI** (erfundener Studiengang 2035, aufgebaut auf realen Leuphana-Angeboten Nachhaltigkeitswissenschaft und KI). Begründung: 2035 macht KI die Datenarbeit; Menschen lernen, was gebaut werden soll, wie man abwägt und es mit anderen umsetzt.
- **Produktionsweg (Vorschlag):** möglichst gefilmt statt animiert. Menschen vor Greenscreen gefilmt und als Videoflächen in die Blender-Welt gesetzt; Stadt aus Scans (Gaussian Splatting/Photogrammetrie); Fahrt 2035 auf echten 360°-Aufnahmen der heutigen Route mit VFX; Utopia 2035 im echten Utopia gefilmt; Ausgabe als 360°-Stereo-Video. Details: konzept/erlebnis.md.
- **Frühere Stände:** 1891 (research/1891/) und 1590 (research/1590/, mit Faktencheck; drehbuch/ und figuren/ dort nur angefangen) bleiben als Archiv. Die Bauten-Recherche 1590 hilft weiter, weil die gotischen Giebelhäuser um 1800 noch stehen.

## Agent-Team und Modelle

Grundregel: **Opus** für Planung und Aufsicht, **Sonnet** für Schreiben, Recherche und Code, **Haiku** für einfache Such- und Listenarbeit.

| Agent | Datei | Modell | Aufgabe |
|---|---|---|---|
| Regie (Koordinator) | `regie.md` | opus | Plan, Reihenfolge, Abnahme aller Übergaben |
| Faktencheck | `faktencheck.md` | opus | Prüft Drehbuch, Figuren und Modelle gegen die Quellen |
| Recherche 1890 | `recherche-1890.md` | sonnet | Faktenblätter pro Station mit Quellen (Stadt/Bauten und Menschen/Markttag) |
| Recherche 2035 | `recherche-2035.md` | sonnet | Reale Zukunftspläne der Stadt + plausible Utopie |
| Drehbuch | `drehbuch.md` | sonnet | Szenen mit Zeitangaben, Erzähltext, Dialoge |
| Figuren | `figuren.md` | sonnet | Figurenbögen + Prompts für Bild-zu-3D |
| Stadtmodell | `stadtmodell.md` | sonnet | Gebäude/Requisiten mit Sculta → GLB (ein Agent pro Abschnitt) |
| Kamera & Licht | `kamera-licht.md` | sonnet | Kutschenweg, Tageszeit, Licht, 360°-Rendering |
| Zusammenbau | `zusammenbau.md` | sonnet | Szene montieren, rendern, auf der Brille testen |
| Musik & Ton | `musik-ton.md` | haiku | Gemeinfreie Musik und CC0-Geräusche finden |
| Sprecher | `sprecher.md` | haiku | Erzähltext für TTS aufbereiten, Aussprache, Timing |

## Phasen

1. **Grundlagen** (erledigt): Referenzen, Recherche 1890 (Stadt, Bauten, Menschen) mit Faktencheck (bedingt freigegeben), Recherche 2035 inkl. normativer Zukunft, Startgebäude geklärt (Schulbau 1877/78), Routenkarte, Sculta-Test, Bus 2035 als Rohmodell. Archiv: 1590, 1802, 1835.
2. **Inhalt** (läuft): Drehbuch Version 2 (erledigt: Ablauf A bis G, Fahrt 1890, Fahrt 2035 mit Jule, Drehliste). Offen: Faktencheck über das Drehbuch, Besetzungs- und Kostümbögen, Musik und Ton 1890/2035, Faltblatt mit "real, geplant, erfunden", Drehbuch Version 3.
3. **Machbarkeitsprobe** (als Nächstes): eine Minute Am Sande in beiden Zeiten als 360°-Video auf der Brille. Heutige 360°-Aufnahme Am Sande, Scan weniger Fassaden, Greenscreen-Test mit ein bis zwei Darstellern, Zusammenbau in Blender. Ziel: zeigen, dass der gefilmte Weg realistisch aussieht, und Aufwand schätzen.
4. **Vorbereitung der Produktion:** Partner und Rechte (Utopia, Reinventing Society/Render Vision für das Zukunftsbild, Stadtarchiv und Museum für Fotos um 1890), Finanzierung und Förderung, Drehgenehmigungen, Besetzung, Kutsche und Pferde, Technikwahl (Brille, Player mit Passthrough).
5. **Produktion:** Drehs nach drehbuch/05-drehliste.md, Scans der Route und des Raums, 3D-Rückbau 1890, VFX 2035, Ton.
6. **Zusammenbau und Test vor Ort:** Schnitt, 360°-Stereo-Render, räumlicher Ton, Probeläufe im Utopia mit Testgruppen, Feinschliff.

## Regeln für alle Agents

- Nur Fakten mit Quelle. Was unsicher ist, wird als unsicher markiert.
- Bilder und Musik nur mit klarer Lizenz (gemeinfrei, CC0, CC BY mit Nennung).
- Ergebnisse als Markdown im passenden Ordner, Quellen am Ende jeder Datei.
