# /// script
# requires-python = ">=3.9"
# ///
"""Resolve Bambu Studio presets (which use `inherits` + `include` chains) into flat JSON the CLI can load,
and pick the right process/filament preset for a printer.

Usage:
  uv run profiles.py list filament "eSUN"            # search preset names (machine | process | filament)
  uv run profiles.py show "Generic PLA @BBL A1" [key ...]
  uv run profiles.py pick process "0.20mm Standard" "Bambu Lab P1S 0.4 nozzle"
  uv run profiles.py flatten "<preset name>" out.json

Bambu Studio's data folder is found per OS; override with env BAMBU_STUDIO_DATA.
"""
import json, os, sys
from pathlib import Path

KINDS = ("machine", "process", "filament")


def data_dir():
    if os.environ.get("BAMBU_STUDIO_DATA"):
        return Path(os.environ["BAMBU_STUDIO_DATA"])
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/BambuStudio"
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA", "")) / "BambuStudio"
    return Path.home() / ".config/BambuStudio"


BBL = data_dir() / "system/BBL"
USER = data_dir() / "user"
_index = None


def index():
    """name -> path for every system and user preset."""
    global _index
    if _index is None:
        if not BBL.exists():
            sys.exit(f"Bambu Studio presets not found at {BBL}. Open Bambu Studio once, or set BAMBU_STUDIO_DATA.")
        _index = {}
        roots = [BBL / k for k in KINDS] + [p for p in USER.glob("*/*") if p.is_dir()]
        for root in roots:
            for f in root.rglob("*.json"):
                try:
                    name = json.loads(f.read_text()).get("name")
                except Exception:
                    continue
                if name:
                    _index.setdefault(name, f)
    return _index


def resolve(name):
    path = index().get(name)
    if not path:
        sys.exit(f"preset not found: {name!r} (try: profiles.py list <kind> <words>)")
    data = json.loads(path.read_text())
    parent = data.get("inherits")
    merged = resolve(parent) if parent else {}
    # Machine presets pull start/end/layer G-code from "template" presets via `include`.
    # Without merging them the CLI writes a generic start G-code (no calibration, wrong temps).
    inc = data.get("include", [])
    if isinstance(inc, str):
        inc = [inc]
    for t in inc:
        tdata = json.loads(index()[t].read_text())
        merged.update({k: v for k, v in tdata.items() if k not in ("name", "instantiation")})
    merged.update(data)
    for k in ("inherits", "include"):
        merged.pop(k, None)
    merged["name"] = name
    return merged


def pick(kind, prefix, machine):
    """First system preset of `kind` whose name starts with `prefix` and that lists `machine` as compatible."""
    hits = []
    for name, path in index().items():
        if f"/{kind}" not in str(path) or not name.startswith(prefix):
            continue
        try:
            comp = resolve(name).get("compatible_printers", [])
        except SystemExit:
            continue
        if machine in comp:
            hits.append(name)
    if not hits:
        sys.exit(f"no {kind} preset starting {prefix!r} is marked compatible with {machine!r}; pass it explicitly")
    return sorted(hits, key=len)[0]


def flatten(name, out):
    d = resolve(name)
    d["from"] = "system"  # the CLI accepts flattened presets marked as system
    Path(out).write_text(json.dumps(d, indent=2))
    return out


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["-h"]
    if cmd == "show":
        d = resolve(args[0])
        for k in args[1:] or sorted(d):
            print(f"{k} = {d.get(k)}")
    elif cmd == "flatten":
        print(flatten(args[0], args[1]))
    elif cmd == "pick":
        print(pick(args[0], args[1], args[2]))
    elif cmd == "list":
        kind, q = args[0], (args[1] if len(args) > 1 else "")
        for n, p in sorted(index().items()):
            if f"/{kind}" in str(p) and q.lower() in n.lower():
                print(n)
    else:
        print(__doc__)
