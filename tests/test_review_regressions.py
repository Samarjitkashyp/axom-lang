from __future__ import annotations

import tempfile
import http.client
import threading
import unittest
from pathlib import Path

from axom.cli import _build_target, cmd_check
from axom.interpreter import AxomRuntimeError, Interpreter
from axom.lexer import Lexer
from axom.parser import Parser
from axom.project import load_program
from axom.semantic import analyze_program
from axom.transpiler import WebTranspiler
from axom.transpiler import TranspileError
from axom.modules.packages import pkg_install, pkg_remove
from axom.stdlib.http_server import AxomBackendServer, _match_route
from axom.frontend.optimizer import lint_accessibility_and_seo
from axom.frontend.css import build_css_rule


class TestReviewRegressions(unittest.TestCase):
    def test_package_commands_reject_traversal_and_do_not_remove_unlisted_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            outside = Path(tmp) / "sentinel"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(ValueError):
                pkg_install(root, "../sentinel@1.0")
            with self.assertRaises(ValueError):
                pkg_remove(root, "../sentinel")
            self.assertTrue((outside / "keep.txt").is_file())

    def test_security_error_makes_check_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "unsafe.ax"
            source.write_text(
                'panna Home { vishay { kadi("click", "javascript:alert(1)") } }',
                encoding="utf-8",
            )
            self.assertEqual(cmd_check(source), 1)

    def test_component_state_declaration_is_module_scoped(self) -> None:
        source = """
        hissa Counter() {
            stithi count = 0
            dabba {
                likho(count)
                dabao("Add") { dabanePar { count = count + 1 } }
            }
        }
        panna Home { vishay { Counter() } }
        """
        bundle = WebTranspiler().transpile(Parser(Lexer(source).tokenize()).parse())
        decl = bundle.js.index("let _c1_count = 0;")
        render_fn = bundle.js.index("function _axomRender()")
        bind_fn = bundle.js.index("function _axomBindEvents()")
        self.assertLess(decl, render_fn)
        self.assertLess(decl, bind_fn)
        self.assertIn("_c1_count = (_c1_count + 1);", bundle.js)

    def test_component_lifecycle_is_scoped_and_not_duplicated_on_route_changes(self) -> None:
        source = '''hissa Card() {
            mount { dikhao("mounted") }
            unmount { dikhao("unmounted") }
            dabba { likho("card") }
        }
        panna Home { vishay { Card() } }
        panna About { vishay { Card() } }
        rasta "/" => Home
        rasta "/about" => About'''
        bundle = WebTranspiler().transpile(Parser(Lexer(source).tokenize()).parse())
        self.assertIn("if (_root && (_root === document || _root.style.display !== 'none') && !_c1_mounted)", bundle.js)
        self.assertIn("_axomRuntime.cleanupScope", bundle.js)
        self.assertIn("_axomBindEvents(); if (target.onLoad", bundle.js)

    def test_route_initialization_waits_for_split_loader_and_page_onload_is_scoped(self) -> None:
        source = """
        pakdo visits = 0
        panna Home { sheershak = "Home" vishay { likho("home") } onLoad { visits = visits + 1 } }
        panna About { sheershak = "About" vishay { likho("about") } onLoad { visits = visits + 10 } }
        rasta "/" => Home
        rasta "/about" => About
        """
        bundle = WebTranspiler().transpile(Parser(Lexer(source).tokenize()).parse(), split_routes=True)
        loader = bundle.js.index("function _axomLoadChunk")
        init = bundle.js.rindex("_axomNavigate(location.pathname + location.search, false);")
        self.assertLess(loader, init)
        self.assertIn('"onLoad": "_axomOnLoad_Home"', bundle.js)
        self.assertIn('"onLoad": "_axomOnLoad_About"', bundle.js)

    def test_undefined_variable_and_assignment_are_reported(self) -> None:
        program = Parser(Lexer('dikhao(missing)\nother = 1').tokenize()).parse()
        report = analyze_program(program)
        self.assertFalse(report.ok)
        messages = "\n".join(err.message for err in report.errors)
        self.assertIn("Undefined variable 'missing'", messages)
        self.assertIn("Assignment to undefined variable 'other'", messages)

    def test_undefined_calls_and_classes_are_reported_but_builtins_work(self) -> None:
        source = 'missingFunction()\npakdo x = naya MissingClass()\nlength("ok")'
        report = analyze_program(Parser(Lexer(source).tokenize()).parse())
        messages = "\n".join(err.message for err in report.errors)
        self.assertIn("Undefined function 'missingFunction'", messages)
        self.assertIn("Undefined class 'MissingClass'", messages)
        self.assertNotIn("Undefined function 'length'", messages)

    def test_class_inside_module_can_be_constructed_in_module_scope(self) -> None:
        source = '''lao "./unused.ax" naamSe m'''
        from axom.ast_nodes import ClassDecl, FuncDecl, ModuleDecl, NewExpr, Program, ReturnStmt
        module = ModuleDecl(
            alias="m",
            statements=[
                ClassDecl(name="Thing", methods=[], line=1),
                FuncDecl(name="make", params=[], body=[ReturnStmt(value=NewExpr(class_name="Thing", args=[], line=1), line=1)], line=1),
            ],
            exports=["Thing", "make"],
        )
        report = analyze_program(Program(statements=[module]))
        self.assertTrue(report.ok, [err.message for err in report.errors])

    def test_terminal_interval_can_be_stopped_and_does_not_keep_process_alive(self) -> None:
        ticked = threading.Event()
        program = Parser(Lexer('every(5) { dikhao("tick") }').tokenize()).parse()
        interpreter = Interpreter(output_fn=lambda _: ticked.set())
        interpreter.run(program)
        self.assertTrue(ticked.wait(1.0))
        interpreter.stop_timers()
        self.assertEqual(interpreter._timers, [])

    def test_imported_module_keeps_filesystem_sandbox(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sandbox"
            root.mkdir()
            outside = Path(tmp) / "secret.txt"
            outside.write_text("secret", encoding="utf-8")
            module = root / "mod.ax"
            module.write_text('pakdo x = fayal.padho("../secret.txt")', encoding="utf-8")
            main = root / "main.ax"
            main.write_text('lao "./mod.ax" naamSe m', encoding="utf-8")
            program, _ = load_program(main)
            with self.assertRaises(AxomRuntimeError):
                Interpreter(fs_root=root).run(program)

    def test_terminal_timeout_is_delayed_and_runs(self) -> None:
        done = threading.Event()
        outputs = []

        def collect(value: str) -> None:
            outputs.append(value)
            done.set()

        program = Parser(Lexer('afterDelay(10) { dikhao("done") }').tokenize()).parse()
        Interpreter(output_fn=collect).run(program)
        self.assertTrue(done.wait(1.0))
        self.assertEqual(outputs, ["done"])

    def test_dynamic_http_route_decodes_parameter_and_rejects_large_body(self) -> None:
        self.assertEqual(_match_route("/users/:id", "/users/A%20B"), {"id": "A B"})
        server = AxomBackendServer([], Interpreter(), port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            conn.putrequest("POST", "/anything")
            conn.putheader("Content-Length", str(8 * 1024 * 1024 + 1))
            conn.endheaders()
            response = conn.getresponse()
            self.assertEqual(response.status, 413)
            conn.close()
        finally:
            server.shutdown()

    def test_failed_build_leaves_previous_output_intact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "not_a_site.ax"
            source.write_text('dikhao("script")', encoding="utf-8")
            out = root / "dist"
            out.mkdir()
            marker = out / "keep.txt"
            marker.write_text("previous", encoding="utf-8")
            with self.assertRaises(TranspileError):
                _build_target(source, out)
            self.assertEqual(marker.read_text(encoding="utf-8"), "previous")

    def test_build_refuses_output_that_contains_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "site.ax"
            source.write_text('panna Home { vishay { likho("ok") } }', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "contains AXOM source file"):
                _build_target(source, root)

    def test_package_reinstall_removes_stale_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            source = root / "source_pkg"
            source.mkdir()
            (source / "index.ax").write_text('pakdo x = 1', encoding="utf-8")
            (source / "old.ax").write_text('pakdo old = 1', encoding="utf-8")
            pkg_install(project, str(source))
            (source / "old.ax").unlink()
            pkg_install(project, str(source))
            self.assertFalse((project / "axom_modules" / "source_pkg" / "old.ax").exists())

    def test_package_relative_spec_resolves_from_project_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            source = project / "vendor" / "tiny.ax"
            source.parent.mkdir(parents=True)
            source.write_text('pakdo value = 1', encoding="utf-8")
            name = pkg_install(project, "vendor/tiny.ax")
            self.assertEqual(name, "tiny")
            self.assertTrue((project / "axom_modules" / "tiny" / "index.ax").is_file())

    def test_dynamic_link_url_binding_uses_runtime_scheme_guard(self) -> None:
        source = '''pakdo linkTarget = "https://example.com"
        panna Home { vishay { kadi("safe", linkTarget) } }'''
        bundle = WebTranspiler().transpile(Parser(Lexer(source).tokenize()).parse())
        self.assertIn('_axomSafeUrl(linkTarget, "#")', bundle.js)

    def test_dynamic_html_attribute_is_bound_and_updated(self) -> None:
        source = '''pakdo hint = "first"
        panna Home { vishay { canvas(10, 10) { data_mode = hint } } }'''
        bundle = WebTranspiler().transpile(Parser(Lexer(source).tokenize()).parse())
        self.assertIn('setAttribute("data-mode", String((hint) ?? \'\'))', bundle.js)

    def test_css_value_preserves_quoted_delimiters_and_rejects_injection(self) -> None:
        css = build_css_rule(".x", [("content", '"a;b}"')])
        self.assertIn('content: "a;b}";', css)
        with self.assertRaisesRegex(ValueError, "declaration delimiter"):
            build_css_rule(".x", [("color", "red; body { display:none")])
        with self.assertRaisesRegex(ValueError, "unsafe URL scheme"):
            build_css_rule(".x", [("background", "url(javascript:alert(1))")])

    def test_a11y_linter_reports_duplicate_ids_and_empty_control_names(self) -> None:
        source = '''panna Home {
            vishay {
                dabao("") { }
                dabba { id = "same" }
                dabba { id = "same" }
            }
        }'''
        warnings = lint_accessibility_and_seo(Parser(Lexer(source).tokenize()).parse())
        self.assertTrue(any("accessible naam" in warning for warning in warnings))
        self.assertTrue(any("duplicate id 'same'" in warning for warning in warnings))

    def test_http_response_headers_reject_newline_injection(self) -> None:
        source = '''server "/" {
            post (req) { bhejo response("ok", 200, {"X-Test": "ok\\r\\nInjected: yes"}) }
        }'''
        program = Parser(Lexer(source).tokenize()).parse()
        server = AxomBackendServer(program.statements, Interpreter(), port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            conn.request("POST", "/")
            response = conn.getresponse()
            self.assertEqual(response.status, 500)
            self.assertNotIn("Injected", str(response.getheaders()))
            conn.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    unittest.main()
