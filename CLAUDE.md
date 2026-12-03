# CLAUDE.md

## What this is
The public repo of Claude Code skills for 3D printing (github.com/himanshusaleria/3d-printing-skills), installed as the `3d-printing` plugin.
The lessons come from a private print workspace (the `3dprinter` repo next to this one), cleaned for strangers.
It is NOT the print workspace: no personal models, printer IPs, serials, access codes, names or spool inventory live here.

## Structure
- `skills/<name>/SKILL.md` — one skill per folder; scripts in `skills/<name>/scripts/` (uv inline-script headers, so `uv run` installs the dependencies)
- `.claude-plugin/plugin.json` + `marketplace.json` — plugin `3d-printing` in marketplace `3d-printing-skills`; keep both `version` fields in step
- `README.md` — the landing page: the user's problem first, proof second, install third
- `CHANGELOG.md` — every published lesson, newest first
- `.github/ISSUE_TEMPLATE/lesson.md` — how outsiders send in lessons
- `docs/decisions/` — dated decision logs

## How to work here
1. **Publish a lesson** (run this whenever `3dprinter` gains a Gotcha, a filament result or a print outcome that would help any printer owner):
   1. Decide where it belongs: a symptom → `print-doctor` table; a mesh warning → `pre-print-check`; a slicing trap or technique → `bambu-slice`; a design rule → `design-for-print`; a logging or test habit → `print-journal`; anything about printer access → `bambu-lan`.
   2. Write it in general form: the symptom, the cause, the fix, and the proof. Mark it "seen" only if a real print confirmed it; otherwise mark it "general". Strip names, IPs, serials, file paths and model names that are personal.
   3. Port script changes from `3dprinter/tools/`. Keep the generic parts: env-var overrides, any printer, any OS. Then run the Verification commands.
   4. Bump `version` (patch for lessons, minor for a new skill) in both JSON files, and add a CHANGELOG line.
   5. Run `claude plugin validate .`, then commit as Himanshu Saleria <himanshusaleria@gmail.com> and push.
2. **Add a skill:** only for a job the ICP asks for. Use a folder name that's a plain verb or noun, and a description starting "Use when…" with the words people search. Add it to the README table.
3. **Handle a lesson issue:** reproduce it or find a confirming print before merging. Until then it goes in as "general".

## Gotchas
- Plugin and marketplace names may not start with `claude-` (reserved for Anthropic). That's why the repo was renamed from `claude-3d-printing-skills` (2026-12-03). Keep "Claude Code" in descriptions and topics instead.
- Skill scripts refer to each other by skill name (e.g. `bambu-slice`'s `check_gcode.py`), not by path. Each skill folder must work alone when copied into `~/.claude/skills/`.

## Verification
- `claude plugin validate .` → "Validation passed" and lists all 6 skills.
- `uv run skills/pre-print-check/scripts/check_model.py <any.stl>` → prints a VERDICT.
- `uv run skills/bambu-slice/scripts/slice.py <any.stl> --out /tmp/x` → summary shows `printer_settings_id = Bambu Lab A1 0.4 nozzle`, bed 65°C. With `--printer "Bambu Lab P1S"` → process `0.20mm Standard @BBL X1C`.
- `uv run skills/bambu-lan/scripts/printer_status.py` (printer on, LAN mode) → state plus 4 AMS slots.
- Before every push: `grep -rnE "192\.168|access_code\"|Himanshu" skills/` returns nothing personal.
