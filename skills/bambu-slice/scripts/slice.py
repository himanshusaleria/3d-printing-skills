# /// script
# requires-python = ">=3.9"
# ///
"""Slice a model with the Bambu Studio command line, using the printer's own system presets, then summarise
temperatures, fan, time and grams from the G-code.

Usage:
  uv run slice.py <model.stl|.3mf> [--printer "Bambu Lab A1"] [--nozzle 0.4]
                  [--process "0.20mm Standard @BBL A1"] [--filament "Generic PLA @BBL A1"] [--support]
                  [--temp 220] [--bed 65] [--plate "Textured PEI Plate"] [--set key=value ...]
                  [--change Z:N ...]        # switch to filament N at layer top Z mm (colour bands)
                  [--layer-range Z1-Z2:H]   # layer height H mm between Z1 and Z2 (smooth shallow slopes)
                  [--pause "Z:message"]     # pause before the layer whose top is Z (drop in magnets/nuts)
                  [--add other.stl:N] [--by-object]   # more objects, each on filament N; print each object fully
                                                      # before the next = one colour swap per object
                  [--out <dir>] [--name <stem>]

Output: <out>/<name>.gcode.3mf. Open it in Bambu Studio to preview. Pressing "Print plate" there RE-SLICES it
with Studio's own settings; to print this exact file, upload it to the SD card and start it from the printer.
Bambu Studio binary: found per OS, override with env BAMBU_STUDIO. Tested on macOS + A1; other printers use the
presets Bambu marks compatible (untested).
"""
import argparse, subprocess, sys, tempfile, json, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import profiles, check_gcode

import os, shutil


def studio_bin():
    if os.environ.get("BAMBU_STUDIO"):
        return os.environ["BAMBU_STUDIO"]
    for c in ("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio",
              r"C:\Program Files\Bambu Studio\bambu-studio.exe"):
        if Path(c).exists():
            return c
    return shutil.which("bambu-studio") or sys.exit("Bambu Studio not found; set BAMBU_STUDIO to its binary")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--printer", default="Bambu Lab A1",
                    help='as Bambu names it: "Bambu Lab A1", "Bambu Lab A1 mini", "Bambu Lab P1S", "Bambu Lab X1 Carbon"')
    ap.add_argument("--nozzle", default="0.4")
    ap.add_argument("--process")
    ap.add_argument("--filament", default=None, help='preset; several for multi-colour: "A;B" (filament 1;2)')
    ap.add_argument("--colour", default=None, help='filament colours for the preview, e.g. "#9A9C97;#6E7331"')
    ap.add_argument("--support", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--temp", type=int, help="nozzle temperature override, °C (your tested value beats the preset)")
    ap.add_argument("--name", help="output file stem (default: model name)")
    ap.add_argument("--bed", type=int, default=None, help="bed temperature override, °C (all plate types)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="override a process setting, e.g. --set seam_position=back (repeatable)")
    ap.add_argument("--change", action="append", default=[], metavar="Z:N",
                    help="filament change at layer top Z (mm) to filament N, e.g. --change 6.2:2 (repeatable)")
    ap.add_argument("--layer-range", action="append", default=[], metavar="Z1-Z2:H",
                    help="layer height H between Z1 and Z2 mm, e.g. --layer-range 28-50:0.12 (repeatable)")
    ap.add_argument("--pause", action="append", default=[], metavar="Z:MESSAGE",
                    help='pause (M400 U1) before printing the layer with top Z mm (the first layer over the pocket), e.g. --pause "2.4:Drop 2 magnets in" (repeatable)')
    ap.add_argument("--add", action="append", default=[], metavar="FILE:N",
                    help="add another model to the plate on filament N (main model = filament 1), e.g. --add chain.stl:2 (repeatable)")
    ap.add_argument("--by-object", action="store_true",
                    help="print sequence by object: each object finishes before the next, so separate colour objects "
                         "need one filament swap each instead of one per layer. Parts must stay under the printer's "
                         "extruder_clearance_height_to_rod (A1: 25 mm) and about extruder_clearance_radius apart")
    ap.add_argument("--plate", default="Textured PEI Plate",
                    help='the CLI defaults to Cool Plate (35°C bed); the A1 ships with "Textured PEI Plate"; check what your plate is')
    a = ap.parse_args()

    machine = f"{a.printer} {a.nozzle} nozzle"
    process = a.process or profiles.pick("process", "0.20mm Standard" if a.nozzle != "0.2" else "0.10mm Standard", machine)
    filament = a.filament or profiles.pick("filament", "Generic PLA", machine)
    model = Path(a.model).resolve()
    out = Path(a.out or model.parent / "out").resolve()
    out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        mj = profiles.flatten(machine, f"{td}/machine.json")
        pdata = profiles.resolve(process)
        if a.support:
            pdata["enable_support"] = "1"
            pdata["support_type"] = "tree(auto)"
        pdata["from"] = "system"
        pdata["curr_bed_type"] = a.plate  # CLI defaults to Cool Plate otherwise
        if a.by_object:
            pdata["print_sequence"] = "by object"
        for kv in a.set:
            k, v = kv.split("=", 1)
            pdata[k] = v
        pj = f"{td}/process.json"
        Path(pj).write_text(json.dumps(pdata))
        fjs = []
        # Studio needs "#RRGGBB"; a bare "RRGGBB" shows as black in the Preview
        a.colour = ";".join(("#" + c.lstrip("#").upper()) if c.strip() else "" for c in (a.colour or "").split(";")) or None
        cols = (a.colour or "").split(";")
        for i, fname in enumerate(filament.split(";")):
            fj = f"{td}/filament{i}.json"
            fdata = profiles.resolve(fname)
            fdata["from"] = "system"
            if a.temp:  # override nozzle temp
                fdata["nozzle_temperature"] = [str(a.temp)]
                fdata["nozzle_temperature_initial_layer"] = [str(a.temp)]
            if a.bed:  # bed temp lives in the filament preset, per plate type
                for k in list(fdata):
                    if k.endswith("plate_temp") or k.endswith("plate_temp_initial_layer"):
                        fdata[k] = [str(a.bed)]
            if i < len(cols) and cols[i]:
                fdata["filament_colour"] = [cols[i]]
            Path(fj).write_text(json.dumps(fdata))
            fjs.append(fj)
        fj = ";".join(fjs)
        name = a.name or model.stem.replace(".gcode", "")
        print("machine:", machine, "| process:", process, "| filament:", filament,
              "| supports:", "on" if a.support else "off")

        adds = []  # (path, filament number)
        for ad in a.add:
            f, _, n = ad.rpartition(":")
            adds.append((Path(f).resolve(), int(n)))
            if int(n) > len(fj.split(";")):
                sys.exit(f"--add {ad}: filament {n} needs {n} presets in --filament (\"A;B\")")

        def run(src, outdir, stem):
            srcs = [str(x) for x in (src if isinstance(src, list) else [src])]
            cmd = [studio_bin(), "--slice", "0", "--arrange", "1", "--orient", "0",
                   "--load-settings", f"{mj};{pj}", "--load-filaments", fj,
                   "--outputdir", str(outdir), "--export-3mf", f"{stem}.gcode.3mf", *srcs]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=outdir)  # CLI drops result.json in cwd
            if r.returncode != 0:
                print(r.stdout[-3000:], r.stderr[-3000:])
                sys.exit(f"slice failed (exit {r.returncode})")

        if a.change or a.layer_range or a.pause or adds:
            # Pass 1 builds a Bambu project that already knows every filament; then add the per-layer
            # changes (Metadata/custom_gcode_per_layer.xml, type 2 = tool change) and/or height-range
            # layer heights (Metadata/layer_config_ranges.xml) and slice it again.
            run([model] + [f for f, _ in adds], td, "base")
            cols = (a.colour or "").split(";")
            rows = ""
            for c in a.change:  # empty when only --layer-range is used
                z, n = c.split(":")
                col = cols[int(n) - 1] if int(n) <= len(cols) and cols[int(n) - 1] else "#FFFFFF"
                rows += f'<layer top_z="{float(z)}" type="2" extruder="{int(n)}" color="{col}" extra="" gcode="tool_change"/>\n'
            for pz in a.pause:  # type 1 = pause print; the A1 pauses on M400 U1 and waits for Resume
                z, _, msg = pz.partition(":")
                msg = msg.replace("&", "and").replace('"', "'").replace("<", "").replace(">", "")
                rows += f'<layer top_z="{float(z)}" type="1" extruder="1" color="" extra="{msg}" gcode="M400 U1"/>\n'
            xml = ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n'
                   f'{rows}<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n')
            proj = Path(td) / "project.3mf"
            with zipfile.ZipFile(Path(td) / "base.gcode.3mf") as zin, zipfile.ZipFile(proj, "w", zipfile.ZIP_DEFLATED) as zout:
                for it in zin.infolist():
                    if it.filename.startswith("Metadata/plate_1.gcode") or it.filename.endswith(
                            ("custom_gcode_per_layer.xml", "layer_config_ranges.xml")):
                        continue
                    data = zin.read(it.filename)
                    if adds and it.filename == "Metadata/model_settings.config":
                        data = set_object_filaments(data.decode(), {model.name: 1, **{f.name: n for f, n in adds}}).encode()
                    zout.writestr(it, data)
                if a.change or a.pause:
                    zout.writestr("Metadata/custom_gcode_per_layer.xml", xml)
                if a.layer_range:
                    rng = ""
                    for lr in a.layer_range:
                        zz, h = lr.split(":"); z1, z2 = zz.split("-")
                        rng += (f' <range min_z="{float(z1)}" max_z="{float(z2)}">\n'
                                f'  <option opt_key="layer_height">{float(h)}</option>\n </range>\n')
                    zout.writestr("Metadata/layer_config_ranges.xml",
                                  f'<?xml version="1.0" encoding="utf-8"?>\n<objects>\n<object id="1">\n{rng}</object>\n</objects>\n')
            run(proj, out, name)
        else:
            run(model, out, name)
    res = out / f"{name}.gcode.3mf"
    print("sliced ->", res)
    for n, text in check_gcode.read_gcode(res).items():
        check_gcode.analyse(text)


def set_object_filaments(cfg, by_name):
    """Set <metadata key="extruder"> of each <object> (matched by its name = the STL file name) in
    Metadata/model_settings.config, where Bambu Studio keeps the per-object filament."""
    import re
    done = set()
    def fix(m):
        block = m.group(0)
        nm = re.search(r'<metadata key="name" value="([^"]*)"/>', block)
        if nm and nm.group(1) in by_name:
            done.add(nm.group(1))
            block = re.sub(r'(<metadata key="extruder" value=")\d+("/>)', rf'\g<1>{by_name[nm.group(1)]}\2', block, count=1)
        return block
    cfg = re.sub(r"<object id=.*?</object>", fix, cfg, flags=re.S)
    missing = set(by_name) - done
    if missing:
        sys.exit(f"set_object_filaments: no object named {sorted(missing)} in the project (two files with the same name?)")
    return cfg


if __name__ == "__main__":
    main()
