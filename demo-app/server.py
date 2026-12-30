
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime, timezone


class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        timestamp = datetime.now(timezone.utc).isoformat()

        print(
            f"[{timestamp}] {self.address_string()} "
            f"{format % args}",
            flush=True,
        )

    def do_GET(self):
        timestamp = datetime.now(timezone.utc).isoformat()

        print(
            f"[{timestamp}] Application request received: {self.path}",
            flush=True,
        )

        message = b"Hello from PHOENIX! My first managed application."

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(message)))
        self.end_headers()
        self.wfile.write(message)


server = HTTPServer(("0.0.0.0", 8080), Handler)

print("PHOENIX Demo Application running on port 8080", flush=True)

server.serve_forever()
