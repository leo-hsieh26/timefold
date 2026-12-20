"""Serve the dashboard (/) and one TimeFold asset (/asset/...), with HTTP Range support for video seeking."""
import functools
import http.server
import os
import re
import sys
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.join(HERE, "dashboard")
SHOT_DIR = os.environ.get("TIMEFOLD_SHOT_DIR")


class Handler(http.server.SimpleHTTPRequestHandler):
    asset_dir = None

    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0]
        if path.startswith("/asset/"):
            rel = path[len("/asset/"):]
            return os.path.join(self.asset_dir, *[p for p in rel.split("/") if p not in ("", "..")])
        rel = path.lstrip("/") or "index.html"
        return os.path.join(DASH, *[p for p in rel.split("/") if p not in ("", "..")])

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)", rng)
        size = os.path.getsize(path)
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else size - 1
        end = min(end, size - 1)
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._remaining = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(65536, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)

    def do_POST(self):                     # verification helper: save dashboard screenshots
        if not self.path.startswith("/__shot") or not SHOT_DIR:
            self.send_error(404); return
        import base64, urllib.parse
        name = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("name", ["shot"])[0]
        data = self.rfile.read(int(self.headers["Content-Length"])).decode()
        with open(os.path.join(SHOT_DIR, os.path.basename(name) + ".png"), "wb") as fp:
            fp.write(base64.b64decode(data.split(",", 1)[1]))
        self.send_response(204); self.end_headers()

    def log_message(self, *a):
        pass


def main(asset, port=8765):
    Handler.asset_dir = os.path.abspath(asset)
    Handler.extensions_map.update({".webp": "image/webp", ".js": "text/javascript", ".mp4": "video/mp4"})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"TimeFold dashboard: {url}  (asset: {Handler.asset_dir})", flush=True)
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    srv.serve_forever()


if __name__ == "__main__":
    main(sys.argv[1], int(os.environ.get("PORT", "8765")))
