"""v1.0.0 release metadata, security, backend resilience, and perf tests."""

from __future__ import annotations

import json
import tempfile
import threading
import time
import tomllib
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import axom
from axom.ast_nodes import (
    CallExpr,
    JsImportDecl,
    LaoStmt,
    LinkNode,
    Literal,
    ParagraphNode,
    Program,
    ServerRouteDecl,
    SvgNode,
)
from axom.lexer import Lexer
from axom.parser import Parser
from axom.security import (
    SecurityFinding,
    check_project_security,
    safe_path_join,
    sanitize_ssr_json,
)
from axom.stdlib.http_server import AxomBackendServer
from axom.transpiler import WebTranspiler

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestV1ReleaseMetadata(unittest.TestCase):
    def test_package_version_is_1_0_0(self) -> None:
        self.assertEqual(axom.__version__, "1.2.0")

    def test_pyproject_version_is_1_0_0(self) -> None:
        pyproject_path = REPO_ROOT / "pyproject.toml"
        with pyproject_path.open("rb") as fh:
            data = tomllib.load(fh)
        self.assertEqual(data["project"]["version"], "1.2.0")


class TestSecurityPathJoin(unittest.TestCase):
    def test_allows_safe_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            nested = safe_path_join(root, "pages/home.ax")
            self.assertEqual(nested, root / "pages" / "home.ax")
            self.assertTrue(str(nested).startswith(str(root)))

            normalized = safe_path_join(root, "a/b/../c.ax")
            self.assertEqual(normalized, root / "a" / "c.ax")

    def test_rejects_traversal_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for bad in ("../secret.txt", "pages/../../etc/passwd", "..\\windows\\system32"):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        safe_path_join(root, bad)

    def test_rejects_absolute_and_null_byte_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for bad in ("/etc/passwd", "C:\\Windows\\win.ini", "ok\x00evil.ax"):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        safe_path_join(root, bad)

    def test_rejects_sibling_prefix_bypass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "app"
            root.mkdir()
            sibling = base / "app_secret"
            sibling.mkdir()
            with self.assertRaises(ValueError):
                safe_path_join(root, "../app_secret/key.txt")


class TestSanitizeSsrJson(unittest.TestCase):
    def test_escapes_html_script_breakers_and_ampersand(self) -> None:
        payload = {
            "html": "</script><script>alert('xss')</script>",
            "query": "a=1&b=2",
            "sep": "line1\u2028line2\u2029line3",
        }
        encoded = sanitize_ssr_json(payload)
        self.assertNotIn("<", encoded)
        self.assertNotIn(">", encoded)
        self.assertNotIn("&", encoded)
        self.assertNotIn("\u2028", encoded)
        self.assertNotIn("\u2029", encoded)
        self.assertIn("\\u003c/script\\u003e", encoded)
        self.assertIn("\\u0026", encoded)
        self.assertEqual(json.loads(encoded), payload)


class TestCheckProjectSecurity(unittest.TestCase):
    def test_clean_program_has_no_findings(self) -> None:
        prog = Program(
            statements=[
                LaoStmt(path="components/header.ax", line=1),
                LinkNode(label=Literal("Home", 2), href=Literal("/home", 2), line=2),
                ParagraphNode(text=Literal("Namaste duniya", 3), line=3),
            ]
        )
        self.assertEqual(check_project_security(prog), [])

    def test_detects_path_traversal_in_imports(self) -> None:
        prog = Program(
            statements=[
                LaoStmt(path="../../etc/passwd", line=1),
                JsImportDecl(path="/abs/evil.js", line=2),
            ]
        )
        findings = check_project_security(prog)
        codes = [f.code for f in findings]
        self.assertEqual(codes.count("AXOM_SEC_PATH_TRAVERSAL"), 2)
        self.assertTrue(all(isinstance(f, SecurityFinding) for f in findings))

    def test_detects_xss_svg_uri_and_dangerous_calls(self) -> None:
        prog = Program(
            statements=[
                LinkNode(label=Literal("Click", 1), href=Literal("javascript:alert(1)", 1), line=1),
                SvgNode(content=Literal("<script>alert(1)</script>", 2), line=2),
                ParagraphNode(
                    text=Literal("safe", 3),
                    attrs={"onclick": Literal("evil()", 3)},
                    line=3,
                ),
                CallExpr(callee="eval", args=[Literal("1+1", 4)], line=4),
            ]
        )
        findings = check_project_security(prog)
        codes = {f.code for f in findings}
        self.assertIn("AXOM_SEC_UNSAFE_URI", codes)
        self.assertIn("AXOM_SEC_UNESCAPED_HTML", codes)
        self.assertIn("AXOM_SEC_INLINE_HANDLER", codes)
        self.assertIn("AXOM_SEC_DANGEROUS_CALL", codes)


class _DummyInterpreter:
    def _run_http_handler(self, req_param, req_obj, body_stmts):
        return {"ok": True, "path": req_obj["path"], "body": req_obj["body"]}


class TestBackendHttpServerResilience(unittest.TestCase):
    def setUp(self) -> None:
        routes = [
            ServerRouteDecl(path="/api/echo", handlers={"POST": ("req", []), "GET": ("req", [])}),
        ]
        self.server = AxomBackendServer(routes=routes, interpreter=_DummyInterpreter(), host="127.0.0.1", port=0)
        self.base_url = f"http://127.0.0.1:{self.server.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=2.0)

    def test_unknown_route_returns_404_json(self) -> None:
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(f"{self.base_url}/api/missing", timeout=3)
        self.assertEqual(ctx.exception.code, 404)
        body = json.loads(ctx.exception.read().decode("utf-8"))
        self.assertEqual(body["error"], "Not Found")
        self.assertEqual(body["path"], "/api/missing")

    def test_malformed_json_body_handled_gracefully(self) -> None:
        req = urllib.request.Request(
            f"{self.base_url}/api/echo",
            data=b"{not-valid-json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["body"], "{not-valid-json")

    def test_valid_get_route_returns_200(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/echo", timeout=3) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["path"], "/api/echo")


class TestPerformanceBenchmark(unittest.TestCase):
    def test_lex_parse_transpile_speed(self) -> None:
        source = "\n".join(
            [
                "pakdo count = 0",
                "page Home {",
                '    title = "AXOM v1.0.0"',
                "    body {",
                '        heading("Namaste AXOM")',
                '        paragraph("Fast Hinglish web compiler")',
            ]
            + [f'        paragraph("Line {i}")' for i in range(40)]
            + [
                "    }",
                "}",
            ]
        )
        iterations = 20
        start = time.perf_counter()
        for _ in range(iterations):
            tokens = Lexer(source).tokenize()
            program = Parser(tokens).parse()
            bundle = WebTranspiler().transpile(program)
            self.assertIn("AXOM v1.0.0", bundle.html)
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 2.0, f"{iterations} lex+parse+transpile runs took {elapsed:.3f}s")


class TestV101SecurityWiringAndSemanticLists(unittest.TestCase):
    def test_single_child_list_loop_avoids_div_wrapper(self) -> None:
        code = """
        pakdo items = ["One", "Two"]
        panna Home {
            sheershak = "List"
            vishay {
                suchi {
                    har it mein items {
                        bindu(it)
                    }
                }
            }
        }
        """
        prog = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(prog)
        self.assertIn("document.createDocumentFragment()", bundle.js)
        self.assertIn("_el.setAttribute('data-axom-key', _k);", bundle.js)

    def test_file_stdlib_sandbox_blocks_traversal(self) -> None:
        from axom.interpreter import AxomRuntimeError, Interpreter
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sandbox"
            root.mkdir()
            interp = Interpreter(fs_root=root)
            ok_code = 'fayal.likho("note.txt", "safe")\ndikhao(fayal.padho("note.txt"))'
            outputs = []
            interp.output_fn = outputs.append
            interp.run(Parser(Lexer(ok_code).tokenize()).parse())
            self.assertEqual(outputs, ["safe"])

            bad_code = 'fayal.padho("../secret.txt")'
            with self.assertRaises(AxomRuntimeError):
                interp.run(Parser(Lexer(bad_code).tokenize()).parse())

    def test_ssr_uses_sanitize_ssr_json_for_line_separators(self) -> None:
        code = 'pakdo s = "a\u2028b</script>"\npanna Home { sheershak = "SSR" vishay { likho(s) } }'
        prog = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(prog, ssr=True)
        self.assertIn("\\u003c/script\\u003e", bundle.html)
        self.assertIn("\\u2028", bundle.html)


class TestV110HandlerSourceMapsAndModuleEntry(unittest.TestCase):
    def test_click_and_submit_handlers_emit_sourcemap_segments(self) -> None:
        code = """
        pakdo count = 0
        panna Home {
            sheershak = "Maps"
            vishay {
                dabao("Inc") {
                    dabanePar {
                        count = count + 1
                    }
                }
            }
        }
        """
        prog = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(prog, sourcemap=True)
        sm = json.loads(bundle.sourcemap_json)
        non_empty = [seg for seg in sm["mappings"].split(";") if seg]
        self.assertGreaterEqual(len(non_empty), 2)

    def test_python_m_axom_version_and_vscode_extension(self) -> None:
        import subprocess
        res = subprocess.run(["python", "-m", "axom", "version"], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True)
        self.assertEqual(res.stdout.strip(), "AXOM LANG v1.2.0")
        pkg = json.loads((REPO_ROOT / "vscode-axom" / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["main"], "./src/extension.js")
        self.assertTrue((REPO_ROOT / "vscode-axom" / "src" / "extension.js").is_file())


class TestV120HttpStatusCorsAndModuleSemantics(unittest.TestCase):
    def test_custom_status_headers_and_cors(self) -> None:
        from axom.interpreter import Interpreter
        code = """
        server "/api/items" {
            post {
                bhejo json({ "ok": sahi }, 201, { "X-Axom": "1.2" })
            }
        }
        """
        interp = Interpreter()
        interp.run(Parser(Lexer(code).tokenize()).parse())
        srv = interp.start_server(port=0, background=True, cors=True)
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{srv.port}/api/items",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req) as resp:
                self.assertEqual(resp.status, 201)
                self.assertEqual(resp.headers.get("X-Axom"), "1.2")
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
                self.assertEqual(json.loads(resp.read().decode("utf-8")), {"ok": True})
        finally:
            srv.shutdown()

    def test_semantic_analyzer_flags_undefined_module_export(self) -> None:
        from axom.ast_nodes import ModuleDecl
        from axom.semantic import analyze_program
        prog = Program(statements=[ModuleDecl(alias="m", statements=[], exports=["missingSym"], line=1)])
        rep = analyze_program(prog)
        self.assertFalse(rep.ok)
        self.assertTrue(any("missingSym" in e.message for e in rep.errors))


if __name__ == "__main__":
    unittest.main()
