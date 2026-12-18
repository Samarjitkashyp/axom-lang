"""Automated tests for AXOM LANG v0.2."""

import tempfile
import unittest
from pathlib import Path
from axom.cli import cmd_build
from axom.interpreter import Interpreter
from axom.lexer import Lexer
from axom.parser import Parser
from axom.transpiler import WebTranspiler


class TestAxomLang(unittest.TestCase):
    def test_variables_if_and_functions(self):
        code = """
        pakdo x = 10
        pakdo y = 20
        kaam jodo(a, b) {
            bhejo a + b
        }
        pakdo sum = jodo(x, y)
        agar sum == 30 {
            dikhao("Sahi hai: " + sum)
        } warna {
            dikhao("Galat hai")
        }
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["Sahi hai: 30"])

    def test_lists_and_loops(self):
        code = """
        pakdo nums = [10, 20, 30]
        dikhao(nums[1])
        har n mein nums {
            dikhao(n)
        }
        pakdo i = 1
        jabtak i <= 2 {
            dikhao("i=" + i)
            i = i + 1
        }
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["20", "10", "20", "30", "i=1", "i=2"])

    def test_web_transpiler_components_input_and_loop(self):
        code = """
        pakdo naam = "Axom"
        pakdo items = ["One", "Two"]
        component Banner(msg) {
            heading(msg)
        }
        page Home {
            title = "Phase 2"
            body {
                Banner("Welcome " + naam)
                input(naam, "Enter name")
                image("logo.png", "Logo")
                link("Home", "/")
                har it mein items {
                    paragraph(it)
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, dev_mode=True)
        self.assertIn("<title>Phase 2</title>", bundle.html)
        self.assertIn("<input ", bundle.html)
        self.assertIn("<img ", bundle.html)
        self.assertIn("<a ", bundle.html)
        self.assertIn('addEventListener("input"', bundle.js)
        self.assertIn("for (const it of items)", bundle.js)
        self.assertIn("/_axom_version", bundle.js)

    def test_multipage_routing(self):
        code = """
        page Home {
            title = "Home Page"
            body {
                heading("Home")
                link("Go About", "/about")
            }
        }
        page About {
            title = "About Page"
            body {
                heading("About")
            }
        }
        route "/" => Home
        route "/about" => About
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('id="axom-page-Home"', bundle.html)
        self.assertIn('id="axom-page-About"', bundle.html)
        self.assertIn("_axomNavigate", bundle.js)
        self.assertIn('"/about"', bundle.js)
        self.assertEqual(bundle.js.count("const _el_link_2 ="), 1)

    def test_cli_build_writes_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ax_file = tmp_path / "site.ax"
            ax_file.write_text('page Home { body { heading("Hello") } }', encoding="utf-8")
            out_dir = tmp_path / "dist"
            code = cmd_build(ax_file, out_dir)
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "index.html").exists())
            self.assertTrue((out_dir / "style.css").exists())
            self.assertTrue((out_dir / "app.js").exists())


if __name__ == "__main__":
    unittest.main()
