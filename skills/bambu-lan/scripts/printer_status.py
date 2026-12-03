# /// script
# requires-python = ">=3.9"
# dependencies = ["paho-mqtt>=2"]
# ///
"""Read a Bambu printer's live status over local MQTT (LAN-only + Developer Mode). Read-only: it never starts,
stops, heats or changes anything.

Usage:
  uv run printer_status.py          # state, progress, layer, temps, fan, nozzle, AMS slots
  uv run printer_status.py raw      # the full status JSON

The printer sends partial updates; this merges them and waits for the subscription before asking for a full push.
Skipping either gives blank AMS slots or a timeout. Printers allow only a few MQTT clients at once.
"""
import json, ssl, sys, threading, time
from pathlib import Path

import paho.mqtt.client as mqtt

sys.path.insert(0, str(Path(__file__).parent))
from printer_host import find_host
from creds import creds


def deep_merge(dst, src):
    """Merge a status delta into the full state. Lists of dicts with an "id" merge item by item."""
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            deep_merge(dst[k], v)
        elif (isinstance(v, list) and isinstance(dst.get(k), list) and v and all(isinstance(i, dict) and "id" in i for i in v)
              and all(isinstance(i, dict) and "id" in i for i in dst[k])):
            by_id = {i["id"]: i for i in dst[k]}
            for item in v:
                if item["id"] in by_id:
                    deep_merge(by_id[item["id"]], item)
                else:
                    dst[k].append(item)
        else:
            dst[k] = v
    return dst


class Printer:
    def __init__(self, host=None):
        self.serial, code = creds()
        self.host = host or find_host()
        self.state = {}
        self.last_msg = 0  # time of the last MQTT message (lets a caller spot a lost link)
        self.got = threading.Event()
        self.subscribed = threading.Event()
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.username_pw_set("bblp", code)
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE  # printer's self-signed cert
        c.tls_set_context(ctx)
        c.on_connect = lambda cl, u, f, rc, p=None: cl.subscribe(f"device/{self.serial}/report")
        c.on_subscribe = lambda *a: self.subscribed.set()
        c.on_message = self._msg
        c.connect(self.host, 8883, 30)
        c.loop_start()
        self.c = c

    def _msg(self, cl, u, m):
        self.last_msg = time.time()
        data = json.loads(m.payload)
        if "print" in data:
            deep_merge(self.state, data["print"])  # A1 sends partial deltas; merge, don't replace
            if slots(self.state) and "gcode_state" in self.state:  # full picture received
                self.got.set()

    def publish(self, payload):
        self.c.publish(f"device/{self.serial}/request", json.dumps(payload))

    def refresh(self, timeout=20):
        """Ask for a full status push; wait until subscribed first, retry every 4 s."""
        end = time.time() + timeout
        self.subscribed.wait(timeout)
        self.got.clear()
        while time.time() < end:
            self.publish({"pushing": {"sequence_id": "0", "command": "pushall"}})
            if self.got.wait(4):
                return self.state
        raise TimeoutError("no status from printer (check IP / Developer Mode / too many MQTT clients)")

    def close(self):
        self.c.loop_stop()
        self.c.disconnect()


def slots(s):
    out = []
    for ams in s.get("ams", {}).get("ams", []):
        for t in ams.get("tray", []):
            out.append((int(ams["id"]), int(t["id"]), t))
    return out


def show(s):
    print(f"state: {s.get('gcode_state')}  progress: {s.get('mc_percent')}%  layer {s.get('layer_num')}/{s.get('total_layer_num')}"
          f"  file: {s.get('subtask_name')}")
    print(f"nozzle: {s.get('nozzle_temper')}/{s.get('nozzle_target_temper')}°C  bed: {s.get('bed_temper')}/{s.get('bed_target_temper')}°C"
          f"  part fan: {s.get('cooling_fan_speed')}  nozzle: {s.get('nozzle_diameter')} {s.get('nozzle_type')}")
    print("AMS slots:")
    for ams_id, tid, t in slots(s):
        if not t.get("tray_type"):
            print(f"  slot {tid+1}: empty / not set")
            continue
        print(f"  slot {tid+1}: {t.get('tray_type')} colour #{t.get('tray_color','')[:6]} "
              f"profile {t.get('tray_info_idx')} temps {t.get('nozzle_temp_min')}-{t.get('nozzle_temp_max')}°C "
              f"K={t.get('k')}")


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["status"])[0]
    if cmd not in ("status", "raw"):
        sys.exit(__doc__)
    p = Printer()
    try:
        s = p.refresh()
        print(json.dumps(s, indent=1)[:20000]) if cmd == "raw" else show(s)
    finally:
        p.close()
