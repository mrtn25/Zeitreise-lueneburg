# Projektplan

## Entscheidungen

- **Zeit:** um 1590 (ca. 1587–1596), Spätblüte der Salz- und Hansestadt. Begründung: research/jahreswahl.md. 1891 bleibt als Recherche-Archiv in research/1891/.
- **Tag:** ein normaler Sonntag, 1590 wie 2035.
- **Route:** Stadttor → Hafen/Kran/Kaufhaus → Am Sande/St. Johannis → Markt/Rathaus → Saline. Lage und Wege werden noch am historischen Stadtplan geprüft.
- **Wichtig:** Der heutige Alte Kran (1797), das Kaufhaus (1741–45), die Rathausfassade (1720) und der Turm von St. Nicolai (1869–95) gab es 1590 noch nicht. Vorgänger rekonstruieren.

## Agent-Team und Modelle

Grundregel: **Opus** für Planung und Aufsicht, **Sonnet** für Schreiben, Recherche und Code, **Haiku** für einfache Such- und Listenarbeit.

| Agent | Datei | Modell | Aufgabe |
|---|---|---|---|
| Regie (Koordinator) | `regie.md` | opus | Plan, Reihenfolge, Abnahme aller Übergaben |
| Faktencheck | `faktencheck.md` | opus | Prüft Drehbuch, Figuren und Modelle gegen die Quellen |
| Recherche 1590 | `recherche-1590.md` | sonnet | Faktenblätter pro Station mit Quellen (Stadt/Bauten und Menschen/Sonntag) |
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
1b. **Recherche 1590** (läuft): Stadt und Bauten, Menschen und Sonntag, Musik und Geräusche
2. **Inhalt:** Faktencheck der Recherche → Drehbuch 1891 → Figurenbögen
3. **Prototyp:** eine Minute Fahrt über Am Sande um 1590 als 360°-Video
4. **Ausbau:** restliche Stationen, dann die Fahrt 2035
5. **Feinschliff:** Ton, Erzähler, Test auf der Brille

## Regeln für alle Agents

- Nur Fakten mit Quelle. Was unsicher ist, wird als unsicher markiert.
- Bilder und Musik nur mit klarer Lizenz (gemeinfrei, CC0, CC BY mit Nennung).
- Ergebnisse als Markdown im passenden Ordner, Quellen am Ende jeder Datei.
