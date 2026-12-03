# Claude Code skills for 3D printing

**Let Claude check your model, slice it, watch your Bambu Lab printer and tell you why a print failed.**
These are six skills built from a real print log, not a forum summary. Every lesson marked "seen" was hit on a real print and fixed on the next one.

> Our stringing wasn't wet filament. It was **timelapse**: on the A1 the toolhead leaves the part every layer for the photo and drags strings. Same spool, hotter, timelapse off: clean.
> That one cost two prints to learn. With these skills, Claude knows it before your first print.

Works with Bambu Lab printers (A1, A1 mini, P1S, P1P, X1 Carbon) and Bambu Studio. Tested on an A1 with AMS Lite on macOS. The other printers slice fine but haven't been test-printed.

## What you can ask Claude

| Skill | Ask Claude… | What it does |
|---|---|---|
| **print-doctor** | "Why is my print stringing?" "My first layer won't stick." | Diagnoses from your photo plus the G-code that really ran, ranks the causes, then gives one fix and one test |
| **pre-print-check** | "Check this STL before I print it." | Bed fit, holes, mid-air islands, overhangs, thin walls, tip-over risk, slopes that will stair-step; ranks 6 orientations |
| **bambu-slice** | "Slice this in grey, switch to white at 6 mm, pause at 2.4 mm for magnets." | Slices with Bambu Studio's command line and the right presets for your printer; reports temperatures, time and grams |
| **design-for-print** | "Design a lid that fits this box." "Turn this floor plan PDF into a relief." | Rules generated parts usually break (clearances, magnet pockets, colour bands, heat), plus a render-and-check loop |
| **print-journal** | "How did the last print go?" | Logs every print and spool, asks the right questions after each print, and turns lessons into rules |
| **bambu-lan** | "What's in AMS slot 3?" "How far along is it?" | Reads live status and the SD card over your local network. Read-only: it never starts or stops a print |

## Install

In Claude Code:

```text
/plugin marketplace add himanshusaleria/3d-printing-skills
/plugin install 3d-printing@3d-printing-skills
```

Or copy any folder from `skills/` into `~/.claude/skills/`.

The scripts run with [uv](https://docs.astral.sh/uv/), which installs their Python packages on first run. Slicing needs [Bambu Studio](https://bambulab.com/en/download/studio) installed and opened once.
Live printer access (`bambu-lan` only) needs the printer in LAN-only + Developer Mode. That turns off Bambu Cloud and the Handy app for that printer, so it's your call. The other five skills work without it.

## Try it

```text
> check models/lid.stl and tell me how to orient it
> slice it in Generic PLA at 220, tree supports, and tell me grams and time
> here's a photo of the print - there are wisps between the towers. what happened?
> design a case for a 26.7 x 28.9 x 10.6 mm board with three lid clearances on one plate
```

## Why trust it

- It comes from a print log: what was sliced, what the printer actually ran (read off its SD card), the photo, and the fix that worked.
- It's honest about what's proven. Each lesson says "seen" (confirmed on our printer) or "general" (widely reported, not yet confirmed by us).
- It's safe by design. Claude never starts, stops or heats a print. You look at the Preview and press Print.

## It keeps getting better

New lessons from every print are added to the skills, and listed in [CHANGELOG.md](CHANGELOG.md).
Hit a problem these skills didn't catch? [Share the lesson](https://github.com/himanshusaleria/3d-printing-skills/issues/new?template=lesson.md) with the symptom, the cause and the fix, and it gets added after a confirming print.

## Limits

- The printer tools speak Bambu's local protocol (MQTT and FTPS). Prusa, Creality and Klipper printers can use print-doctor, pre-print-check, design-for-print and print-journal, but not bambu-slice or bambu-lan.
- Tested on macOS. The Windows and Linux paths are written but untested; set `BAMBU_STUDIO` or `BAMBU_STUDIO_DATA` if they're not found.

---

MIT licence. Not affiliated with or endorsed by Bambu Lab; "Bambu Lab" is their trademark, used only to say which printers this works with.
