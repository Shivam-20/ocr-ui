#!/usr/bin/env python3
"""Tiny local OCR UI for Ollama vision models. No dependencies.

Usage: python3 server.py [--port 8790]  ->  http://localhost:8790
"""
import argparse
import http.client
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from urllib.parse import urlparse

_u = urlparse(os.environ.get("OCR_OLLAMA_URL", "http://127.0.0.1:11434"))
OLLAMA_HOST = _u.hostname or "127.0.0.1"
OLLAMA_PORT = _u.port or 11434
HERE = os.path.dirname(os.path.abspath(__file__))


def ollama(method, path, body=None):
    conn = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=600)
    conn.request(method, path, body=body, headers={"Content-Type": "application/json"})
    return conn, conn.getresponse()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/models":
            self.models()
        else:
            self.send_error(404)

    def models(self):
        """Installed models that have the 'vision' capability."""
        try:
            conn, r = ollama("GET", "/api/tags")
            tags = json.loads(r.read())
            conn.close()
        except OSError as e:
            return self._json(502, {"error": f"Ollama not reachable: {e}"})
        out = []
        for m in tags.get("models", []):
            conn, r = ollama("POST", "/api/show", json.dumps({"model": m["name"]}))
            info = json.loads(r.read())
            conn.close()
            caps = info.get("capabilities", [])
            if "vision" in caps:
                out.append({"name": m["name"], "size": m.get("size", 0), "capabilities": caps})
        self._json(200, {"models": out})

    def do_POST(self):
        if self.path != "/ocr":
            return self.send_error(404)
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        payload = {
            "model": req["model"],
            "stream": True,
            "think": False,
            "options": {"temperature": 0},
            "messages": [{"role": "user", "content": req["prompt"], "images": [req["image"]]}],
        }
        try:
            conn, r = ollama("POST", "/api/chat", json.dumps(payload))
        except OSError as e:
            return self._json(502, {"error": f"Ollama not reachable: {e}"})
        if r.status != 200:
            body = r.read().decode(errors="replace")
            # Retry without "think" for models that reject it.
            if "think" in body:
                conn.close()
                payload.pop("think")
                conn, r = ollama("POST", "/api/chat", json.dumps(payload))
            if r.status != 200:
                return self._json(r.status, {"error": body or r.read().decode(errors="replace")})
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            for line in r:
                self.wfile.write(line)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass  # client hit Stop
        finally:
            conn.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--host", default="127.0.0.1", help="bind address (0.0.0.0 = expose on LAN)")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    url = f"http://localhost:{a.port}"
    print(f"OCR UI → {url}  (Ctrl+C to stop)")
    if not a.no_browser:
        webbrowser.open(url)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()
