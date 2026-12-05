#!/usr/bin/env python3
"""Static server for the film preview, with HTTP byte-range support.

Safari (and iOS in particular) will not seek in an MP4 served without
`Accept-Ranges: bytes`, and it refuses `206 Partial Content` from a server that
ignores the Range header. Python's stock `http.server` does neither, so this
small subclass adds both, plus the headers needed to embed the video in a page
served from a different preview origin.
"""
from __future__ import annotations

import argparse
import html
import http.server
import os
import re
import socketserver
from pathlib import Path

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


class Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cross-Origin-Resource-Policy", "cross-origin")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        p = Path(path)
        if not p.exists():
            self.send_error(404, "not found")
            return None
        size = p.stat().st_size
        ctype = self.guess_type(path)
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        partial = False
        if rng and size > 0:
            m = RANGE_RE.fullmatch(rng.strip())
            if m:
                a, b = m.group(1), m.group(2)
                if a == "" and b != "":
                    start = max(0, size - int(b))
                elif a != "":
                    start = int(a)
                    end = int(b) if b else size - 1
                    end = min(end, size - 1)
                partial = True
        if start >= size or start < 0:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        length = end - start + 1
        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Last-Modified", self.date_time_string(p.stat().st_mtime))
        self.end_headers()
        f = open(path, "rb")
        f.seek(start)
        self._remaining = length
        self._file = f
        return f

    def copyfile(self, source, outputfile):
        """Stream only the requested slice for partial responses."""
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            super().copyfile(source, outputfile)
            return
        while remaining > 0:
            chunk = source.read(min(256 * 1024, remaining))
            if not chunk:
                break
            try:
                outputfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                return
            remaining -= len(chunk)

    def finish(self):
        f = getattr(self, "_file", None)
        if f:
            try:
                f.close()
            except Exception:
                pass
            self._file = None
        self._remaining = None
        super().finish()

    def log_message(self, fmt, *args):
        pass


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--dir", default="preview")
    ap.add_argument("--bind", default="0.0.0.0")
    args = ap.parse_args()
    root = Path(args.dir).resolve()
    if not root.exists():
        raise SystemExit(f"{root} does not exist")

    def factory(*a, **kw):
        return Handler(*a, directory=str(root), **kw)

    with Server((args.bind, args.port), factory) as httpd:
        print(f"serving {root} on http://{args.bind}:{args.port} (byte ranges enabled)", flush=True)
        httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
