---
name: print-journal
description: Use at the start of a 3D-printing session, after any print finishes, when a new spool arrives, or when planning a test print. Keeps a print log, per-spool settings and per-job notes, asks targeted questions about the last print, and turns every lesson into a rule so the same mistake never costs printer time twice.
---

# Print journal

The skill that makes the others improve. Every print teaches something. This journal catches the lesson and turns it into a rule.

## Files it keeps (in the user's project)

Create these if they're missing:
- `prints.md` — one row per print: date, what, why, spool (AMS slot), settings, time, grams, result. Plus a "spools" table with the grams left on each.
- `filaments.md` — one row per spool: slicer preset, label temperature range, tested best temperature, bed temperature, status (untested, good or problem).
- `models/<job>/notes.md` — the source file, check results, settings used, the risks to watch, the outcome and the photo verdict.
- `CLAUDE.md` → "Gotchas" — the rules learned. This is where lessons go to change future behaviour.

## Every session starts with the last print

1. Read the newest row in `prints.md` and that job's `notes.md`.
2. Ask the user 4–6 questions **written for that print** from the risks in its notes. Ask for a photo too. Examples:
   - Clean surface on the dome, or stair-steps?
   - Did the lid fit, and how tight was it?
   - Do the joints move?
   - Any strings between the islands?
   - Was the first layer flat and complete?
   - Any support marks on the face that shows?
3. Log the answers in `notes.md` and `prints.md`. Then turn each lesson into a setting, a row in `filaments.md`, or a rule in Gotchas. Write each rule with what happened, the date, and what to do next time.
4. If the lesson would help any printer owner, publish it. Use the project's own publish step if it has one.

## Before any print

- State the time and grams before printing.
- Check the spool: what's loaded where (the `bambu-lan` skill's `printer_status.py` shows the AMS slots) and whether enough filament is left.

## Test prints: one print answers every open question

Printer time and filament are scarce.
- Before any test, list every open question, then design one print that answers all of them.
  - Example: one calibration temperature tower with timelapse off answers both "Is timelapse causing stringing?" and "What's the best temperature?"
  - Example: a case base with three lids at 0.15, 0.25 and 0.35 mm clearance answers "Which fit?" on one plate.
- Prefer a useful real object over a calibration piece when it can answer the question.

## New spool

1. Find its brand's slicer preset. If there isn't one, use Generic of that type. Never use another brand's preset.
2. First print a small real object at the preset temperature.
3. Only if it strings or bonds badly: dry it, then print one calibration temperature tower, then a retraction test. Record the results in `filaments.md`.

## Rules

- No result is "done" until the user's photo or description confirms it. Record it in `notes.md`.
- Grams and times come from the sliced file (or the printer's SD copy), not from estimates.
- Rewrite rows in place. The log is a record, not a diary.
