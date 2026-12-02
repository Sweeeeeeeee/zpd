"""Serve the ZPD geometry scanner on loopback with bounded, local DD-AR search."""

import argparse
import json
import multiprocessing
import os
import sys
import threading
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


PAGE = Path(__file__).resolve().parents[1] / "docs/results/index.html"
POLICIES = ("deduction", "one_point")
MAX_BODY = 32_768


def _solve(construction, policy, domain, ar):
    from bench.scanner_solver import scan_problem

    return scan_problem(construction, policy, domain, ar)


def worker_pool():
    return ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))


class ScannerHandler(BaseHTTPRequestHandler):
    server_version = "ZPD"
    timeout = 8

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def json_reply(self, status, data):
        self.reply(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def local_request(self):
        host = self.headers.get("Host", "")
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            allowed.update(("127.0.0.1", "localhost"))
        origin = self.headers.get("Origin")
        if host not in allowed or (origin is not None and origin != "http://" + host):
            self.json_reply(HTTPStatus.FORBIDDEN, {"error": "Open the scanner on its local address."})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = self.path.partition("?")[0]
        if path in ("/", "/index.html", "/docs/results/index.html"):
            self.reply(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/scanner-info":
            self.json_reply(HTTPStatus.OK, {"available": True, "policies": POLICIES})
        else:
            self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Unknown scanner path."})

    do_HEAD = do_GET

    def do_POST(self):
        if not self.local_request():
            return
        if self.path.partition("?")[0] != "/api/scan":
            self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Unknown scanner path."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Send the construction as JSON."})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length <= 0 or self.headers.get("Transfer-Encoding"):
                raise ValueError
        except ValueError:
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": "A fixed-length JSON body is required."})
            return
        if length > MAX_BODY:
            self.json_reply(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "The submitted construction is too long."})
            return
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError
            data = json.loads(body.decode("utf-8"))
            if (not isinstance(data, dict) or not {"construction", "policy"} <= data.keys() or
                    data.keys() - {"construction", "policy", "domain", "ar"}):
                raise ValueError
            construction, policy = data["construction"], data["policy"]
            if not isinstance(construction, str) or policy not in POLICIES:
                raise ValueError
        except (ValueError, RecursionError, TimeoutError):
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": "Supply construction text and a supported search policy."})
            return

        if not self.server.scan_slot.acquire(blocking=False):
            self.json_reply(HTTPStatus.TOO_MANY_REQUESTS, {"error": "A scan is running. Retry after it finishes."})
            return
        try:
            result = self.server.executor.submit(_solve, construction, policy,
                                                 data.get("domain", "full"), data.get("ar", True)).result()
        except ValueError as exc:
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except BrokenProcessPool:
            self.server.executor.shutdown(wait=False, cancel_futures=True)
            self.server.executor = worker_pool()
            self.json_reply(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The solver worker stopped. Retry the scan."})
        except Exception:
            self.json_reply(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "The local solver could not finish this request."})
        else:
            self.json_reply(HTTPStatus.OK, result)
        finally:
            self.server.scan_slot.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Local port (default 8765, 0 selects a free port)")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    if not sys.platform.startswith("linux") or not Path("/proc/self/stat").is_file():
        parser.exit(1, "The DD-AR process limits require Linux with /proc.\n")
    # Match the single-core interactive budget even on a larger research host.
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    try:
        from ddar import engine  # noqa: F401 -- check the actual engine dependencies before advertising it
        from bench.scanner_solver import scan_problem  # noqa: F401
    except (ImportError, OSError) as exc:
        parser.exit(1, f"Start the scanner with the project's Newclid Python environment ({exc}).\n")
    if not PAGE.is_file():
        parser.exit(1, "Build the results page with python -m bench.publish first.\n")
    # The solver watchdog starts a process group. Run it from a single-threaded
    # worker while the HTTP server remains responsive to edits and other tabs.
    with ThreadingHTTPServer(("127.0.0.1", args.port), ScannerHandler) as server:
        server.executor = worker_pool()
        server.scan_slot = threading.Lock()
        print(f"ZPD scanner: http://127.0.0.1:{server.server_port}/#scanner", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.executor.shutdown()


if __name__ == "__main__":
    main()
