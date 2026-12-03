"""Printer serial + LAN access code. Env BAMBU_SERIAL / BAMBU_ACCESS_CODE win; otherwise read from Bambu Studio's
config, where it is stored after you bind the printer in LAN mode. Never print these values."""
import json, os, sys
from pathlib import Path


def _conf():
    if sys.platform == "darwin":
        base = Path.home() / "Library/Application Support/BambuStudio"
    elif sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", "")) / "BambuStudio"
    else:
        base = Path.home() / ".config/BambuStudio"
    return Path(os.environ.get("BAMBU_STUDIO_DATA", base)) / "BambuStudio.conf"


def creds():
    serial, code = os.environ.get("BAMBU_SERIAL"), os.environ.get("BAMBU_ACCESS_CODE")
    if serial and code:
        return serial, code
    try:
        d = json.loads(_conf().read_text().split("# MD5")[0])
        s, c = next(iter(d["access_code"].items()))
        return serial or s, code or c
    except Exception:
        raise SystemExit("set BAMBU_SERIAL and BAMBU_ACCESS_CODE (printer screen: Settings > LAN only), "
                         "or bind the printer in Bambu Studio first")
