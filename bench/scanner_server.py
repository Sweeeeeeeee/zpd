"""Serve the ZPD geometry scanner on loopback with bounded, local DD-AR search."""

import argparse
import json
import mimetypes
import multiprocessing
import os
import sys
import threading
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ddar.domains import catalog

PAGE = Path(__file__).resolve().parents[1] / "docs/results/index.html"
ARTIFACTS = Path(__file__).resolve().parents[1] / "zpd_darbs"
MATERIAL_ROUTES = {
    "/paper.pdf": ARTIFACTS / "darbs/zpd-review.pdf",
    "/paper-en.pdf": ARTIFACTS / "darbs/zpd-school-en.pdf",
    "/plakats.pdf": ARTIFACTS / "plakats/zpd-plakats-lv.pdf",
    "/plakats-en.pdf": ARTIFACTS / "plakats/zpd-plakats-en.pdf",
    "/slaidi.pdf": ARTIFACTS / "prezentacija/zpd-aizstavesana-lv.pdf",
    "/slaidi-en.pdf": ARTIFACTS / "prezentacija/zpd-aizstavesana-en.pdf",
    "/slaidi.pptx": ARTIFACTS / "prezentacija/zpd-aizstavesana-lv.pptx",
    "/slaidi-en.pptx": ARTIFACTS / "prezentacija/zpd-aizstavesana-en.pptx",
}
PPTX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
POLICIES = ("deduction", "one_point")
MAX_BODY = 32_768


def _solve(construction, policy, domain, ar, hosted):
    from bench.scanner_solver import scan_problem

    from pipeline.solve import Budget

    budget = Budget(time_s=12, load_s=20, cpu_s=15, memory_mb=240) if hosted else None
    return scan_problem(construction, policy, domain, ar, budget=budget, reuse_imports=hosted)


def prepare_worker():
    # Keep the symbolic libraries loaded once on the small public host. Each
    # actual search still gets its own bounded child process.
    import bench.latvia.exact_coordinates  # noqa: F401
    import bench.scanner_solver  # noqa: F401
    import ddar.runner  # noqa: F401
    import newclid.jgex.problem_builder  # noqa: F401
    import newclid.proof_data  # noqa: F401
    import pipeline.search  # noqa: F401

    print(f"Ģeometrijas bibliotēkas ielādētas. Darba procesa pavedieni: {len(os.listdir('/proc/self/task'))}.", flush=True)
    return True


def start_worker(server):
    server.executor = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))
    server.warmup = server.executor.submit(prepare_worker) if server.api_only else None


def service_state(server):
    if server.warmup is None:
        return "ready"
    if not server.warmup.done():
        return "warming"
    return "ready" if server.warmup.exception() is None and server.warmup.result() else "unavailable"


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
            self.json_reply(HTTPStatus.FORBIDDEN, {"error": "Atver skeneri tā vietējā adresē."})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = self.path.partition("?")[0]
        if self.server.api_only and path == "/ready":
            state = service_state(self.server)
            self.json_reply(HTTPStatus.OK if state == "ready" else HTTPStatus.SERVICE_UNAVAILABLE, {"state": state})
            return
        if self.server.api_only and path != "/api/scanner-info":
            self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Šāda adrese nav atrasta."})
            return
        if path in ("/", "/index.html", "/docs/results/index.html"):
            self.reply(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path in MATERIAL_ROUTES and MATERIAL_ROUTES[path].is_file():
            artifact = MATERIAL_ROUTES[path]
            self.reply(HTTPStatus.OK, artifact.read_bytes(),
                       PPTX_CONTENT_TYPE if artifact.suffix == ".pptx" else "application/pdf")
        elif path in ("/prezentacija", "/prezentacija/") or path.startswith("/prezentacija/"):
            filename = path.removeprefix("/prezentacija").strip("/") or "index.html"
            asset = PAGE.parent / "prezentacija" / filename
            if (not filename or Path(filename).name != filename or asset.is_symlink() or
                    asset.suffix not in (".html", ".js", ".css", ".jpg", ".png", ".svg", ".webp") or not asset.is_file()):
                self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Šāda adrese nav atrasta."})
            elif path == "/prezentacija":
                self.send_response(HTTPStatus.MOVED_PERMANENTLY)
                self.send_header("Location", "/prezentacija/")
                self.end_headers()
            else:
                self.reply(HTTPStatus.OK, asset.read_bytes(), mimetypes.guess_type(asset.name)[0])
        elif path == "/api/scanner-info":
            state = service_state(self.server)
            self.json_reply(HTTPStatus.OK, {"available": state == "ready", "state": state,
                                           "hosted": self.server.api_only, "policies": POLICIES, **catalog()})
        else:
            self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Šāda adrese nav atrasta."})

    do_HEAD = do_GET

    def do_POST(self):
        if not self.local_request():
            return
        if self.path.partition("?")[0] != "/api/scan":
            self.json_reply(HTTPStatus.NOT_FOUND, {"error": "Šāda adrese nav atrasta."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Konstrukcija jānosūta JSON formātā."})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length <= 0 or self.headers.get("Transfer-Encoding"):
                raise ValueError
        except ValueError:
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": "Norādi JSON ziņojuma garumu."})
            return
        if length > MAX_BODY:
            self.json_reply(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Iesniegtā konstrukcija ir pārāk gara."})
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
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": "Norādi konstrukciju un atbalstītu meklēšanas veidu."})
            return

        state = service_state(self.server)
        if state != "ready":
            message = "Risinātājs vēl ielādē ģeometrijas bibliotēku." if state == "warming" else "Risinātājs pašlaik nav pieejams."
            self.json_reply(HTTPStatus.SERVICE_UNAVAILABLE, {"error": message, "state": state})
            return
        if not self.server.scan_slot.acquire(blocking=False):
            self.json_reply(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Skeneris pašlaik risina citu uzdevumu. Mēģini vēlreiz, kad tas pabeigts."})
            return
        try:
            result = self.server.executor.submit(_solve, construction, policy,
                                                 data.get("domain", "full"), data.get("ar", True), self.server.api_only).result()
        except ValueError as exc:
            self.json_reply(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except BrokenProcessPool:
            self.server.executor.shutdown(wait=False, cancel_futures=True)
            start_worker(self.server)
            self.json_reply(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Risinātājs apstājās. Mēģini vēlreiz."})
        except Exception:
            self.json_reply(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Vietējais risinātājs nevarēja pabeigt šo pieprasījumu."})
        else:
            self.json_reply(HTTPStatus.OK, result)
        finally:
            self.server.scan_slot.release()


def main():
    parser = argparse.ArgumentParser(description="Palaiž vietējo ģeometrijas skeneri.")
    parser.add_argument("--port", type=int, default=8765, help="Vietējais ports (pēc noklusējuma 8765, ar 0 izvēlas brīvu portu)")
    parser.add_argument("--api-container", action="store_true",
                        help="API izolētā iekšējā konteineru tīklā, aiz vietnes starpniekservera")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Portam jābūt no 0 līdz 65535.")
    if not sys.platform.startswith("linux") or not Path("/proc/self/stat").is_file():
        parser.exit(1, "Risinātāja procesu ierobežošanai vajadzīga Linux vide ar /proc.\n")
    # Match the single-core interactive budget even on a larger research host.
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    if not args.api_container:
        try:
            from ddar import engine  # noqa: F401
            from bench.scanner_solver import scan_problem  # noqa: F401
        except (ImportError, OSError) as exc:
            parser.exit(1, f"Palaid skeneri projekta Newclid Python vidē ({exc}).\n")
        if not PAGE.is_file():
            parser.exit(1, "Vispirms sagatavo skenera lapu ar komandu python -m bench.publish.\n")
    # The solver watchdog starts a process group. Run it from a single-threaded
    # worker while the HTTP server remains responsive to edits and other tabs.
    host = "0.0.0.0" if args.api_container else "127.0.0.1"
    with ThreadingHTTPServer((host, args.port), ScannerHandler) as server:
        server.api_only = args.api_container
        start_worker(server)
        server.scan_slot = threading.Lock()
        print(f"ZPD skeneris: http://127.0.0.1:{server.server_port}/#scanner", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.executor.shutdown()


if __name__ == "__main__":
    main()
