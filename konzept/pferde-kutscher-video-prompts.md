# Prompts für die Pferde- und Kutscher-Videos

Stand: 13.12.2026. Die Videos werden fest vor der Kamera in die 3D-Szene gehängt (Video-Card mit Tiefenrelief). Deshalb gilt für alle Clips:

- **Blickwinkel immer gleich:** vom Fahrgastsitz hinter dem Kutschbock, Augenhöhe etwa 2 m über dem Boden, Blick geradeaus in Fahrtrichtung. Die Kamera bewegt sich mit der Kutsche, also **keine Kamerabewegung relativ zu den Pferden**.
- **Hintergrund einfarbig grün** (Chroma-Key), damit Pferde und Geschirr sauber freigestellt werden können. Boden nur als grüne Fläche, keine Straße.
- **Licht weich und leicht bewölkt, von oben**, damit es in jeder Fahrtrichtung passt.
- **Kein Schnitt, keine Zoomfahrt, keine Kamerawackler.** 16:9, mindestens 1080p, besser 4K, 24 oder 30 Bilder/s.
- Schleifen-Clips: Anfang und Ende in derselben Haltung (für nahtlose Wiederholung). Lieber 8 bis 10 s erzeugen, die Schleife schneide ich.
- Historisch: Lüneburg 1890, zwei braune Kutschpferde (Hannoveraner-Typ, kräftig, nicht Kaltblut), **Kumtgeschirr aus schwarzem Leder mit Messingbeschlägen, Scheuklappen**, Deichsel zwischen den Pferden, Zügel laufen nach unten aus dem Bild zum Kutscher. Keine Federbüsche, keine Hochzeitsdekoration, keine modernen Details.

Die Prompts sind auf Englisch, weil die meisten Video-KIs damit am besten arbeiten.

## 1. Pferde im Schritt (Schleife, wichtigster Clip)

```
Rear view from the passenger seat of an 1890 horse-drawn carriage, looking forward over the driver's box. Two bay carriage horses walking side by side at a calm walk, seen from behind: hindquarters, backs, necks and ears, heads slightly bobbing. Black leather collar harness with brass fittings, blinkers, breeching straps, a wooden carriage pole between the horses, reins running down out of the bottom of the frame. Tails swishing gently. Camera locked to the carriage, no camera movement relative to the horses, static framing, eye height about 2 meters. Plain uniform chroma key green background and green ground, no street, no buildings. Soft even overcast daylight from above. Photorealistic, natural horse anatomy and gait, 16:9, 4K, 25 fps, single continuous shot, no cuts, seamless loop, start and end in the same stride position.
```

## 2. Pferde halten an

```
Same framing as before: rear view from the passenger seat of an 1890 carriage, two bay horses in black leather collar harness with brass fittings and blinkers, wooden pole between them. The horses slow down from a calm walk and come to a full stop over about 3 seconds, one horse shakes its head, both stand still. Camera locked to the carriage, static framing, eye height 2 meters. Plain chroma key green background and ground. Soft overcast daylight. Photorealistic, 16:9, 4K, 25 fps, single continuous shot, no cuts.
```

## 3. Pferde stehen (Schleife)

```
Same framing: rear view from the passenger seat of an 1890 carriage, two bay horses standing still in black leather collar harness with brass fittings and blinkers, wooden pole between them. Small natural movements only: ears turning, one horse shifts its weight to a hind leg, tail swishes away a fly, a light head shake. Camera locked, static framing, eye height 2 meters. Plain chroma key green background and ground. Soft overcast daylight. Photorealistic, 16:9, 4K, 25 fps, single continuous shot, no cuts, seamless loop.
```

## 4. Pferde fahren an

```
Same framing: rear view from the passenger seat of an 1890 carriage, two bay horses in black leather collar harness with brass fittings and blinkers, wooden pole between them. The horses lean into the collars and start walking from a standstill, reaching a calm walk after about 3 seconds. Camera locked to the carriage, static framing, eye height 2 meters. Plain chroma key green background and ground. Soft overcast daylight. Photorealistic, 16:9, 4K, 25 fps, single continuous shot, no cuts.
```

## 5. Kutscher Hinnerk (Ergänzung, gleicher Blickwinkel)

Hinnerk sitzt auf dem Bock **links vor dem Fahrgast**, etwa 1 m entfernt, man sieht ihn von hinten. Eigene Clips, ohne Pferde, damit sich beide Ebenen frei kombinieren lassen.

```
Rear view from the passenger seat of an 1890 carriage, close behind the coachman on the driver's box, slightly to the left. A man in his mid fifties, sturdy, wearing a dark grey wool coachman's coat, a black silk top hat, a dark neckerchief, leather gloves, holding the reins in both hands. He sits upright and sways gently with the carriage. Camera locked to the carriage, static framing, eye height 2 meters. Plain chroma key green background, no horses, no street. Soft overcast daylight. Photorealistic, 16:9, 4K, 25 fps, single continuous shot, seamless loop.
```

Varianten (an den Prompt oben anhängen, jeweils eigener Clip):
- **Umdrehen und sprechen:** "He turns his head and upper body to the right over his shoulder towards the camera, smiles and talks for about four seconds, then turns back to the front."
- **Kratzen:** "He lifts his right hand and scratches the back of his neck under the hat, then takes the reins again."
- **Zeigen:** "He points with the whip to the left at something in the distance, then lowers the whip."
- **Hut lüften:** "He briefly lifts his top hat to greet someone on the right side, then puts it back on."

## 6. Angebundene Pferde an der Insel (Seitenansicht, Schleife)

Für die Anbinde-Insel in der Platzmitte. Die Kutsche fährt rechts daran vorbei, die Pferde stehen also **links neben der Fahrgasse, seitlich gesehen**. Mehrere Varianten erzeugen (Farbe, Geschirr, mit/ohne Wagen), dann stelle ich sie verteilt an die Balken.

```
Side view of a single horse standing tied to a wooden hitching rail, 1890 northern Germany. Brown or bay workhorse with a simple black leather bridle and halter, lead rope tied to an iron ring on the rail, light work harness, no saddle. The horse stands calmly: ears turning, weight shift to one hind leg, tail swishing away flies, occasionally lowers its head. Static camera at about 2 meters height, 6 meters away, horse seen fully from the side, filling half the frame height. Plain uniform chroma key green background and green ground, the wooden rail may be visible but nothing else. Soft overcast daylight from above. Photorealistic, natural anatomy, 16:9, 4K, 25 fps, single continuous shot, no cuts, seamless loop, start and end in the same pose.
```

Varianten: „grey horse“, „black horse“, „two horses side by side, one eating hay from the ground“, „horse drinking from a wooden trough“.

## 7. Kutscher und Pferde, zweite Fassung (nach dem Prototyp)

Der erste Clip (`prototyp/am-sande/videos/kutscher_lueneburg.mp4`) funktioniert. Im Prototyp sind dabei vier Dinge aufgefallen, die diese Fassung behebt:

- **Länger:** 20 bis 30 s statt 10 s, damit die Schleife sich nicht alle 8 s wiederholt.
- **Licht wie die Szene:** Sonne von links vorn, später Vormittag, statt flachem Licht.
- **Kamera waagerecht:** Der erste Clip blickt etwa 10° nach unten, dadurch ist oben die Stadt abgeschnitten.
- **Weiterer Bildwinkel:** Die Pferde sollen ganz im Bild sein, mit Rand rundherum. Im Clip fehlen sonst Ohren oder Hufe, wenn man in der Brille den Kopf bewegt.

```
Rear view from the passenger seat of an open 1890 landau carriage, looking straight ahead, camera perfectly level, eye height 2 meters, wide 70 degree lens. In the lower frame the coachman sits on the raised driver's box on the left, seen from behind: black top hat, dark wool coat, holding the reins. Two bay carriage horses walk side by side at a calm walk in black leather collar harness with brass fittings and blinkers, a wooden pole between them, fully visible from ears to hooves with margin around them. Camera locked to the carriage, no camera movement relative to horses and driver. Plain uniform chroma key green background and green ground. Warm late-morning sunlight from the front left at 30 degrees elevation, soft natural shadows on the horses. Photorealistic, natural gait, 16:9, 4K, 30 fps, single continuous shot of 25 seconds, no cuts, start and end in the same stride position.
```

Beim Einbau dann `build_scene.py -- --video-fov 70 --video-tilt 0` setzen (Bildwinkel und Neigung der neuen Clip-Kamera).

Wenn die Video-KI nur kurze Clips kann: drei Clips à 10 s mit genau diesem Prompt erzeugen, ich verbinde sie über die Schleifensuche in `video_freistellen.py`.

## Was ich daraus mache

1. Grün freistellen (freie Werkzeuge, z. B. DaVinci Resolve oder Blender-Compositor).
2. Tiefe aus dem Video schätzen (freies Modell "Depth Anything") und die Video-Card damit verformen, damit Pferde und Kutscher in der VR-Brille räumlich wirken.
3. In Blender fest an die Kutsche hängen; Schleifen und Übergänge (Schritt, Anhalten, Stehen, Anfahren) im Schnitt an die Fahrt anpassen.
4. Schatten der Pferde auf dem Pflaster erzeugt Blender aus der Video-Card mit.
