#!/usr/bin/env python3
"""Expose Magnitude's /inference/v1 as /v1 on port 8000 for the local scripts."""
import http.client
import http.server
import json
import os
import socketserver
import sys

LISTEN = ("127.0.0.1", int(os.environ.get("PROXY_PORT", "8000")))
UPSTREAM = ("127.0.0.1", int(os.environ.get("UPSTREAM_PORT", "10100")))


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[mag-v1-proxy] " + (fmt % args) + "\n")

    def _proxy(self):
        path = self.path
        if path.startswith("/v1/") or path == "/v1" or path.startswith("/v1?"):
            path = "/inference" + path
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else None
        if (body and self.command == "POST" and path.startswith("/inference/v1/chat/completions")
                and (self.headers.get("Content-Type") or "").lower().startswith("application/json")):
            effort = os.environ.get("MAG_REASONING_EFFORT", "low")
            try:
                doc = json.loads(body)
                if isinstance(doc, dict) and effort and not doc.get("reasoning_effort"):
                    doc["reasoning_effort"] = effort
                    body = json.dumps(doc).encode()
            except Exception:
                pass
        headers = {
            k: v
            for k, v in self.headers.items()
            if k.lower() not in ("host", "connection", "accept-encoding", "content-length")
        }
        if body is not None:
            headers["Content-Length"] = str(len(body))
        headers["Host"] = "127.0.0.1:%d" % UPSTREAM[1]
        headers["Connection"] = "close"
        conn = http.client.HTTPConnection(*UPSTREAM, timeout=3600)
        try:
            conn.request(self.command, path, body=body, headers=headers)
            resp = conn.getresponse()
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                if k.lower() in ("transfer-encoding", "connection", "content-length", "server", "date"):
                    continue
                self.send_header(k, v)
            cl = resp.getheader("Content-Length")
            if cl is not None and not resp.chunked:
                self.send_header("Content-Length", cl)
            self.send_header("Connection", "close")
            self.end_headers()
            while True:
                chunk = resp.read(4096)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
            self.close_connection = True
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            try:
                self.send_response(502)
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(str(exc).encode())
            except Exception:
                pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    do_GET = do_POST = do_PUT = do_DELETE = do_OPTIONS = _proxy


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    print("proxy %s -> %s" % (LISTEN, UPSTREAM), flush=True)
    Server(LISTEN, Handler).serve_forever()
