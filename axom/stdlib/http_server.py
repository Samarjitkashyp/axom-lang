from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

MAX_REQUEST_BODY_BYTES = 8 * 1024 * 1024
_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$")


def _validate_response(status: int, headers: Dict[str, str]) -> None:
    if not 100 <= int(status) <= 599:
        raise ValueError(f"Invalid HTTP status code: {status}")
    reserved = {"content-length", "transfer-encoding", "connection"}
    for name, value in headers.items():
        name_text, value_text = str(name), str(value)
        if not _HEADER_NAME_RE.fullmatch(name_text):
            raise ValueError(f"Invalid HTTP response header name: {name_text!r}")
        if "\r" in value_text or "\n" in value_text:
            raise ValueError(f"Invalid newline in HTTP response header {name_text!r}")
        if name_text.lower() in reserved:
            raise ValueError(f"Response header {name_text!r} is managed by AXOM")


def _match_route(pattern: str, req_path: str) -> Optional[Dict[str, str]]:
    if pattern == req_path:
        return {}
    p_segs = [s for s in pattern.strip("/").split("/") if s]
    r_segs = [s for s in req_path.strip("/").split("/") if s]
    if len(p_segs) != len(r_segs):
        return None
    params: Dict[str, str] = {}
    for ps, rs in zip(p_segs, r_segs):
        if ps.startswith(":"):
            params[ps[1:]] = unquote(rs)
        elif ps != rs:
            return None
    return params


class AxomBackendServer:
    def __init__(
        self,
        routes: List[Any],
        interpreter: Any,
        host: str = "127.0.0.1",
        port: int = 8080,
        cors: bool = False,
    ) -> None:
        self.routes = routes
        self.interpreter = interpreter
        self.host = host
        self.cors = cors
        self._interpreter_lock = threading.RLock()

        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_cors(self) -> None:
                if outer.cors:
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
                    self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

            def do_OPTIONS(self) -> None:
                self.send_response(204)
                self._send_cors()
                self.end_headers()

            def _handle(self, method: str) -> None:
                parsed = urlparse(self.path)
                req_path = parsed.path or "/"
                query = {k: (v[0] if len(v) == 1 else v) for k, v in parse_qs(parsed.query).items()}
                if self.headers.get("Transfer-Encoding"):
                    payload = b'{"error":"Transfer-Encoding is not supported"}'
                    self.send_response(501)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(payload)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(payload)
                    self.close_connection = True
                    return
                try:
                    content_len = int(self.headers.get("Content-Length", "0") or "0")
                except ValueError:
                    payload = b'{"error":"Invalid Content-Length"}'
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                if content_len < 0:
                    payload = b'{"error":"Invalid Content-Length"}'
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                if content_len > MAX_REQUEST_BODY_BYTES:
                    payload = b'{"error":"Request body too large"}'
                    self.send_response(413)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(payload)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(payload)
                    self.close_connection = True
                    return
                raw_body = self.rfile.read(content_len).decode("utf-8", errors="replace") if content_len > 0 else ""
                parsed_body: Any = raw_body
                if raw_body and "application/json" in (self.headers.get("Content-Type") or ""):
                    try:
                        parsed_body = json.loads(raw_body)
                    except Exception:
                        parsed_body = raw_body

                matched_handler = None
                path_params: Dict[str, str] = {}
                for route in outer.routes:
                    params = _match_route(route.path, req_path)
                    if params is not None and method in route.handlers:
                        matched_handler = route.handlers[method]
                        path_params = params
                        break

                if matched_handler is None:
                    payload = json.dumps({"error": "Not Found", "path": req_path}).encode("utf-8")
                    self.send_response(404)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return

                req_param, body_stmts = matched_handler
                req_obj = {
                    "path": req_path,
                    "method": method,
                    "query": query,
                    "params": path_params,
                    "body": parsed_body,
                    "headers": dict(self.headers.items()),
                }
                try:
                    with outer._interpreter_lock:
                        res = outer.interpreter._run_http_handler(req_param, req_obj, body_stmts)
                    status_code = 200
                    extra_headers: Dict[str, str] = {}
                    if isinstance(res, dict) and res.get("__axom_json__"):
                        payload = json.dumps(res["body"], ensure_ascii=False).encode("utf-8")
                        ctype = "application/json; charset=utf-8"
                        status_code = int(res.get("status", 200))
                        extra_headers = dict(res.get("headers") or {})
                    elif isinstance(res, dict) and res.get("__axom_response__"):
                        payload = str(res["body"]).encode("utf-8")
                        ctype = "text/plain; charset=utf-8"
                        status_code = int(res.get("status", 200))
                        extra_headers = dict(res.get("headers") or {})
                    elif isinstance(res, (dict, list)):
                        payload = json.dumps(res, ensure_ascii=False).encode("utf-8")
                        ctype = "application/json; charset=utf-8"
                    else:
                        payload = ("" if res is None else str(res)).encode("utf-8")
                        ctype = "text/plain; charset=utf-8"
                    _validate_response(status_code, extra_headers)
                    custom_ctype = next(
                        (str(value) for name, value in extra_headers.items() if str(name).lower() == "content-type"),
                        None,
                    )
                    if custom_ctype is not None:
                        ctype = custom_ctype
                    self.send_response(status_code)
                    self.send_header("Content-Type", ctype)
                    self._send_cors()
                    for hk, hv in extra_headers.items():
                        if str(hk).lower() != "content-type":
                            self.send_header(str(hk), str(hv))
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                except Exception as err:
                    err_payload = json.dumps({"error": str(err)}).encode("utf-8")
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(err_payload)))
                    self.end_headers()
                    self.wfile.write(err_payload)

            def do_GET(self) -> None:
                self._handle("GET")

            def do_POST(self) -> None:
                self._handle("POST")

            def do_PUT(self) -> None:
                self._handle("PUT")

            def do_DELETE(self) -> None:
                self._handle("DELETE")

        self.httpd = ThreadingHTTPServer((host, port), _Handler)
        self.port = self.httpd.server_address[1]

    def serve_forever(self) -> None:
        self.httpd.serve_forever()

    def shutdown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
