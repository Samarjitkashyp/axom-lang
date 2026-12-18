"""CLI for AXOM LANG (run, build, dev, version)."""

import argparse
import functools
import http.server
import sys
import threading
import time
from pathlib import Path
from axom import __version__
from axom.interpreter import AxomRuntimeError, Interpreter
from axom.lexer import Lexer, LexerError
from axom.parser import ParseError, Parser
from axom.transpiler import TranspileError, WebTranspiler


def _parse_file(file_path: Path):
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    source = file_path.read_text(encoding="utf-8")
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def cmd_run(file_path: Path) -> int:
    program = _parse_file(file_path)
    Interpreter().run(program)
    return 0


def cmd_build(
    file_path: Path, out_dir: Path, dev_mode: bool = False, single_file: bool = False
) -> int:
    program = _parse_file(file_path)
    bundle = WebTranspiler().transpile(
        program, dev_mode=dev_mode, single_file=single_file
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(bundle.html, encoding="utf-8")
    if not single_file:
        (out_dir / "style.css").write_text(bundle.css, encoding="utf-8")
        (out_dir / "app.js").write_text(bundle.js, encoding="utf-8")
    if not dev_mode:
        print(f"AXOM build successful -> {out_dir}")
        print(f"  - {out_dir / 'index.html'}")
        if not single_file:
            print(f"  - {out_dir / 'style.css'}")
            print(f"  - {out_dir / 'app.js'}")
    return 0


def cmd_dev(file_path: Path, out_dir: Path, port: int = 3000) -> int:
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    build_version = [str(time.time())]
    cmd_build(file_path, out_dir, dev_mode=True)

    class DevHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/_axom_version":
                data = build_version[0].encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            req_path = self.path.split("?", 1)[0].lstrip("/")
            if req_path and not (out_dir / req_path).exists():
                self.path = "/index.html"
            super().do_GET()

        def log_message(self, format, *args):
            pass  # keep terminal clean

    handler = functools.partial(DevHandler, directory=str(out_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)

    last_mtime = file_path.stat().st_mtime
    stop_event = threading.Event()

    def watch_loop():
        nonlocal last_mtime
        while not stop_event.is_set():
            time.sleep(0.5)
            try:
                mtime = file_path.stat().st_mtime
                if mtime != last_mtime:
                    last_mtime = mtime
                    cmd_build(file_path, out_dir, dev_mode=True)
                    build_version[0] = str(time.time())
                    print(f"[axom dev] Rebuilt {file_path.name} -> browser reloading")
            except (LexerError, ParseError, TranspileError) as err:
                print(f"[axom dev] Error: {err}", file=sys.stderr)
            except OSError:
                pass

    watcher = threading.Thread(target=watch_loop, daemon=True)
    watcher.start()

    print(f"AXOM Dev Server running at http://127.0.0.1:{port}")
    print(f"Watching {file_path} (Press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[axom dev] Stopped.")
    finally:
        stop_event.set()
        server.server_close()
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="axom", description="AXOM LANG CLI")
    subparsers = parser.add_subparsers(dest="command")

    run_p = subparsers.add_parser("run", help="Run a Hinglish .ax script in terminal")
    run_p.add_argument("file", help="Path to .ax file")

    build_p = subparsers.add_parser("build", help="Compile a .ax page into HTML/CSS/JS")
    build_p.add_argument("file", help="Path to .ax file")
    build_p.add_argument("--out", default="dist", help="Output directory (default: dist)")
    build_p.add_argument(
        "--single-file",
        action="store_true",
        help="Bundle HTML, CSS, and JS into a single index.html",
    )

    dev_p = subparsers.add_parser("dev", help="Start live-reload dev server for a .ax page")
    dev_p.add_argument("file", help="Path to .ax file")
    dev_p.add_argument("--out", default="dist", help="Output directory (default: dist)")
    dev_p.add_argument("--port", type=int, default=3000, help="Port number (default: 3000)")

    subparsers.add_parser("version", help="Show AXOM LANG version")

    args = parser.parse_args(argv)

    try:
        if args.command == "version":
            print(f"AXOM LANG v{__version__}")
            return 0
        if args.command == "run":
            return cmd_run(Path(args.file))
        if args.command == "build":
            return cmd_build(
                Path(args.file), Path(args.out), single_file=args.single_file
            )
        if args.command == "dev":
            return cmd_dev(Path(args.file), Path(args.out), port=args.port)
        parser.print_help()
        return 0
    except (FileNotFoundError, LexerError, ParseError, AxomRuntimeError, TranspileError) as err:
        print(str(err), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
