# Das Erlebnis im Utopia: Ablauf und Produktionsweg

Stand 13.12.2026 (Regie, nach Vorgabe der Auftraggeberin). Ziel: keine einzelne VR-Fahrt, sondern ein durchgehendes, immersives Erlebnis vor Ort im Utopia Lüneburg (Katzenstraße 1a). Der echte Raum, die VR-Szenen und die Erzählfigur aus der Zukunft gehen sauber ineinander über.

## 1. Ablauf (Vorschlag, ca. 35–40 Minuten)

| Teil | Ort | Was passiert | Dauer [S] |
|---|---|---|---|
| A Ankommen | echter Raum im Utopia | Begrüßung, kurze Einführung zu Lüneburg, Salz und Utopia. Die **Erzählfigur aus 2035** meldet sich zuerst als Videobotschaft auf einem Bildschirm oder einer Wand ("Ich komme aus dem Jahr 2035 und arbeite hier, in diesem Haus"). | 5–8 min |
| B Übergang | echter Raum → VR | Brille auf. Zuerst sieht man den **echten Raum** (Passthrough oder 3D-Scan desselben Raums), dann verwandelt er sich: Die Wände werden zum **Klassenzimmer von 1890** in genau diesem Haus (hellgraue Leimfarbe, braune Türen, belegt im Untersuchungsbericht 2022). Bewusst kurz, man geht gleich hinaus. Raum: das ehemalige Klassenzimmer, heute vermutlich der leise oder laute Coworking-Raum. | ca. 40 s |
| C Fahrt 1890 | VR | Aus der Schultür in die Kutsche, Kutscher Hinnerk erzählt die Runde (Drehbuch 01). | ca. 9 min |
| D Sprung nach 2035 | VR | Zurück am Haus. Die Tür öffnet sich ins **Utopia 2035**: Menschen gründen, brainstormen, bauen Prototypen, Startups an Tischen und Wänden voller Ideen. Hier trifft man die **Erzählfigur aus 2035 persönlich**. Sie nimmt einen mit in den autonomen Bus. | 2–3 min |
| E Fahrt 2035 | VR | Dieselbe Runde im Bus, die Erzählfigur sitzt mit im Bus und erzählt (Drehbuch 02). Am Sande wird das Zukunftsbild lebendig. | ca. 9 min |
| F Rückkehr | VR → echter Raum | Der Bus hält am Utopia, man geht hinein, das Bild wird wieder zum echten Raum von heute. Brille ab. | 1 min |
| G Nachklang | echter Raum | Frage der Erzählfigur: "Was würdest du hier bauen?" Ideenwand, Karten, Bezug zu Utopia als Gründungszentrum. Das Zukunftsbild "Lüneburg 2045" stammt von Reinventing Society (Zentrum für Realutopien, Berlin) und Render Vision. | 5–10 min |

Sitzmöbel im echten Raum: eine Bank, die zugleich Kutschbank und Busbank ist (gleiche Sitzhöhe in beiden Fahrten), eventuell mit leichter Bewegung oder Vibration. Ton über Kopfhörer, räumlich (Ambisonics).

## 2. Erzählfiguren

- **1890: Kutscher Hinnerk** (wie bisher), fährt und erzählt in der Welt von 1890.
- **Rahmen und 2035: eine Studentin der Leuphana aus dem Jahr 2035**, die im Utopia ein Startup gründet (Studiengang mit KI-Schwerpunkt, siehe PLAN.md). Sie begrüßt in Teil A per Video, trifft einen in Teil D persönlich, fährt in Teil E im Bus mit und verabschiedet in Teil G. Sie ersetzt die Busstimme "Lune" als Erzählerin. Der Bus darf weiter kurze Hinweistöne oder Sätze haben.
- Sie erzählt **normativ**: 2035 ist einfach so. Was real, geplant oder erfunden ist, steht nur intern im Drehbuch (Zeile "Belege/Status").

## 3. Produktionsweg: gefilmt statt "Spielegrafik"

Ziel: Es soll wie Film aussehen, nicht wie ein Computerspiel. Der Spiele-Look entsteht vor allem durch künstlich animierte Menschen und gebaute, glatte Häuser. Deshalb:

### Menschen werden gefilmt
- Schauspieler und Komparsen werden **vor Greenscreen gefilmt** und als Videoflächen ("Cards" mit Transparenz) in die 3D-Welt in Blender gesetzt. Das ist ein übliches Verfahren im VFX-Bereich und wirkt viel echter als animierte 3D-Figuren.
- Licht, Kamerahöhe und Blickwinkel beim Dreh müssen zur 3D-Szene passen (vorher in Blender planen: Sonnenstand, Abstand, Höhe).
- **Nahe Figuren** (Kutscher direkt vorne, Erzählfigur im Bus) sind am schwierigsten, weil man sie in Stereo und aus der genauen Sitzposition braucht: Dreh auf einer **echten Kutschbank bzw. Busbank vor Greenscreen**, Kamera an der Position des Fahrgasts.
- Für Figuren, um die man sich herumbewegen kann, wäre später volumetrisches Video möglich (Schritt für Version 2).

### Die Stadt kommt aus echten Aufnahmen
- Lüneburgs Altstadt steht größtenteils noch. Die Häuser werden **gescannt** (Drohne und Kamera → Gaussian Splatting oder Photogrammetrie). Das wirkt fotoecht.
- **2035:** Die Route wird heute mit einer **360°-Kamera** abgefahren, im Schritttempo, zur selben Tageszeit wie im Drehbuch. Danach werden Autos entfernt und Grün, Radspuren, Räder, Bus, Riesenrad usw. hinzugefügt (VFX). Weil die Grundlage echt gefilmt ist, wirkt es sehr realistisch.
- **Utopia 2035 (Teil D):** wird **im echten Utopia gefilmt**, mit Darstellern als Gründerteams. Zukünftiges (Bildschirme, Hologramme, Pflanzen, neue Möbel) kommt per VFX dazu.
- **1890:** Auf Basis der Scans werden in Blender die Änderungen gebaut: moderne Schilder, Schaufenster, Laternen weg; Lamberti, alte Fassaden, Pflaster, Gaslaternen hinzu (Liste "nicht zeigen" im Faktencheck). Die Menschen von 1890 sind gefilmte Darsteller in Kostüm, eingesetzt als Videoflächen.
- **Klassenzimmer 1890 (Teil B):** Scan des heutigen Raums, in Blender auf 1878/1890 zurückgebaut (Farben aus dem Untersuchungsbericht).

### Zusammenbau
- Blender rendert die 3D-Welt mit den Video-Cards als **360°-Stereo-Video** (Cycles, equirektangular). Schnitt und Farbe in DaVinci Resolve oder einem anderen Schnittprogramm.
- Abspielen auf der Brille als Video, Ton räumlich passend zur Kopfbewegung.

### Was die bekannte Blickrichtung bringt
- Bei einem **fertig gerenderten 360°-Video** muss jede Richtung fertig sein, weil man überall hinschauen kann. Die Blickrichtung hilft hier beim Ton (er dreht sich mit), bei der Planung (Hauptgeschehen dort, wohin Erzähler und Ton lenken) und beim Aufwand (vorne Stereo in hoher Qualität, hinten einfacher).
- Spielt man das Erlebnis später in einer **Echtzeit-Engine** ab (Unity oder Unreal statt Video), kann die Blickrichtung Szenen auslösen: Eine gefilmte Figur spricht erst, wenn man zu ihr hinschaut. Das ist ein Schritt für Version 2.

## 4. Folgen für die Arbeit

- Drehbuch: Teile A, B, D, F, G neu schreiben; Erzählfigur aus 2035 statt Lune; für jede Szene festhalten, was **gefilmt** wird (Darsteller, Ort, Greenscreen) und was **3D** ist.
- Neuer Agent bzw. neue Aufgabe "Drehplan": Liste der Drehs (Greenscreen-Tage, 360°-Fahrt heute, Dreh im Utopia), Darsteller und Kostüme, Requisiten (Kutschbank, Busbank).
- Figuren-Agent: statt Bild-zu-3D-Prompts nun **Besetzungs- und Kostümbögen** für Darsteller.
- Stadtmodell: Scan der Route als Grundlage; Sculta weiter für Bauteile, die es heute nicht mehr gibt (Lamberti, Siedehäuser) und für Blockouts.
