---
name: design-for-print
description: Use when designing or editing a part to 3D print with code or AI - OpenSCAD, CadQuery, build123d, trimesh, three.js, text-to-CAD - or turning a drawing, PDF floor plan or photo into a printable model, or designing a lamp or lampshade. Gives the FDM rules that generated parts usually break (clearances, minimum features, magnet pockets, colour bands, overhangs, heat) and a render-and-check loop before anything is called done.
---

# Design for print

Language models hallucinate dimensions and misjudge 3D space. So every generated part goes through the same loop, and every dimension comes from a measurement or a rule below.

## The loop (never skip it)

1. **Write down the real sizes first.** Measure bought parts with calipers: magnets, bulbs, boards, screws, the strap a clip goes on. Never assume a nominal size.
2. **Generate the model as code with named parameters.** Use millimetres, with the flat base on Z = 0.
3. **Export an STL and run the `pre-print-check` skill.** Fix every ⚠, or explain why it's fine.
4. **Render pictures from 3–4 angles and look at them before saying it's done.** Check the part against the user's intent, not just against the code.
5. **When a fit matters, put variants on one plate.** For example, three lids at 0.15, 0.25 and 0.35 mm clearance. Then the first print answers the question.

## Rules for FDM parts (0.4 mm nozzle, 0.2 mm layers)

| Feature | Rule | Why |
|---|---|---|
| Walls | ≥ 0.8 mm (2 lines); ≥ 1.2 mm when it takes load | Thinner walls print weak or get dropped |
| Gaps between separate features | ≥ 0.8 mm | Smaller gaps merge (chairs in a floor plan fused) |
| Smallest piece | ≥ 2 × 2 mm footprint | Smaller pieces don't stick |
| Sliding or press fit | Start at 0.2–0.3 mm clearance per side, then tune on a test plate | Printers differ; test it |
| 1.75 mm filament as an axle or pin | Spinning: hole Ø2.2–2.3. Press fit: hole below the filament size (try Ø1.65 and also a Ø1.70 copy on the same plate); a Ø1.85 hole was loose. | Small holes printed true to size here, not undersize (seen: a Ø1.85 hub was loose on filament) |
| Two-part bodies (mirror halves) | Give the halves their own locating pins, such as blind Ø1.9 holes with a filament stub. A loose axle through both halves does not line them up. | Ø2.3 axle holes left 0.55 mm of play, so the halves were aligned by hand and glued (seen) |
| Viewers and renders | Render the exact meshes you will print, coloured only by layer, by object or by separate inlay. No painted-on details. | A render with painted windows looked better than the print could ever look (seen) |
| Magnet or insert pocket | Depth = measured thickness + 0.2–0.3 mm; diameter + 0.2 mm. Hide it with a pause (`bambu-slice --pause`) and add a dot of glue | 1.0 mm pockets left 1.0 mm magnets sticking up (seen) |
| Overhangs | ≤ 45° from vertical; no flat ceilings wider than a short bridge | Steeper needs supports |
| Colour bands, text, reliefs | Every colour layer ≥ 2 layers (0.4 mm); raised text ≥ 0.6 mm | One layer of colour is see-through (seen) |
| Shallow tops | Avoid slopes of 3–35°, or plan finer layers there | They stair-step at 0.2 mm |
| Long thin parts | Print them flat, as a separate part in a slot, and glue | Upright, the flat start is a long overhang |
| Heat | PLA softens at 55–60°C; PETG at about 75–80°C | A parked car or a lamp can go above 55°C. Use PETG |

## Lamps and lampshades

- Use LED bulbs only, about 9 W at most, and no filament-style "Edison" LEDs, whose bases run hot. Leave ≥ 20 mm of air between the bulb and the shade everywhere, including the top. Keep the top open or vented so heat rises out.
- Vase-mode (spiral) shades:
  - one continuous outline
  - every slope ≤ 45°
  - no flat undersides
  - no inner features
- How much a shade glows depends on wall thickness, not layer height. A 0.4–0.5 mm wall glows; 0.8 mm is dimmer but stiffer.
- Plain white or milky PLA spreads the light evenly. Clear "translucent" filament shows the bulb as a hot spot.
- Before selling a lamp, check your country's electrical rules. Use certified bulbs and holders.

## From drawings and PDFs

- An architect's PDF is vector data, so read the vectors (for example with PyMuPDF's `page.get_drawings()`). Don't trace the image.
- Group the shapes by fill colour, stroke colour and line width to find the layers: walls, furniture, doors, windows.
- Get the scale from the labelled gridline spacing.
- Door swings may be polylines of many segments, not arcs. Find them by fitting circles.
- For a relief, map each layer to a height band of at least 2 layers. Then each colour change is one `--change` in `bambu-slice`.
