# /// script
# requires-python = ">=3.9"
# ///
"""Inspect sliced G-code: what temperatures/fan/retraction the printer was told to use, and at what height.

Accepts .gcode or .gcode.3mf (Bambu's zipped print file, as stored on the printer's SD card in /cache).

Usage: uv run check_gcode.py <file.gcode|file.gcode.3mf> [--all]
  Prints every nozzle-temp change (M104/M109) with the layer height it happens at,
  plus bed temp, fan and retraction settings found in the header.
"""
import re, sys, zipfile
from pathlib import Path


def read_gcode(path):
    p = Path(path)
    if p.suffix == ".3mf" or zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.endswith(".gcode")]
            if not names:
                sys.exit("no .gcode inside this 3mf (it is a project file, not a sliced print file)")
            return {n: z.read(n).decode(errors="replace") for n in names}
    return {p.name: p.read_text(errors="replace")}


def analyse(text, show_all=False):
    z = 0.0
    layer = 0
    temps, beds, fans = [], [], []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("; Z_HEIGHT:") or s.startswith(";Z:"):
            z = float(s.split(":")[1])
        elif s.startswith("; CHANGE_LAYER") or s.startswith(";LAYER_CHANGE"):
            layer += 1
        m = re.match(r"(M104|M109)\b.*?S(\d+)", s)
        if m:
            temps.append((layer, z, m.group(1), int(m.group(2))))
        m = re.match(r"(M140|M190)\b.*?S(\d+)", s)
        if m:
            beds.append((layer, z, int(m.group(2))))
        m = re.match(r"M106\b(?!.*P[23]).*?S(\d+)", s)  # part fan only (P2=aux, P3=chamber)
        if m:
            fans.append((layer, z, int(m.group(1))))
    # collapse repeats
    def changes(rows, key):
        out, last = [], None
        for r in rows:
            if key(r) != last:
                out.append(r)
                last = key(r)
        return out

    print("Nozzle temperature commands (layer, Z mm, cmd, °C):")
    for r in (temps if show_all else changes(temps, lambda r: r[3])):
        print(f"  layer {r[0]:>4}  Z={r[1]:>7.2f}  {r[2]} S{r[3]}")
    print("Bed temperature changes:")
    for r in changes(beds, lambda r: r[2]):
        print(f"  layer {r[0]:>4}  Z={r[1]:>7.2f}  {r[2]} °C")
    fc = changes(fans, lambda r: r[2])
    print(f"Part-fan changes: {len(fc)} (showing first 8, S255=100%)")
    for r in fc[:8]:
        print(f"  layer {r[0]:>4}  Z={r[1]:>7.2f}  S{r[2]} ({r[2]*100//255}%)")
    keys = ["printer_settings_id", "print_settings_id", "filament_settings_id", "nozzle_diameter",
            "layer_height", "retraction_length", "retraction_speed", "travel_speed",
            "nozzle_temperature", "fan_max_speed", "fan_min_speed", "estimated printing time",
            "total filament weight"]
    print("Header settings:")
    for k in keys:
        m = re.search(rf"^; {re.escape(k)}[^=:\n]*[=:] *(.*)$", text, re.M)
        if m:
            print(f"  {k} = {m.group(1).strip()}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for name, text in read_gcode(sys.argv[1]).items():
        print(f"=== {name}")
        analyse(text, "--all" in sys.argv)
