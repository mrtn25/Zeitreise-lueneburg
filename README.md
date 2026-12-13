# Zeitreise Lüneburg

VR-Kutschfahrt durch Lüneburg – einmal **um 1800** (Markttag, Saline und Hafen in Betrieb) und einmal **2035** (Utopia Lüneburg).
Gleiche Route, zwei Zeiten.

- **Route (Entwurf):** Stadttor → Hafen mit Altem Kran und Kaufhaus → Markt/Rathaus → Am Sande mit St. Johannis → Saline (Ziel)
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
