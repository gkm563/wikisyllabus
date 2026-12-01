"""
WikiSyllabus Web Application & API Server
Serves the interactive UI and REST API endpoints.
Compatible with standard Python http.server, WSGI (Gunicorn), and Toolforge.
"""

import sys
import os
import json
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import urllib.parse

# Ensure core package is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.engine import WikiSyllabusEngine

engine = WikiSyllabusEngine()
STATIC_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "public" if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")) else "static"
)

class WikiSyllabusHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
        elif path == "/healthz":
            self._send_json({"status": "ok", "app": "WikiSyllabus"})
        else:
            # Check if static asset exists
            clean_path = path.lstrip('/')
            file_path = os.path.join(STATIC_DIR, clean_path)
            if os.path.isfile(file_path):
                content_type = "text/plain"
                if file_path.endswith(".css"): content_type = "text/css"
                elif file_path.endswith(".js"): content_type = "application/javascript"
                elif file_path.endswith(".svg"): content_type = "image/svg+xml"
                elif file_path.endswith(".png"): content_type = "image/png"
                elif file_path.endswith(".ico"): content_type = "image/x-icon"
                elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"): content_type = "image/jpeg"
                self._serve_file(file_path, content_type)
            else:
                self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/process":
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 512 * 1024:
                self._send_json({"success": False, "error": "Payload too large (maximum 512KB)."}, status=413)
                return

            post_body = self.rfile.read(content_length).decode('utf-8')
            try:
                payload = json.loads(post_body)
                raw_text = (
                    payload.get("syllabus_text") or
                    payload.get("syllabus") or
                    payload.get("text") or
                    payload.get("raw_text") or
                    ""
                ).strip()
                target_lang = payload.get("target_lang") or payload.get("lang") or "en"
                fallback_lang = payload.get("fallback_lang") or "en"
                cross_lang = payload.get("cross_lang") or payload.get("cross_check_lang") or "es"
                compared_langs = payload.get("compared_langs") or payload.get("comparison_langs") or []
                if isinstance(compared_langs, str):
                    compared_langs = [c.strip() for c in compared_langs.split(",") if c.strip()]
                use_pivot = payload.get("use_pivot", True)
                if isinstance(use_pivot, str):
                    use_pivot = use_pivot.lower() not in ("false", "0", "no")

                if not raw_text:
                    self._send_json({
                        "success": False,
                        "error": "Syllabus content is required. Please type your syllabus or upload an image."
                    }, status=400)
                    return

                result = engine.process_syllabus(
                    raw_text=raw_text,
                    target_lang=target_lang,
                    fallback_lang=fallback_lang,
                    cross_lang=cross_lang,
                    compared_langs=compared_langs,
                    use_pivot=use_pivot
                )
                self._send_json(result)
            except Exception as e:
                self._send_json({"success": False, "error": str(e)}, status=500)
        else:
            self.send_error(404, "Not Found")

    def _serve_file(self, filepath: str, content_type: str):
        try:
            with open(filepath, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Error reading file: {e}")

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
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
