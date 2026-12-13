# Zeitreise Lüneburg

VR-Zeitreise durch Lüneburg – einmal **1835** in der Kutsche (Markttag, Saline und Hafen in Betrieb) und einmal **2035** im autonomen Bus (Utopia Lüneburg), 200 Jahre auseinander.
Gleiche Route, zwei Zeiten.

- **Start und Ziel:** beide Fahrten sind eine Runde ab und bis Utopia, Katzenstraße 1a (alte Musikschule)
- **Route (Entwurf):** Utopia → Markt/Rathaus → Hafen mit Altem Kran und Kaufhaus → Am Sande mit St. Johannis → Saline (Ziel), siehe [karte/](karte/)
- **Version 1:** vorgerendertes 360°-Video (MP4, equirectangular, stereo), läuft auf jeder VR-Brille und auf dem Handy
- **Später:** Echtzeit-Version (glTF/GLB + OpenXR/WebXR)

## Pipeline

| Schritt | Werkzeug |
|---|---|
| Recherche & Faktencheck | Web, Stadtarchiv, Museum Lüneburg |
| Drehbuch & Erzähltext | Claude |
| Gebäude & Requisiten | [Sculta](https://github.com/wrong-nebula/sculta) (früher Forma) → GLB |
| Figuren | Bild-zu-3D (z. B. Hunyuan3D, TRELLIS), Animation z. B. Mixamo |
| Heutige Stadt (Basis für 2035) | Handy-/Drohnen-Scan, Gaussian Splatting (Polycam, Luma) |
| Licht, Kamera, Rendern | Blender (Cycles, 360°-Kamera) oder Unreal |
| Erzähler & Musik | KI-Stimme, gemeinfreie Musik, CC0-Geräusche |

Siehe [PLAN.md](PLAN.md) und die Agents in [.claude/agents/](.claude/agents/).
