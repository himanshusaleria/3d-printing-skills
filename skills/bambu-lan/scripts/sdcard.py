# /// script
# requires-python = ">=3.9"
# ///
"""Browse, download and upload files on a Bambu printer's SD card over FTPS (needs LAN-only + Developer Mode).

Usage:
  uv run sdcard.py ls [/cache]                    # list a folder (prints sent from Studio land in /cache)
  uv run sdcard.py get "/cache/<file>" [dest_dir] # download (default: current folder)
  uv run sdcard.py put <local.gcode.3mf> [/remote] # upload only; this tool never starts a print

IP: env BAMBU_IP, else auto-found. Access code: env or Bambu Studio's config (see creds.py); never printed.
If `put` hangs after the transfer, compare sizes with `ls`; same size = done, kill it. While it hangs the printer
may refuse new connections.
"""
import ftplib, json, os, socket, ssl, sys
from pathlib import Path

import sys as _s; _s.path.insert(0, str(Path(__file__).parent))
from printer_host import find_host
from creds import creds


class ImplicitFTPS(ftplib.FTP_TLS):
    """Bambu printers use implicit TLS on port 990 with TLS session reuse on data channels."""

    def connect(self, host, port=990, timeout=15):
        self.host, self.port = host, port
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE  # printer uses a self-signed cert
        self.context = ctx
        self.sock = ctx.wrap_socket(socket.create_connection((host, port), timeout), server_hostname=host)
        self.af = self.sock.family
        self.file = self.sock.makefile("r", encoding=self.encoding)
        self.welcome = self.getresp()
        return self.welcome

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        return self.context.wrap_socket(conn, server_hostname=self.host, session=self.sock.session), size

    def upload(self, src, dest, block=65536):
        """STOR without ftplib's TLS unwrap: Bambu printers never answer the TLS close on the data
        channel, so storbinary() hangs forever after the last byte and the printer refuses new
        sessions meanwhile. Close the data socket plainly, give the 226 reply 20 s, then check SIZE."""
        self.voidcmd("TYPE I")
        with self.transfercmd(f"STOR {dest}") as conn, open(src, "rb") as fh:
            while buf := fh.read(block):
                conn.sendall(buf)
        try:
            self.sock.settimeout(20)
            self.voidresp()
        except (socket.timeout, ftplib.Error, OSError):
            pass  # no reply: the size check decides


def connect():
    f = ImplicitFTPS()
    f.connect(find_host())
    f.login("bblp", creds()[1])
    f.prot_p()
    return f


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["-h"]
    if cmd == "ls":
        f = connect()
        f.retrlines(f"LIST {args[0] if args else '/cache'}")
        f.quit()
    elif cmd == "get":
        src = args[0]
        dest = Path(args[1] if len(args) > 1 else ".")
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / Path(src).name
        f = connect()
        with open(out, "wb") as fh:
            f.retrbinary(f"RETR {src}", fh.write)
        f.quit()
        print(out)
    elif cmd == "put":  # upload only — never starts a print
        src = Path(args[0])
        dest = args[1] if len(args) > 1 else f"/{src.name}"
        f = connect()
        f.upload(src, dest)
        f.close()  # not quit(): it can wait on the same missing reply
        g = connect()  # fresh session for the size check
        try:
            remote = g.size(dest)
        finally:
            g.close()
        local = src.stat().st_size
        print(f"{dest}: SD {remote} B, local {local} B -> {'OK' if remote == local else 'MISMATCH'}")
        sys.exit(0 if remote == local else 1)
    else:
        print(__doc__)
