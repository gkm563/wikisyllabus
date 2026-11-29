"""
Vercel Serverless Function for /api/process
Processes syllabus text or OCR extractions into a Wikimedia learning pathway.
"""
import sys
import os
import json
from http.server import BaseHTTPRequestHandler

# Ensure root project directory is in sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.engine import WikiSyllabusEngine

# Reusable engine instance with caching
engine = WikiSyllabusEngine()

class handler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps({
            "endpoint": "/api/process",
            "method": "POST",
            "description": "Send JSON payload {'syllabus': str, 'lang': str, 'fallback_lang': str}"
        }).encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 512 * 1024:
            self.send_response(413)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Payload too large. Maximum allowed size is 512 KB."}).encode('utf-8'))
            return

        post_data = self.rfile.read(content_length)
        try:
            data = json.loads(post_data.decode('utf-8'))
            syllabus = data.get('syllabus', '')
            lang = data.get('lang', 'en')
            fallback_lang = data.get('fallback_lang', 'en')

            if not syllabus:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Syllabus content is required."}).encode('utf-8'))
                return

            result = engine.process_syllabus(syllabus, lang, fallback_lang)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
