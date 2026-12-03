---
name: bambu-lan
description: Use when Claude should see a Bambu Lab printer on the local network - live state, progress, layer, temperatures, AMS slots and colours - or list, download or upload files on its SD card. Read-only by design. Covers LAN-only + Developer Mode setup, finding the printer after its IP changes, and the safety rules for an AI near a printer.
---

# Bambu printer on your LAN (read-only)

Lets Claude answer "What's loaded in slot 3?", "How far along is it?" and "What settings did that job really use?" without anyone walking to the printer.

## Setup (once)

1. **On the printer, turn on LAN-only mode and Developer Mode.** Since Bambu's 2025 firmware, outside software can only reach the printer this way. **This turns off Bambu Cloud and the Handy app for that printer**, so the user decides. Bambu's wiki describes it under "third-party integration".
2. **Credentials.**
   - The printer screen shows the access code; the serial is in its device info.
   - Either set `BAMBU_SERIAL` and `BAMBU_ACCESS_CODE` in the environment, or bind the printer in Bambu Studio with "Bind with Access Code". The scripts then read both from Studio's config.
   - Never print, log or commit the access code.
3. **Install [uv](https://docs.astral.sh/uv/).** The scripts install their own packages.
4. **macOS only:** if you see "No route to host", allow your terminal app under System Settings → Privacy & Security → Local Network.

## Commands

```bash
uv run scripts/printer_host.py [--scan]     # find the printer (env BAMBU_IP wins; IP cached; else scans your /24)
uv run scripts/printer_status.py            # state, progress, layer, temps, fan, nozzle, AMS slots
uv run scripts/printer_status.py raw        # full status JSON
uv run scripts/sdcard.py ls /cache          # jobs sent from Bambu Studio land in /cache
uv run scripts/sdcard.py get "/cache/<file>.gcode.3mf" [dest]
uv run scripts/sdcard.py put out/x.gcode.3mf   # upload only
```

Read a downloaded job with `bambu-slice`'s `check_gcode.py` to see what really printed.

## Safety rules

- **Never start, stop, pause or heat a print.** These scripts can't, on purpose. The human looks at the Preview and presses Print.
- The printer allows only a few MQTT connections at once. Close the scripts when you're done, and don't poll in a tight loop.
- If `sdcard.py put` hangs after the transfer, compare file sizes with `ls`. If they match, the upload finished, so kill the process. While it hangs, the printer may refuse new connections.
- The IP changes when the router hands out a new address. The scripts rescan by themselves. The permanent fix is a DHCP reservation on the router. Bambu Studio doesn't rescan, so bind it again with the new IP.
- **If you add a Bambu MCP server:** some bind a REST API with no login and a camera stream to every network interface by default. Bind them to 127.0.0.1.
