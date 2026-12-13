"""
WikiSyllabus Web Application & API Server
Serves the interactive UI and REST API endpoints.
Compatible with standard Python http.server, WSGI (Gunicorn), and Toolforge.
"""

import logging
import sys
import os
import json
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import urllib.parse

# Ensure core package is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.engine import WikiSyllabusEngine
from core.http_utils import (
    SECURITY_HEADERS,
    guess_content_type,
    parse_content_length,
    parse_process_payload,
    resolve_safe_static_path,
)

logger = logging.getLogger(__name__)
engine = WikiSyllabusEngine()
STATIC_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "public" if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")) else "static"
)

class WikiSyllabusHandler(BaseHTTPRequestHandler):
    def _send_security_headers(self):
        for header, value in SECURITY_HEADERS:
            self.send_header(header, value)

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_security_headers()
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
        elif path.rstrip("/") in ("/healthz", "/api/health", "/api/healthz"):
            self._send_json({"status": "healthy", "service": "WikiSyllabus", "app": "WikiSyllabus"})
        else:
            safe_file = resolve_safe_static_path(STATIC_DIR, path)
            if safe_file:
                self._serve_file(safe_file, guess_content_type(safe_file))
            else:
                self._send_json({"success": False, "error": "Not Found"}, status=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/process":
            ok_len, length_or_status, len_err = parse_content_length(self.headers.get("Content-Length"))
            if not ok_len:
                self._send_json({"success": False, "error": len_err}, status=length_or_status)
                return

            post_data = self.rfile.read(length_or_status)
            ok_payload, payload_status, parsed_payload = parse_process_payload(post_data)
            if not ok_payload:
                self._send_json(parsed_payload, status=payload_status)
                return

            try:
                result = engine.process_syllabus(**parsed_payload)
                self._send_json(result)
            except Exception as exc:
                logger.exception("Error processing syllabus request: %s", exc)
                self._send_json(
                    {"success": False, "error": "Internal server error while processing syllabus."},
                    status=500,
                )
        else:
            self._send_json({"success": False, "error": "Not Found"}, status=404)

    def _serve_file(self, filepath: str, content_type: str):
        try:
            with open(filepath, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(content)
        except Exception as exc:
            logger.exception("Error serving static file: %s", exc)
            self._send_json({"success": False, "error": "Unable to read requested resource."}, status=500)

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers()
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Override to keep logs clean
        sys.stderr.write(f"[{self.log_date_time_string()}] {format % args}\n")

def run(port: int = 8000):
    server_address = ('', port)
    httpd = ThreadingHTTPServer(server_address, WikiSyllabusHandler)
    httpd.daemon_threads = True
    print(f"=======================================================")
    print(f" WikiSyllabus Server running at http://localhost:{port}/")
    print(f"=======================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.server_close()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    run(port)
