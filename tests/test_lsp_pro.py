"""Unit tests for the upgraded AXOM LANG LSP engine and English catalog."""

from __future__ import annotations

import unittest

from axom.frontend.css import CSS_PROP_MAP
from axom.lsp.catalog import (
    ALL_ENTRIES,
    BUILTINS,
    CSS_PROPERTIES,
    HTTP_HELPERS,
    KEYWORDS,
    LIST_METHODS,
    SEO_KEYS,
    STDLIB_MODULES,
    TYPES,
)
from axom.lsp.server import AxomLanguageServer


def _open(srv: AxomLanguageServer, uri: str, text: str) -> list[dict]:
    return srv.handle_message(
        {
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": uri,
                    "languageId": "axom",
                    "version": 1,
                    "text": text,
                }
            },
        }
    )


class TestAxomLspPro(unittest.TestCase):
    def test_initialize_capabilities(self) -> None:
        srv = AxomLanguageServer()
        resps = srv.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(len(resps), 1)
        caps = resps[0]["result"]["capabilities"]
        self.assertEqual(caps["textDocumentSync"], 1)
        self.assertEqual(caps["completionProvider"], {"triggerCharacters": [".", ":", "#"]})
        self.assertTrue(caps["hoverProvider"])
        self.assertTrue(caps["documentSymbolProvider"])
        self.assertTrue(caps["colorProvider"])
        self.assertTrue(caps["documentFormattingProvider"])

    def test_catalog_completeness(self) -> None:
        for kw in ("pakdo", "agar", "warna", "kaam", "bhejo", "dikhao", "lao", "jabtak", "har", "server", "seva", "dhancha", "class"):
            self.assertIn(kw, KEYWORDS)

        for ty in ("ank", "number", "shabd", "text", "tark", "boolean", "suchi", "list", "naksha", "map", "khaali", "void", "kuchbhi", "any", "null"):
            self.assertIn(ty, TYPES)

        for mod in ("math", "ganit", "file", "fayal", "date", "samay", "crypto", "gupt", "env", "mahaul"):
            self.assertIn(mod, STDLIB_MODULES)

        for helper in ("json", "response", "jawaab", "serverStart", "sevaChalaao"):
            self.assertIn(helper, HTTP_HELPERS)

        for builtin in (
            "length", "lambai", "upper", "bada", "lower", "chhota", "trim", "kaato",
            "split", "todDo", "replace", "badlo", "contains", "kyaHai", "khojo",
            "jsonParse", "jsonKholo", "jsonStringify", "jsonBanao",
            "saveData", "yaadRakho", "loadData", "yaadLao", "deleteData", "bhoolJao",
            "round", "goloKaro", "random", "ankChuno",
        ):
            self.assertIn(builtin, BUILTINS)

        for m in ("daalo", "add", "hatao", "remove", "saaf", "clear", "shamil", "includes", "jodoText", "join", "ulta", "reverse", "sajaao", "sort"):
            self.assertIn(m, LIST_METHODS)

        for css_key in CSS_PROP_MAP:
            self.assertIn(css_key, CSS_PROPERTIES)

        for seo_key in (
            "bhasha", "lang", "vivaran", "description", "shabd", "keywords",
            "tasveer", "image", "pata", "url", "lekhak", "author",
            "prakar", "type", "dikhao", "index", "schema",
        ):
            self.assertIn(seo_key, SEO_KEYS)

        self.assertIn("pichheRang", ALL_ENTRIES)

    def test_stdlib_dot_completion(self) -> None:
        cases = {
            "ganit": {"PI", "E", "sqrt", "pow", "abs", "min", "max", "floor", "ceil"},
            "fayal": {"read", "padho", "write", "likho", "exists", "haiKya", "delete", "hatao"},
            "samay": {"now", "abhi", "timestamp", "formatDate"},
            "gupt": {"sha256", "uuid", "base64Encode", "base64Decode"},
            "mahaul": {"get"},
        }
        srv = AxomLanguageServer()
        for mod, expected in cases.items():
            with self.subTest(mod=mod):
                uri = f"file:///test_dot_{mod}.ax"
                line_text = f"pakdo r = {mod}."
                _open(srv, uri, line_text)
                resps = srv.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "textDocument/completion",
                        "params": {
                            "textDocument": {"uri": uri},
                            "position": {"line": 0, "character": len(line_text)},
                        },
                    }
                )
                labels = {item["label"] for item in resps[0]["result"]}
                self.assertEqual(labels, expected)

    def test_type_completion_after_colon(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_type.ax"
        line_text = "pakdo age: "
        _open(srv, uri, line_text)
        resps = srv.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "textDocument/completion",
                "params": {
                    "textDocument": {"uri": uri},
                    "position": {"line": 0, "character": len(line_text)},
                },
            }
        )
        labels = {item["label"] for item in resps[0]["result"]}
        for expected in ("ank", "number", "shabd", "text", "tark", "boolean", "suchi", "list", "naksha", "map", "khaali", "void", "kuchbhi", "any", "null"):
            self.assertIn(expected, labels)

    def test_full_completion_no_duplicates(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_full.ax"
        _open(srv, uri, 'pakdo myCustomVar = "hello"\nkaam myCustomFn() { bhejo 1 }\n')
        resps = srv.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "textDocument/completion",
                "params": {"textDocument": {"uri": uri}},
            }
        )
        labels = [item["label"] for item in resps[0]["result"]]
        self.assertEqual(len(labels), len(set(labels)))
        self.assertIn("myCustomVar", labels)
        self.assertIn("myCustomFn", labels)

    def test_english_hover_docs(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_hover.ax"
        text = (
            "pakdo x = ganit.sqrt(16)\n"
            'roop card { pichheRang: "#2563eb" }\n'
        )
        _open(srv, uri, text)

        def hover(line: int, ch: int) -> str:
            resp = srv.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "textDocument/hover",
                    "params": {"textDocument": {"uri": uri}, "position": {"line": line, "character": ch}},
                }
            )[0]["result"]
            self.assertIsNotNone(resp)
            return resp["contents"]["value"]

        self.assertIn("variable", hover(0, 2).lower())
        self.assertIn("math", hover(0, 11).lower())
        self.assertIn("square root", hover(0, 17).lower())
        self.assertIn("background-color", hover(1, 14).lower())

    def test_document_color_and_presentation(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_color.ax"
        text = 'roop btn { pichheRang: "#2563eb" rang: "#fff" shadowColor: "#11223380" }\n'
        _open(srv, uri, text)

        colors = srv.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 20,
                "method": "textDocument/documentColor",
                "params": {"textDocument": {"uri": uri}},
            }
        )[0]["result"]
        self.assertEqual(len(colors), 3)

        blue = colors[0]
        self.assertAlmostEqual(blue["color"]["red"], 0x25 / 255.0, places=3)
        self.assertAlmostEqual(blue["color"]["green"], 0x63 / 255.0, places=3)
        self.assertAlmostEqual(blue["color"]["blue"], 0xEB / 255.0, places=3)
        self.assertAlmostEqual(blue["color"]["alpha"], 1.0, places=3)

        pres = srv.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 21,
                "method": "textDocument/colorPresentation",
                "params": {
                    "textDocument": {"uri": uri},
                    "color": blue["color"],
                    "range": blue["range"],
                },
            }
        )[0]["result"]
        self.assertEqual(pres[0]["label"].lower(), "#2563eb")
        self.assertEqual(pres[0]["textEdit"]["newText"].lower(), "#2563eb")

    def test_document_formatting(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_fmt.ax"
        raw = 'kaam hello() {\ndikhao "hi"\n}\n'
        _open(srv, uri, raw)

        edits = srv.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 30,
                "method": "textDocument/formatting",
                "params": {
                    "textDocument": {"uri": uri},
                    "options": {"tabSize": 4, "insertSpaces": True},
                },
            }
        )[0]["result"]
        self.assertEqual(len(edits), 1)
        self.assertIn('    dikhao "hi"', edits[0]["newText"])

    def test_security_warning_in_diagnostics(self) -> None:
        srv = AxomLanguageServer()
        uri = "file:///test_sec.ax"
        raw = 'pakdo bad = eval("1 + 1")\n'
        resps = _open(srv, uri, raw)
        self.assertEqual(len(resps), 1)
        self.assertEqual(resps[0]["method"], "textDocument/publishDiagnostics")
        diags = resps[0]["params"]["diagnostics"]
        sec_diags = [d for d in diags if d.get("source") == "axom-security"]
        self.assertTrue(sec_diags, f"expected security diagnostic, got {diags}")
        self.assertEqual(sec_diags[0]["code"], "AXOM_SEC_DANGEROUS_CALL")


if __name__ == "__main__":
    unittest.main()
