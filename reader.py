"""Local reader. Open to the local network unless started with --local. No write endpoints, cookies or external dependencies at runtime beyond Markdown."""

import argparse
import json
import mimetypes
import re
import socket
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / "library"
STATIC = ROOT / "web"
parser = MarkdownIt("commonmark", {"html": False, "breaks": True})


def render(source):
    return (
        parser.render(source)
        .replace('src="../../images/', 'src="/images/')
        .replace('href="../../images/', 'href="/images/')
    )


def catalog():
    return json.loads((LIBRARY / "index.json").read_text())


def lan_address():
    # Connecting a UDP socket sends nothing; it only picks the outgoing interface.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("10.254.254.254", 1))
            return probe.getsockname()[0]
        except OSError:
            return None


def chapter(row):
    result = {"credits": render(row.get("credits", ""))}
    for lang in ["english", "japanese", "original"]:
        path = LIBRARY / lang / row["file"]
        if path.exists():
            result[lang] = render(path.read_text())
    if result.get("original") == result.get("english"):
        result.pop("original", None)
    return result


class Reader(BaseHTTPRequestHandler):
    shared = False

    def send(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header(
            "Cache-Control",
            "no-store"
            if not kind.startswith(("image/", "video/"))
            else "max-age=86400",
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def json(self, data):
        self.send(
            json.dumps(data, ensure_ascii=False).encode(),
            "application/json; charset=utf-8",
        )

    def do_GET(self):
        if not self.shared and self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.send_error(403)
        url = self.path.split("?")[0]
        if url == "/catalog":
            index = catalog()
            for row in index["chapters"]:
                row.pop("credits", None)
            return self.json(index)
        if match := re.fullmatch(r"/chapter/(\d+)", url):
            for row in catalog()["chapters"]:
                if row["id"] == int(match[1]):
                    return self.json(chapter(row))
        if url in ("/", "/reader.js", "/reader.css", "/star.svg"):
            path = STATIC / (url[1:] or "index.html")
        elif re.fullmatch(r"/images/[\w-]+\.(?:png|webp|gif|jpg|avif|mp4)", url):
            path = LIBRARY / url[1:]
        else:
            return self.send_error(404)
        if not path.is_file():
            return self.send_error(404)
        self.send(path.read_bytes(), mimetypes.guess_type(path)[0])


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--open", action="store_true")
    args.add_argument("--port", type=int, default=7270)
    args.add_argument(
        "--local", action="store_true", help="accept connections from this computer only"
    )
    opts = args.parse_args()
    Reader.shared = not opts.local
    host = "127.0.0.1" if opts.local else "0.0.0.0"
    with ThreadingHTTPServer((host, opts.port), Reader) as server:
        url = f"http://127.0.0.1:{opts.port}/"
        print("Re:Zero reader at", url, flush=True)
        if Reader.shared:
            lan = lan_address()
            print(
                "Sharing on your network at",
                f"http://{lan}:{opts.port}/" if lan else f"port {opts.port}",
                flush=True,
            )
        if opts.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
