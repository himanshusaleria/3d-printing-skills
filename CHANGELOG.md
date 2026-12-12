# Changelog

New lessons and fixes, newest first. Each lesson is "seen" (confirmed on a real print) or "general".

## 0.1.5 — 2026-12-12
- print-doctor: stuck print-in-place joints snap at the tightest joints a clearance sim flags; test those joints first (seen, cause not proven).

## 0.1.4 — 2026-12-12
- design-for-print: 1.75 mm filament axles (Ø1.85 hole loose, seen; press fit below 1.75, general), mirror halves need their own locating pins (seen), render only what prints (seen).

## 0.1.3 — 2026-12-10
- print-doctor + bambu-slice: loose print-in-place hinges → slicer `xy_contour_compensation` (seen: +0.04 holds a pose, +0.08 fuses); a per-layer outline sim predicts which joints will fuse before you print the whole model.

## 0.1.2 — 2026-12-08
- bambu-slice: `slice.py --add other.stl:N --by-object` puts several objects on one plate, each on its own filament, printed one after another (seen). One filament swap per object instead of one per layer, or two separate plates.

## 0.1.1 — 2026-12-08
- bambu-lan: `sdcard.py put` no longer hangs after the upload (seen). Python's ftplib waits for a TLS close on the data channel that Bambu printers never send; the printer also refuses new sessions while it waits. The upload now closes the socket plainly and checks the file size on the card.

## 0.1.0 — 2026-12-03
- First release: print-doctor, pre-print-check, bambu-slice, design-for-print, print-journal, bambu-lan.
- Built from 12 logged prints on a Bambu Lab A1 + AMS Lite (Nov–Dec 2026).
