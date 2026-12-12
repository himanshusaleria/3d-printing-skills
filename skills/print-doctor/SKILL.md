---
name: print-doctor
description: Use when a 3D print came out wrong or the user describes a print problem - stringing, cobwebs, wisps, first layer not sticking, warping, see-through colour bands, stair-stepped slopes, blobs, layer shifts, supports scars, magnets not fitting, a downloaded temp tower that shows no difference, or "the printer used different settings than I sliced". Diagnoses the cause from a photo, a description and the real G-code, then gives one fix and one test.
---

# Print doctor

Find out why a print failed, change one thing, and prove the fix with the next print.

## Steps

1. **Get the evidence.** Ask for:
   - a photo, in good light, close to the defect
   - what they expected
   - the printer, filament (brand, type, colour) and how long the spool has been open
   - the file that actually printed

   The file that printed matters most. Bambu printers keep jobs sent from Bambu Studio on the SD card under `/cache`. If the `bambu-lan` skill is set up, download it with `sdcard.py get`. Then read the real temperatures, fan and retraction with `check_gcode.py` from the `bambu-slice` skill. Don't trust the project file: Bambu Studio re-slices when you press Print, so the settings can differ.
2. **List the suspects** from the table below, most likely first. Say why each one fits the photo.
3. **Rule things out with facts you already have** before printing anything. One example: if a hotter print of the same spool came out clean, temperature is not what's causing stringing.
4. **Design one test print that tells the top suspects apart.** Pick a small real object over a calibration piece when it can answer the question. State its time and grams. Change one thing per test.
5. **After the test,** record the cause and the fix with the `print-journal` skill. If the lesson applies to every print, add it to the project's rules (CLAUDE.md "Gotchas").

## Symptoms and causes

"Seen" = we reproduced it and confirmed the fix on a Bambu A1 with an AMS Lite. "General" = widely reported; not yet confirmed by us.

| Symptom | Likely causes, most likely first | Check / fix |
|---|---|---|
| Stringing or cobwebs between parts | 1. **Timelapse on (seen).** On the A1, the toolhead leaves the part every layer for the photo and drags strings. 2. Wet filament (general). 3. Many separate islands on one layer, so many travel moves (seen). 4. Temperature too high, or retraction off (general) | Turn timelapse off first. Our proof: same spool at 220°C with timelapse off came out clean, while 210°C with it on had cobwebs. Wet filament pops or hisses when extruded by hand; dry PLA at 45–55°C for 6–8 h. For many islands, print the parts separately and glue them. Retraction on direct drive: 0.4–2 mm |
| A downloaded temperature tower looks the same at every block | **The file has no temperature changes (seen).** The labels are just embossed text | Open the 3MF and look at `Metadata/custom_gcode_per_layer.xml`. If it's empty, the whole tower printed at one temperature. Use Bambu Studio → Calibration → Temperature, which inserts the changes |
| Printed settings differ from what was sliced (temperature, bed, seam) | **"Print plate" or "Send" in Bambu Studio re-slices with Studio's own presets (seen twice: 210→220°C, bed 60→65°C, seam setting dropped)** | Check the SD copy with `check_gcode.py`. To print an exact file, upload it to the SD card and start it from the printer screen |
| First layer won't stick, or corners lift | 1. Greasy plate: wash with dish soap and water (general). 2. Wrong plate type in the slicer. **The Bambu Studio command line defaults to Cool Plate at 35°C (seen).** 3. Small contact area (general) | Set the right plate. Add a brim when the bed contact is under ~50 mm², or for tall, narrow parts |
| Thin colour band looks see-through or smudgy | **The band is one 0.2 mm layer over a lighter base (seen).** Anything stacked on it prints weak too | Make every colour band at least 2 layers (0.4 mm) |
| Shallow slopes look stepped | **Slopes 3–35° from flat show each layer as a step at 0.20 mm (seen twice)** | Finer layers only in that height range: `slice.py --layer-range Z1-Z2:0.12`, or Adaptive layer height in Studio. Say how much time it adds |
| Ring-shaped groove plus a blob partway up | **Power cut, then resume (seen).** Layers above can shift too | Put long prints on a UPS or inverter |
| Top colour slightly offset from the one below after an AMS swap | Seen once, cause unproven. Suspect belt tension or the toolhead's path to the cutter | If it happens again, check the belts |
| Magnets or inserts stick up above their pockets | **The pocket was designed to the nominal size (seen: 1.0 mm pockets for 1.0 mm magnets)** | Measure the part with calipers. Make the pocket the thickness + 0.2–0.3 mm deep and the diameter + 0.2 mm |
| Support scars or a stub left behind | Too much support contact (general). Tree supports gave a clean lattice with one small stub on a keychain (seen) | Tree(auto) supports. Turn the part so the scar lands on a face nobody sees |
| A downloaded multi-part model has floating islands | **The file was exported standing up, with Y as up (seen: 4–16 islands as-is, 0 after a 90° turn)** | Run `pre-print-check`. If "on front (+90 X)" wins by a lot, lay it flat |
| Print-in-place hinges are loose: a part falls under its own weight and won't hold a pose | **The modelled gaps print free but too loose (seen: plain pin hinges with 0.1–0.3 mm gaps)** | Tighten in the slicer, not the mesh: `xy_contour_compensation` grows every outer wall. Print one joint per value and judge it cold (~1 h), because warm joints feel stuck. Seen: 0 loose, +0.04 holds a pose and still bends, +0.08 fused |
| A print-in-place joint is stuck, and the part snaps right next to it when you force it | **The joint was one of the tightest on the plate (seen: the two joints a clearance sim had flagged as closest were the two that snapped, between knuckle and finger; cause not proven: break-free force above what the thin neck can take)** | Before the full print, find the tightest joints (section every layer, grow the outlines by the contour compensation) and print those exact joints as a test, or open their gap locally. Never force a stuck joint next to a thin neck: warm it or work it gently |
| Layer shift, elephant's foot, under-extrusion, gaps in top layers | General: a loose belt or a collision; first layer squished too much; a clog or wet filament; too few top layers | Ask for a photo from the side; check one cause at a time |

## Rules

- One change per test print. Two changes at once means you never learn which one fixed it.
- Never say it's fixed until the user's photo of the next print shows it.
- Printer time and filament cost money. Prefer the test that answers the most questions at once, and state its time and grams first.
