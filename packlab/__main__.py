"""Run PackLab or compare carton assignments for an input manifest."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from .engine import DEMOS, compare

STATIC = Path(__file__).with_name("static")
PAGES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript")}


class Workshop(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def send(self, status, body, media="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def data(self, code, value):
        self.send(code, json.dumps(value, allow_nan=False).encode())

    def local(self):
        if self.headers.get("Host", "").split(":")[0].lower() in ("localhost", "127.0.0.1"):
            return True
        self.data(403, {"error": "Open PackLab on localhost."})
        return False

    def do_GET(self):
        if not self.local():
            return
        if self.path in PAGES:
            path, media = PAGES[self.path]
            self.send(200, (STATIC / path).read_bytes(), media)
        elif self.path == "/api/examples":
            self.data(200, DEMOS)
        else:
            self.data(404, {"error": "Page not found."})

    def do_POST(self):
        if not self.local():
            return
        if self.path != "/api/pack":
            self.data(404, {"error": "Page not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.data(415, {"error": "Send application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 16384:
                self.data(413, {"error": "Request must fit in 16 KiB."})
                return
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or not set(payload) <= {"raw", "grams", "ml"} or "raw" not in payload:
                raise ValueError("Provide the CSV and optional carton capacities.")
            report = compare(**payload)
        except (ValueError, RecursionError) as exc:
            self.data(400, {"error": str(exc)})
        except TimeoutError:
            self.data(408, {"error": "Manifest took too long."})
        else:
            self.data(200, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", default=8155, type=int)
    plan = commands.add_parser("plan")
    plan.add_argument("--example", choices=DEMOS, default="kits")
    plan.add_argument("--csv", type=Path)
    plan.add_argument("--grams", type=int, default=10000)
    plan.add_argument("--ml", type=int, default=10000)
    args = parser.parse_args()
    if args.command == "plan":
        try:
            if args.csv:
                with args.csv.open(encoding="utf-8") as handle:
                    source = handle.read(8193)
            else:
                source = DEMOS[args.example]
            print(json.dumps(compare(source, args.grams, args.ml), indent=2))
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    else:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Workshop) as server:
            print(f"PackLab is running at http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
