"""
Vercel Serverless Function entry point for WikiSyllabus API.
Inherits BaseHTTPRequestHandler with the handler class expected by Vercel Python runtime.
"""
import sys
import os
import json
from http.server import BaseHTTPRequestHandler

# Ensure the root project directory is in the import path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.engine import WikiSyllabusEngine

# Initialize shared engine instance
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
        path = self.path.split('?')[0]
        if path.rstrip('/') in ('/api/health', '/health', '/api/healthz', '/healthz'):
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            response = {
                "status": "healthy",
                "service": "WikiSyllabus",
                "version": "1.0.0",
                "platform": "Vercel Serverless"
            }
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"service": "WikiSyllabus API", "status": "running"}).encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 512 * 1024:
            self.send_response(413)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({
                "success": False,
                "error": "Payload too large. Maximum allowed size is 512 KB."
            }).encode('utf-8'))
            return

        post_data = self.rfile.read(content_length)
        try:
            data = json.loads(post_data.decode('utf-8'))
            syllabus = (
                data.get('syllabus_text') or
                data.get('syllabus') or
                data.get('text') or
                data.get('raw_text') or
                ''
            ).strip()
            lang = data.get('target_lang') or data.get('lang') or 'en'
            fallback_lang = data.get('fallback_lang') or 'en'
            cross_lang = data.get('cross_lang') or data.get('cross_check_lang') or 'es'
            compared_langs = data.get('compared_langs') or data.get('comparison_langs') or []
            if isinstance(compared_langs, str):
                compared_langs = [c.strip() for c in compared_langs.split(',') if c.strip()]
            use_pivot = data.get('use_pivot', True)
            if isinstance(use_pivot, str):
                use_pivot = use_pivot.lower() not in ('false', '0', 'no')

            if not syllabus:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({
                    "success": False,
                    "error": "Syllabus content is required. Please type your syllabus or upload an image."
                }).encode('utf-8'))
                return

            result = engine.process_syllabus(
                raw_text=syllabus,
                target_lang=lang,
                fallback_lang=fallback_lang,
                cross_lang=cross_lang,
                compared_langs=compared_langs,
                use_pivot=use_pivot
            )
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
            self.wfile.write(json.dumps({
                "success": False,
                "error": f"Internal server error: {str(e)}"
            }).encode('utf-8'))
