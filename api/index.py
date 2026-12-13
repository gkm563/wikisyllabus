"""
Vercel Serverless Function entry point for WikiSyllabus API.
Inherits BaseHTTPRequestHandler with the handler class expected by Vercel Python runtime.
"""
import logging
import sys
import os
import json
from http.server import BaseHTTPRequestHandler

# Ensure the root project directory is in the import path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.engine import WikiSyllabusEngine
from core.http_utils import SECURITY_HEADERS, parse_content_length, parse_process_payload

logger = logging.getLogger(__name__)

# Initialize shared engine instance
engine = WikiSyllabusEngine()

class handler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        for header, value in SECURITY_HEADERS:
            self.send_header(header, value)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _send_json(self, payload: dict, status: int = 200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode('utf-8'))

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
        ok_len, length_or_status, len_err = parse_content_length(self.headers.get('Content-Length'))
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
            self._send_json(result, status=200)
        except Exception as exc:
            logger.exception("Error processing syllabus request: %s", exc)
            self._send_json(
                {"success": False, "error": "Internal server error while processing syllabus."},
                status=500,
            )
