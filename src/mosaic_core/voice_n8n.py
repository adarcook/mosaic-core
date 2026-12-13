"""Short-lived n8n adapter. Only the current stage can run, once."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import time


def serve(steps, port=18761, idle=120):
    remaining = iter(steps.items())
    current = next(remaining)
    value = None
    failure = None

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            nonlocal current, value, failure
            name, action = current
            if (self.headers.get("Host") != f"127.0.0.1:{port}"
                    or "Origin" in self.headers
                    or self.headers.get("X-Mosaic") != "voice"):
                self.send_error(403)
                return
            if self.path != "/" + name:
                self.send_error(409, "Unexpected stage")
                return
            start = time.monotonic()
            try:
                value = action(value)
            except Exception as error:
                failure = error
                self.send_error(500, "See Mosaic terminal")
                return
            current = next(remaining, None)
            stats = {"stage": name, "ms": round(1000 * (time.monotonic() - start))}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(stats).encode())

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print("Armed for one local workflow. Click Execute in n8n.", flush=True)
        while current:
            server.timeout = idle
            before = current
            server.handle_request()
            if failure:
                raise failure
            if current is before:
                raise RuntimeError("No valid stage received. Restart the turn.")
    return value  # Local result only. HTTP responses contain timing data.
