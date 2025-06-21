#!/usr/bin/env python3

"""Simple web server wrapper for Airbridge to make it Railway compatible."""

import os
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import time

from . import run
from . import state

logger = logging.getLogger(__name__)

class AirbridgeHandler(BaseHTTPRequestHandler):
    """HTTP request handler for Airbridge operations."""
    
    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Airbridge Server</title>
    <style>
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
            margin: 0; 
            padding: 40px;
            background-color: #f5f5f5;
        }
        .container { 
            max-width: 800px; 
            margin: 0 auto; 
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .status { 
            padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 8px; 
            margin-bottom: 30px;
        }
        .endpoint { 
            margin: 15px 0; 
            padding: 15px; 
            background: #f8f9fa; 
            border-radius: 6px;
            border-left: 4px solid #007bff;
        }
        h1 { color: #333; margin-bottom: 30px; }
        h2 { color: #555; }
        a { color: #007bff; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Airbridge Server</h1>
        <div class="status">
            <h2>Status: Running</h2>
            <p>Airbridge is ready to process Airbyte data flows.</p>
        </div>
        
        <h2>Available Endpoints:</h2>
        <div class="endpoint">
            <strong>GET /health</strong> - Health check endpoint
        </div>
        <div class="endpoint">
            <strong>POST /run</strong> - Execute Airbridge job (JSON payload required)
        </div>
        <div class="endpoint">
            <strong>GET /status</strong> - Get server status
        </div>
        
        <h2>Documentation</h2>
        <p>This is a lightweight Airbyte data flow server. For detailed usage instructions, 
        please refer to the <a href="https://github.com/superdisco-main/airbridge" target="_blank">Airbridge repository</a>.</p>
    </div>
</body>
</html>"""
            self.wfile.write(html.encode())
            
        elif parsed_path.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                "status": "healthy",
                "service": "airbridge",
                "timestamp": time.time()
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/status':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                "service": "airbridge",
                "status": "running",
                "version": "0.1.0",
                "uptime": time.time() - server_start_time
            }
            self.wfile.write(json.dumps(response).encode())
            
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {"error": "Not found"}
            self.wfile.write(json.dumps(response).encode())
    
    def do_HEAD(self):
        """Handle HEAD requests."""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
        elif parsed_path.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
        elif parsed_path.path == '/status':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
    
    def do_POST(self):
        """Handle POST requests."""
        if self.path == '/run':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                
                # Parse JSON payload
                try:
                    payload = json.loads(post_data.decode('utf-8'))
                except json.JSONDecodeError:
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    
                    response = {"error": "Invalid JSON payload"}
                    self.wfile.write(json.dumps(response).encode())
                    return
                
                # Here you would integrate with the actual Airbridge run logic
                # For now, return a placeholder response
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                
                response = {
                    "status": "accepted",
                    "message": "Airbridge job queued for execution",
                    "payload": payload
                }
                self.wfile.write(json.dumps(response).encode())
                
            except Exception as e:
                logger.error(f"Error processing POST request: {e}")
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                
                response = {"error": "Internal server error"}
                self.wfile.write(json.dumps(response).encode())
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {"error": "Not found"}
            self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        """Override to use Python logging instead of stderr."""
        logger.info(f"{self.address_string()} - {format % args}")

# Global variable to track server start time
server_start_time = time.time()

def run_server():
    """Run the HTTP server."""
    port = int(os.environ.get('PORT', 8000))
    
    server_address = ('', port)
    httpd = HTTPServer(server_address, AirbridgeHandler)
    
    logger.info(f"Starting Airbridge web server on port {port}")
    logger.info(f"Server will be available at http://localhost:{port}")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
        httpd.shutdown()

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    run_server() 