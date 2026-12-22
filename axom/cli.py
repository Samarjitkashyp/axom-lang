"""CLI for AXOM LANG (run, build/banao, dev/chalao, new/naya, version)."""

import argparse
import functools
import http.server
import os
import shutil
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional
from axom import __version__
from axom.frontend import lint_accessibility_and_seo
from axom.interpreter import AxomRuntimeError, Interpreter
from axom.lexer import LexerError
from axom.parser import ParseError
from axom.project import create_project, load_program
from axom.transpiler import TranspileError, WebTranspiler


ASSET_DIRS = ("tasveerein", "images", "assets", "public")


def _copy_static_assets(target_path: Path, out_dir: Path) -> List[str]:
    base_dir = target_path if target_path.is_dir() else target_path.parent
    copied: List[str] = []
    for folder_name in ASSET_DIRS:
        src_dir = base_dir / folder_name
        if src_dir.is_dir():
            dest_dir = out_dir / folder_name
            if src_dir.resolve() != dest_dir.resolve():
                shutil.copytree(src_dir, dest_dir, dirs_exist_ok=True)
                copied.append(folder_name)
    return copied


def _build_target(
    target_path: Path,
    out_dir: Path,
    dev_mode: bool = False,
    single_file: bool = False,
    minify: bool = False,
    hash_assets: bool = False,
    ssr: bool = False,
    sourcemap: bool = False,
    split_routes: bool = False,
) -> List[Path]:
    program, watched_files = load_program(target_path)
    resolved_out = out_dir.resolve()
    for source_file in watched_files:
        resolved_source = source_file.resolve()
        if resolved_out == resolved_source or resolved_out in resolved_source.parents:
            raise ValueError(
                f"Build output directory '{resolved_out}' contains AXOM source file '{resolved_source}'. Choose an output directory outside the source tree."
            )
    from axom.semantic import analyze_program
    sem = analyze_program(program)
    if not sem.ok:
        for err in sem.errors:
            print(f"[Semantic] {err.format()}", file=sys.stderr)
        raise ValueError(sem.errors[0].format())
    from axom.security import check_project_security
    security_errors = [f for f in check_project_security(program) if f.severity == "error"]
    if security_errors:
        for finding in security_errors:
            print(f"[Security:{finding.severity}] {finding.message}", file=sys.stderr)
        raise ValueError(security_errors[0].message)
    bundle = WebTranspiler().transpile(
        program,
        dev_mode=dev_mode,
        single_file=single_file,
        minify=minify,
        hash_assets=hash_assets,
        ssr=ssr,
        sourcemap=sourcemap,
        split_routes=split_routes,
    )
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    stage_dir = out_dir.parent / f".{out_dir.name}.__axom_stage_{uuid.uuid4().hex}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    backup_dir = out_dir.parent / f".{out_dir.name}.__axom_backup_{uuid.uuid4().hex}"
    try:
        (stage_dir / "index.html").write_text(bundle.html, encoding="utf-8")
        if not single_file:
            (stage_dir / bundle.css_filename).write_text(bundle.css, encoding="utf-8")
            (stage_dir / bundle.js_filename).write_text(bundle.js, encoding="utf-8")
            if bundle.sourcemap_json:
                (stage_dir / f"{bundle.js_filename}.map").write_text(bundle.sourcemap_json, encoding="utf-8")
            for chunk_name, chunk_js in bundle.chunks.items():
                (stage_dir / chunk_name).write_text(chunk_js, encoding="utf-8")
            if bundle.sitemap_xml:
                (stage_dir / "sitemap.xml").write_text(bundle.sitemap_xml, encoding="utf-8")
            if bundle.robots_txt:
                (stage_dir / "robots.txt").write_text(bundle.robots_txt, encoding="utf-8")
        copied_assets = _copy_static_assets(target_path, stage_dir)
        if out_dir.exists():
            os.replace(out_dir, backup_dir)
        try:
            os.replace(stage_dir, out_dir)
        except OSError:
            if backup_dir.exists() and not out_dir.exists():
                os.replace(backup_dir, out_dir)
            raise
        if backup_dir.exists():
            shutil.rmtree(backup_dir, ignore_errors=True)
    except Exception:
        if stage_dir.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)
        raise
    if not dev_mode:
        print(f"AXOM build successful -> {out_dir}")
        print(f"  - {out_dir / 'index.html'}")
        if not single_file:
            print(f"  - {out_dir / bundle.css_filename}")
            print(f"  - {out_dir / bundle.js_filename}")
        for asset_dir in copied_assets:
            print(f"  - {out_dir / asset_dir}/ (assets copied)")
    return watched_files


def cmd_run(file_path: Path, allow_fs: Optional[Path] = None) -> int:
    program, _ = load_program(Path(file_path))
    from axom.semantic import analyze_program
    sem = analyze_program(program)
    if not sem.ok:
        for err in sem.errors:
            print(f"[Semantic] {err.format()}", file=sys.stderr)
        return 1
    Interpreter(fs_root=allow_fs).run(program)
    return 0


def cmd_build(
    file_path: Path,
    out_dir: Path,
    dev_mode: bool = False,
    single_file: bool = False,
    minify: bool = False,
    hash_assets: bool = False,
    ssr: bool = False,
    sourcemap: bool = False,
    split_routes: bool = False,
) -> int:
    _build_target(
        Path(file_path),
        out_dir,
        dev_mode=dev_mode,
        single_file=single_file,
        minify=minify,
        hash_assets=hash_assets,
        ssr=ssr,
        sourcemap=sourcemap,
        split_routes=split_routes,
    )
    return 0


def cmd_preview(out_dir: Path = Path("dist"), port: int = 4173) -> int:
    target_dir = Path(out_dir)
    if not target_dir.exists():
        raise FileNotFoundError(f"Build directory not found: {target_dir}. Run 'axom build' first.")

    class PreviewHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            req_path = self.path.split("?", 1)[0].lstrip("/")
            if req_path and not (target_dir / req_path).exists():
                self.path = "/index.html"
            super().do_GET()

        def log_message(self, format, *args):
            pass

    handler = functools.partial(PreviewHandler, directory=str(target_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    print(f"AXOM Preview Server running at http://127.0.0.1:{port} (serving {target_dir})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[axom preview] Stopped.")
    finally:
        server.server_close()
    return 0


def cmd_new(project_dir: Path) -> int:
    target = Path(project_dir)
    create_project(target, target.name)
    print(f"AXOM project created -> {target}")
    print(f"  cd {target}")
    print("  axom chalao .")
    return 0


def cmd_check(target_path: Path) -> int:
    program, watched_files = load_program(Path(target_path))
    from axom.semantic import analyze_program
    sem = analyze_program(program)
    has_pages = any(type(s).__name__ == "PageNode" for s in program.statements)
    warnings: List[str] = [f"[Semantic] {w.format()}" for w in sem.warnings]
    for err in sem.errors:
        print(f"[Semantic] {err.format()}")
    if has_pages:
        WebTranspiler().transpile(program)
        warnings.extend(lint_accessibility_and_seo(program))
    from axom.security import check_project_security
    security_errors = []
    for finding in check_project_security(program):
        message = f"[Security:{finding.severity}] {finding.message}"
        warnings.append(message)
        if finding.severity == "error":
            security_errors.append(message)
    for warn in warnings:
        print(warn)
    if not sem.ok or security_errors:
        print(f"AXOM jaanch asafal: {len(sem.errors)} semantic error(s), {len(security_errors)} security error(s), {len(warnings) - len(security_errors)} warning(s) mile.")
        return 1
    if warnings:
        print(f"AXOM jaanch poora hua: {len(watched_files)} file(s) valid hain, {len(warnings)} warning(s) mile.")
    else:
        print(f"AXOM jaanch safal! {len(watched_files)} file(s) mein koi syntax error ya warning nahi mila.")
    return 0


def _format_rich_error(err: Exception, target_path: Optional[Path]) -> str:
    msg = str(err)
    line_num = getattr(err, "line", None)
    col_num = getattr(err, "column", None)
    if hasattr(err, "token"):
        line_num = getattr(err.token, "line", line_num)
        col_num = getattr(err.token, "column", col_num)
    if target_path and target_path.is_file() and line_num:
        try:
            lines = target_path.read_text(encoding="utf-8").splitlines()
            if 1 <= line_num <= len(lines):
                src_line = lines[line_num - 1]
                caret = " " * max(0, (col_num or 1) - 1) + "^"
                return f"{msg}\n  {line_num} | {src_line}\n    | {caret}"
        except OSError:
            pass
    return msg


def _snapshot_mtimes(paths: List[Path]) -> Dict[Path, float]:
    mtimes: Dict[Path, float] = {}
    for p in paths:
        try:
            mtimes[p] = p.stat().st_mtime
        except OSError:
            pass
    return mtimes


def cmd_dev(file_path: Path, out_dir: Path, port: int = 3000) -> int:
    target = Path(file_path)
    if not target.exists():
        raise FileNotFoundError(f"Target not found: {target}")

    build_version = [str(time.time())]
    watched_files = _build_target(target, out_dir, dev_mode=True)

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

    def scan_files() -> List[Path]:
        if target.is_dir():
            return sorted({p.resolve() for p in target.rglob("*.ax")} | {p.resolve() for p in watched_files})
        return sorted({p.resolve() for p in watched_files} | {target.resolve()})

    watched_files = scan_files()
    last_mtimes = _snapshot_mtimes(watched_files)
    stop_event = threading.Event()

    def watch_loop():
        nonlocal watched_files, last_mtimes
        while not stop_event.is_set():
            time.sleep(0.5)
            try:
                current_files = scan_files()
                current_mtimes = _snapshot_mtimes(current_files)
                changed = next(
                    (p for p in set(current_files) | set(last_mtimes)
                     if current_mtimes.get(p) != last_mtimes.get(p)),
                    None,
                )
                if changed is not None:
                    last_mtimes = current_mtimes
                    try:
                        watched_files = _build_target(target, out_dir, dev_mode=True)
                        watched_files = scan_files()
                        last_mtimes = _snapshot_mtimes(watched_files)
                        build_version[0] = str(time.time())
                        print(f"[axom dev] Rebuilt ({changed.name}) -> browser reloading")
                    except (FileNotFoundError, LexerError, ParseError, TranspileError, ValueError) as err:
                        print(f"[axom dev] Error: {err}", file=sys.stderr)
            except (FileNotFoundError, LexerError, ParseError, TranspileError) as err:
                print(f"[axom dev] Error: {err}", file=sys.stderr)
            except OSError:
                pass

    watcher = threading.Thread(target=watch_loop, daemon=True)
    watcher.start()

    print(f"AXOM Dev Server running at http://127.0.0.1:{port}")
    print(f"Watching {len(watched_files)} file(s) from {target} (Press Ctrl+C to stop)")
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
    run_p.add_argument("target", help="Path to .ax file or project folder")
    run_p.add_argument("--allow-fs", default=None, help="Restrict file/fayal stdlib access to this directory")

    build_p = subparsers.add_parser(
        "build",
        aliases=["banao"],
        help="Compile a .ax file or project folder into HTML/CSS/JS",
    )
    build_p.add_argument("target", help="Path to .ax file or project folder")
    build_p.add_argument("--out", default="dist", help="Output directory (default: dist)")
    build_p.add_argument(
        "--single-file",
        action="store_true",
        help="Bundle HTML, CSS, and JS into a single index.html",
    )
    build_p.add_argument(
        "--minify",
        action="store_true",
        help="Minify HTML, CSS, and JS for production",
    )
    build_p.add_argument(
        "--hash",
        action="store_true",
        help="Add content hash to CSS/JS filenames for cache busting",
    )
    build_p.add_argument(
        "--ssr",
        action="store_true",
        help="Embed SSR initial state snapshot and hydration marker",
    )
    build_p.add_argument(
        "--sourcemap",
        action="store_true",
        help="Generate Source Map v3 (.js.map) for app.js",
    )
    build_p.add_argument(
        "--split",
        action="store_true",
        help="Generate lazy route chunk files per page",
    )

    prev_p = subparsers.add_parser(
        "preview",
        aliases=["dekho"],
        help="Preview production dist/ folder locally",
    )
    prev_p.add_argument("--out", default="dist", help="Output directory (default: dist)")
    prev_p.add_argument("--port", type=int, default=4173, help="Port number (default: 4173)")

    dev_p = subparsers.add_parser(
        "dev",
        aliases=["chalao"],
        help="Start live-reload dev server for a .ax file or project folder",
    )
    dev_p.add_argument("target", nargs="?", default=".", help="Path to .ax file or project folder (default: .)")
    dev_p.add_argument("--out", default="dist", help="Output directory (default: dist)")
    dev_p.add_argument("--port", type=int, default=3000, help="Port number (default: 3000)")

    new_p = subparsers.add_parser(
        "new",
        aliases=["naya"],
        help="Create a new Hinglish AXOM project (sajawat/dimag/hisse/panne)",
    )
    new_p.add_argument("name", help="Project name / directory")

    check_p = subparsers.add_parser(
        "check",
        aliases=["jaanch"],
        help="Validate .ax file or project without writing dist/",
    )
    check_p.add_argument("target", nargs="?", default=".", help="Path to .ax file or project folder (default: .)")

    subparsers.add_parser("version", help="Show AXOM LANG version")

    pkg_p = subparsers.add_parser("package", aliases=["samaan"], help="Manage AXOM packages (init/install/remove/list)")
    pkg_p.add_argument("action", choices=["init", "install", "remove", "list"], help="Package action")
    pkg_p.add_argument("pkg", nargs="?", default=None, help="Package name or local path")
    pkg_p.add_argument("--dir", default=".", help="Project directory (default: .)")

    fmt_p = subparsers.add_parser("format", aliases=["sajaao"], help="Format .ax files or directories")
    fmt_p.add_argument("target", nargs="?", default=".", help="Path to .ax file or directory (default: .)")
    fmt_p.add_argument("--check", action="store_true", help="Check formatting without modifying files")

    subparsers.add_parser("repl", help="Start interactive AXOM LANG REPL")
    subparsers.add_parser("lsp", help="Start AXOM Language Server (stdio JSON-RPC)")

    args = parser.parse_args(argv)

    try:
        if args.command == "version":
            print(f"AXOM LANG v{__version__}")
            return 0
        if args.command == "run":
            fs_dir = Path(args.allow_fs) if args.allow_fs else None
            return cmd_run(Path(args.target), allow_fs=fs_dir)
        if args.command in ("build", "banao"):
            return cmd_build(
                Path(args.target),
                Path(args.out),
                single_file=args.single_file,
                minify=args.minify,
                hash_assets=args.hash,
                ssr=args.ssr,
                sourcemap=args.sourcemap,
                split_routes=args.split,
            )
        if args.command in ("preview", "dekho"):
            return cmd_preview(Path(args.out), port=args.port)
        if args.command in ("dev", "chalao"):
            return cmd_dev(Path(args.target), Path(args.out), port=args.port)
        if args.command in ("new", "naya"):
            return cmd_new(Path(args.name))
        if args.command in ("check", "jaanch"):
            return cmd_check(Path(args.target))
        if args.command in ("package", "samaan"):
            from axom.modules import pkg_init, pkg_install, pkg_list, pkg_remove
            proj = Path(args.dir)
            if args.action == "init":
                m = pkg_init(proj)
                print(f"AXOM package manifest ready -> {m}")
                return 0
            if args.action == "install":
                if not args.pkg:
                    raise ValueError("Package name or path required for 'axom package install'.")
                name = pkg_install(proj, args.pkg)
                print(f"Installed AXOM package '{name}' -> {proj / 'axom_modules' / name}")
                return 0
            if args.action == "remove":
                if not args.pkg:
                    raise ValueError("Package name required for 'axom package remove'.")
                ok = pkg_remove(proj, args.pkg)
                print(f"Removed '{args.pkg}'." if ok else f"Package '{args.pkg}' not in dependencies.")
                return 0
            if args.action == "list":
                items = pkg_list(proj)
                if not items:
                    print("No packages installed.")
                for it in items:
                    print(f"  - {it['name']} ({it['spec']}) [{it['integrity']}]")
                return 0
        if args.command in ("format", "sajaao"):
            from axom.tooling import format_axom
            target = Path(args.target)
            files = [target] if target.is_file() else sorted(target.rglob("*.ax"))
            if not files:
                raise FileNotFoundError(f"No .ax files found at: {target}")
            changed = 0
            for fp in files:
                orig = fp.read_text(encoding="utf-8")
                formatted = format_axom(orig)
                if formatted != orig:
                    changed += 1
                    if not args.check:
                        fp.write_text(formatted, encoding="utf-8")
                        print(f"Formatted -> {fp}")
                    else:
                        print(f"Needs formatting -> {fp}")
            if args.check and changed:
                return 1
            print(f"AXOM format complete: {len(files)} file(s) checked, {changed} updated.")
            return 0
        if args.command == "repl":
            from axom.tooling import run_repl
            return run_repl()
        if args.command == "lsp":
            from axom.lsp import serve_stdio
            return serve_stdio()
        parser.print_help()
        return 0
    except (FileNotFoundError, ValueError, LexerError, ParseError, AxomRuntimeError, TranspileError) as err:
        t_path = Path(getattr(args, "target", "")) if getattr(args, "target", None) else None
        print(_format_rich_error(err, t_path), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
