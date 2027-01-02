"""Puts the web page together in _site: the page, the real rules and Python for the browser.

python scripts/build_demo.py          build
python scripts/build_demo.py --serve  build, and open it on http://localhost:8126
"""

import base64
import functools
import hashlib
import http.server
import io
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import tzdata

ROOT = Path(__file__).parents[1]
OUT = ROOT / "_site"
PYODIDE = "https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz"
# The same checksum that npm uses. Another file than the one I tested stops the build.
SHA512 = "74Wq1kXOC+CCEzAfxuRAO701nAcCMLjf8NrwvWpu8S41dVMXwXmLQ05dYB+F4e46AdnGo0oq7YHSVUpHsoarLQ=="
NEEDED = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip")
NEEDED += ("pyodide-lock.json",)
PROGRAM = ("simulate.py", "flow.json", "app/flow.json", "app/screen.yaml")
PROGRAM += ("demo_site/__init__.py", "demo_site/playground.py", "demo_site/fpl.json")


def get_python() -> None:
    folder, done = OUT / "pyodide", OUT / "pyodide" / "checksum.txt"
    if done.exists() and done.read_text() == SHA512:
        return
    with urllib.request.urlopen(PYODIDE, timeout=60) as answer:
        data = answer.read()
    if base64.b64encode(hashlib.sha512(data).digest()).decode() != SHA512:
        raise SystemExit("Pyodide does not have the expected checksum")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as package:
        for name in NEEDED:
            (folder / name).write_bytes(package.extractfile(f"package/{name}").read())
    done.write_text(SHA512)  # last, so that a build that was stopped starts again


def build() -> None:
    for old in OUT.glob("*"):  # files that are no longer in site/ must not be published
        if old.name != "pyodide":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    get_python()
    shutil.copytree(ROOT / "site", OUT, dirs_exist_ok=True)
    with zipfile.ZipFile(OUT / "program.zip", "w", zipfile.ZIP_DEFLATED) as package:
        for name in PROGRAM:
            package.write(ROOT / name, name)
        # The browser's Python has no time zones of its own.
        zones = Path(tzdata.__file__).parent
        for name in ("__init__.py", "zoneinfo/__init__.py", "zoneinfo/Europe/__init__.py", "zoneinfo/Europe/Oslo"):
            package.write(zones / name, f"tzdata/{name}")


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64  # the page asks for many pictures at once


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = http.server.SimpleHTTPRequestHandler.extensions_map | {
        ".mjs": "text/javascript",
        ".js": "text/javascript",
        ".wasm": "application/wasm",
    }

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    build()
    print("Built _site")
    if "--serve" in sys.argv:
        print("http://localhost:8126")
        address = ("127.0.0.1", 8126)
        handler = functools.partial(Handler, directory=OUT)
        Server(address, handler).serve_forever()
