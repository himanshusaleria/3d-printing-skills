---
name: pre-print-check
description: Use before slicing or printing any STL, 3MF or OBJ - a downloaded model, an AI-generated or OpenSCAD/CadQuery part, or a remix - to catch problems first. Checks bed fit, mesh holes, floating islands, overhangs that need supports, thin walls, tip-over risk and shallow slopes that will stair-step, and ranks the six flat orientations.
---

# Pre-print check

Run a mesh check before every slice. Most failed prints can be seen in the file before they waste hours of printer time.

## Steps

1. Run the checker. It needs [uv](https://docs.astral.sh/uv/), which installs the Python packages by itself:
   ```bash
   uv run <this skill's folder>/scripts/check_model.py <model.stl> [--printer a1|a1mini|p1s|p1p|x1c|x1e] [--bed 220x220x250] [--nozzle 0.4]
   ```
2. Report every ⚠ line to the user with a fix (table below). Each fix should say what it costs in time or grams, or in looks.
3. **Agree before changing geometry.** Turning or adding supports is cheap. Scaling, cutting or repairing changes the part, so the user decides.
4. Then slice (the `bambu-slice` skill, or the user's slicer).

## What each warning means

| Warning | What it means | Fix |
|---|---|---|
| Does not fit the build volume | Too big for the bed | Turn it to the diagonal, scale it down, or split it into parts |
| Model is tiny | Exported in metres or inches | Scale ×1000 (metres) or ×25.4 (inches) |
| Mesh has holes / normals inverted | The slicer may fill it wrongly | Bambu Studio: right-click → Fix model |
| N separate bodies | Several parts in one file | Fine for a print plate. Check none float or overlap. Zips often hold a full plate plus the same parts singly as spares; match bodies by volume before printing both |
| Islands start in mid-air | Those points always need support | Reorient (see the ranking) or turn on supports |
| Significant overhangs | Faces steeper than 45° from vertical | Pick the orientation with the least overhang, or use tree(auto) supports |
| Very small bed contact / tall and narrow | Will detach or wobble | Brim, or lay it down |
| Thin walls under 2 lines (0.8 mm at 0.4 nozzle) | Will print weak or be dropped | Thicken to ≥ 0.8 mm. A "thinnest ≈ 0.00 mm" on print-in-place or hinged parts usually means the gaps between moving pieces, not real walls. Don't "fix" those |
| Shallow slopes will stair-step | Upward faces 3–35° from flat show every layer | Finer layers only in that Z range (the warning prints a ready `--layer-range`). Say how much time it adds |

## Reading the orientation ranking

- Less overhang means fewer supports and a cleaner surface. Also weigh:
  - bed contact (bigger sticks better)
  - height (taller prints take longer)
  - which face will show
- If "on front (+90 X)" beats "as-is" by a lot and its height is about the part's thickness, the file came in standing up. Lay it flat.
- Strength runs along the layers. Layer lines split apart under load, so turn functional parts like hooks and clips so the load runs along the layers, not across them.
