---
name: bambu-slice
description: Use when slicing a model for a Bambu Lab printer (A1, A1 mini, P1S, P1P, X1 Carbon) from the command line, or when reading what a sliced .gcode/.gcode.3mf will really do - temperatures, fan, time, grams. Covers colour changes by height, finer layers in one height range, pauses to drop in magnets or nuts, temperature overrides and the Bambu Studio CLI traps (wrong plate, missing start G-code, re-slice on Print).
---

# Slice for a Bambu printer from the command line

Uses Bambu Studio's own command line and system presets. The result is the same file Studio would make, so it can be scripted, compared and logged.

Needs Bambu Studio installed (opened once, so its presets exist) and [uv](https://docs.astral.sh/uv/). Tested on macOS with an A1. Other Bambu printers use the presets Bambu marks compatible with them. Their slicing works; their printing is untested. Set `BAMBU_STUDIO` (the binary) or `BAMBU_STUDIO_DATA` (the presets folder) if they aren't found.

## Steps

1. **Check the model first** with the `pre-print-check` skill.
2. **Pick the filament preset.**
   - Find the spool's brand preset: `uv run scripts/profiles.py list filament <brand>`.
   - If there isn't one, use "Generic <type>" for the printer. Never use another brand's preset.
   - The user's tested temperature beats the preset's.
3. **Slice:**
   ```bash
   uv run scripts/slice.py model.stl --printer "Bambu Lab A1" --filament "Generic PLA @BBL A1" \
       [--temp 220] [--bed 65] [--support] [--plate "Textured PEI Plate"] [--set seam_position=back] \
       [--change 6.0:2] [--layer-range 28-50:0.12] [--pause "2.4:Drop 2 magnets in"] [--colour "#9A9C97;#E3D2B4"] --out out/
   ```
   The process and filament presets are picked automatically for the printer unless you pass them.
4. **Read the summary out loud to the user:**
   - nozzle and bed temperatures
   - plate
   - layer height
   - time and grams
   - the printer and process preset IDs

   Propose a technique when the model would benefit (see "Techniques"), with the time and grams both ways.
5. **Preview, then print the exact file.**
   - Open the result in Bambu Studio's Preview so the user can look at it: `open -a BambuStudio out/x.gcode.3mf` on macOS.
   - To print exactly this file, upload it to the SD card and start it from the printer screen. The `bambu-lan` skill's `sdcard.py put` does the upload.
   - Pressing "Print plate" or "Send" in Studio **re-slices** it with Studio's settings. If the user does that, download the SD copy afterwards and check it with `check_gcode.py`.
6. Never start a print yourself. The user looks at the Preview and presses Print.

## Traps we hit (all confirmed)

- **Machine presets get their start G-code from "template" presets via `include`.** `profiles.py` merges them. Without that, the command line writes a generic start G-code with no calibration and wrong temperatures.
- **The command line defaults to Cool Plate (35°C bed).** `slice.py` forces Textured PEI Plate; pass `--plate` for another plate.
- **"Print plate" re-slices.** It turned a 210°C test into 220°C, raised the bed from 60 to 65°C and dropped the seam setting. Colour changes and layer ranges survived because they live in the 3MF.
- **Colours must be `#RRGGBB`.** A bare `RRGGBB` shows as black in Studio's Preview. `slice.py` adds the `#`.
- **`--change`, `--layer-range` and `--pause` slice twice.** The first pass builds a project that knows every filament. Read the G-code from inside the output `.gcode.3mf`, not a loose `plate_1.gcode`.
- **`--set xy_contour_compensation=d` tightens print-in-place joints.** It grows outer contours only. Two walls facing each other close by 2d, and a pin in a hole closes by d. Holes and gaps between layers stay the same. Checked in the G-code: +0.03 made a part 0.06 mm wider. Before slicing the whole model, section each body every layer and grow its outlines by d. Any joint that touches much more than your test joint did will fuse (seen: the sim matched a working +0.04 and a fused +0.08).
- **Never run two slices in parallel into the same `--out` folder.** They share temporary files, so one fails and the other can come out with the wrong settings.
- **Separate parts in different colours: `--add other.stl:2 --by-object`.** Each object prints fully before the next, so there's one filament swap per object, not one per layer. Parts must be under the printer's rod clearance (A1: 25 mm) and about the clearance radius apart (A1: 57 mm). `--add` files need distinct names. Seen: a fidget chain + rings, 50 min on one plate vs 59 min on two.
- **`--pause "Z:msg"` pauses at the start of the layer whose top is Z.** Z is the first layer that covers the pocket. Checked against the printer screen.
- **Check which nozzle profile the Studio GUI is on.** Ours was left on a 0.2 mm profile while a 0.4 mm nozzle was fitted.
- **Keep timelapse off.** On the A1 it caused stringing (see `print-doctor`).

## Techniques worth proposing

| Technique | Use on | How | What we measured |
|---|---|---|---|
| Finer layers in one height range | shallow slopes, domes, rims | `--layer-range Z1-Z2:0.12` | +11 min on a coffee tray rim, no stair-steps |
| Scarf seam | smooth round parts where the seam line shows | `--set seam_slope_type=external` | no time or gram cost on one tray |
| Colour by height | signs, reliefs, two-tone objects | `--change Z:N`, every band ≥ 2 layers | 4 colour changes on one plate, about 1 g purge |
| Colour per part | kits: chain + rings, base + lid | `--add part.stl:2 --by-object` | one swap per object, ~0.2 g purge |
| Pause for inserts | hidden magnets, nuts | `--pause "Z:msg"`, pocket = part + 0.2 mm, a dot of glue so the magnet can't jump to the hotend | worked on a fridge magnet |
| More walls, not more infill | brackets, hooks, tools | `--set wall_loops=4` | general guidance; compare grams in the summary |
| Arachne walls | thin walls 1–3 mm | `--set wall_generator=arachne` | gap-fill pieces 283 → 46 on a thin shield |
