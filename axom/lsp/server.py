from __future__ import annotations

import json
import re
import sys
from typing import Any, BinaryIO, Dict, List, Optional

from axom.ast_nodes import (
    ClassDecl,
    ComponentDecl,
    FuncDecl,
    PageNode,
    ServerRouteDecl,
    VarDecl,
)
from axom.lexer import Lexer, LexerError
from axom.lsp.catalog import (
    ALL_ENTRIES,
    KIND_CLASS,
    KIND_FUNCTION,
    KIND_VARIABLE,
    STDLIB_MODULES,
    TYPES,
    entries_to_completion_items,
    get_entry,
    get_hover_markdown,
)
from axom.parser import ParseError, Parser
from axom.security import check_project_security
from axom.semantic import analyze_program
from axom.tooling import format_axom


_DOT_ACCESS_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\.\s*[A-Za-z0-9_]*$")
_TYPE_ANNOTATION_RE = re.compile(r":\s*[A-Za-z0-9_]*$")
_HEX_COLOR_RE = re.compile(
    r"(?<![A-Za-z0-9_])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F_])"
)


def _parse_hex_color(hex_str: str) -> Dict[str, float]:
    """Convert #rgb, #rrggbb, or #rrggbbaa into normalized LSP RGBA floats."""
    raw = hex_str.lstrip("#")
    if len(raw) == 3:
        r = int(raw[0] * 2, 16)
        g = int(raw[1] * 2, 16)
        b = int(raw[2] * 2, 16)
        a = 255
    elif len(raw) == 6:
        r = int(raw[0:2], 16)
        g = int(raw[2:4], 16)
        b = int(raw[4:6], 16)
        a = 255
    elif len(raw) == 8:
        r = int(raw[0:2], 16)
        g = int(raw[2:4], 16)
        b = int(raw[4:6], 16)
        a = int(raw[6:8], 16)
    else:
        raise ValueError(f"Unsupported hex color: {hex_str!r}")
    return {
        "red": round(r / 255.0, 4),
        "green": round(g / 255.0, 4),
        "blue": round(b / 255.0, 4),
        "alpha": round(a / 255.0, 4),
    }


def _color_to_hex(color: Dict[str, Any]) -> str:
    """Convert normalized LSP RGBA floats back to #rrggbb or #rrggbbaa."""
    def _byte(key: str, default: float = 0.0) -> int:
        val = float(color.get(key, default))
        return max(0, min(255, round(val * 255.0)))

    r = _byte("red", 0.0)
    g = _byte("green", 0.0)
    b = _byte("blue", 0.0)
    a = _byte("alpha", 1.0)
    if a < 255:
        return f"#{r:02x}{g:02x}{b:02x}{a:02x}"
    return f"#{r:02x}{g:02x}{b:02x}"


def _find_stdlib_member_fallback(word: str) -> Optional[str]:
    """Return hover markdown if `word` matches a known stdlib member."""
    for mod_members in STDLIB_MODULES.values():
        if word in mod_members:
            return get_hover_markdown(mod_members[word])
    return None


class AxomLanguageServer:
    """In-process & stdio JSON-RPC Language Server for AXOM LANG."""

    def __init__(self) -> None:
        self.documents: Dict[str, str] = {}

    def analyze_text(self, text: str) -> List[Dict[str, Any]]:
        diags: List[Dict[str, Any]] = []
        try:
            tokens = Lexer(text).tokenize()
            program = Parser(tokens).parse()
        except (LexerError, ParseError) as err:
            line = max(0, (getattr(err, "line", 1) or 1) - 1)
            diags.append(
                {
                    "range": {
                        "start": {"line": line, "character": 0},
                        "end": {"line": line, "character": 80},
                    },
                    "severity": 1,
                    "source": "axom",
                    "message": str(err),
                }
            )
            return diags

        report = analyze_program(program)
        for err in report.errors:
            line = max(0, (err.line or 1) - 1)
            diags.append(
                {
                    "range": {
                        "start": {"line": line, "character": 0},
                        "end": {"line": line, "character": 80},
                    },
                    "severity": 1,
                    "source": "axom-semantic",
                    "message": err.message,
                }
            )
        for warn in report.warnings:
            line = max(0, (warn.line or 1) - 1)
            diags.append(
                {
                    "range": {
                        "start": {"line": line, "character": 0},
                        "end": {"line": line, "character": 80},
                    },
                    "severity": 2,
                    "source": "axom-semantic",
                    "message": warn.message,
                }
            )

        for finding in check_project_security(program):
            line = max(0, (finding.line or 1) - 1)
            diags.append(
                {
                    "range": {
                        "start": {"line": line, "character": 0},
                        "end": {"line": line, "character": 80},
                    },
                    "severity": 1 if finding.severity == "error" else 2,
                    "source": "axom-security",
                    "code": finding.code,
                    "message": finding.message,
                }
            )

        return diags

    def get_completions(
        self,
        uri: str,
        line: Optional[int] = None,
        character: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        text = self.documents.get(uri, "")

        if line is not None and character is not None and text:
            lines = text.splitlines()
            if 0 <= line < len(lines):
                row = lines[line]
                prefix = row[: max(0, min(character, len(row)))]
                dot_match = _DOT_ACCESS_RE.search(prefix)
                if dot_match:
                    mod_name = dot_match.group(1)
                    if mod_name in STDLIB_MODULES:
                        return entries_to_completion_items(STDLIB_MODULES[mod_name].values())
                if _TYPE_ANNOTATION_RE.search(prefix):
                    return entries_to_completion_items(TYPES.values())

        items = entries_to_completion_items(ALL_ENTRIES.values())
        seen = {item["label"] for item in items}

        if text:
            try:
                prog = Parser(Lexer(text).tokenize()).parse()
                for stmt in prog.statements:
                    label = getattr(stmt, "name", "")
                    if not label or label in seen:
                        continue
                    if isinstance(stmt, FuncDecl):
                        seen.add(label)
                        items.append(
                            {
                                "label": label,
                                "kind": KIND_FUNCTION,
                                "detail": f"kaam {stmt.name}({', '.join(stmt.params)})",
                            }
                        )
                    elif isinstance(stmt, VarDecl):
                        seen.add(label)
                        items.append(
                            {
                                "label": label,
                                "kind": KIND_VARIABLE,
                                "detail": f"pakdo {stmt.name}",
                            }
                        )
                    elif isinstance(stmt, ClassDecl):
                        seen.add(label)
                        items.append(
                            {
                                "label": label,
                                "kind": KIND_CLASS,
                                "detail": f"dhancha {stmt.name}",
                            }
                        )
                    elif isinstance(stmt, ComponentDecl):
                        seen.add(label)
                        items.append(
                            {
                                "label": label,
                                "kind": KIND_CLASS,
                                "detail": f"hissa {stmt.name}",
                            }
                        )
                    elif isinstance(stmt, PageNode):
                        seen.add(label)
                        items.append(
                            {
                                "label": label,
                                "kind": KIND_CLASS,
                                "detail": f"panna {stmt.name}",
                            }
                        )
            except Exception:
                pass
        return items

    def get_hover(self, uri: str, line: int, character: int) -> Optional[Dict[str, Any]]:
        text = self.documents.get(uri, "")
        lines = text.splitlines()
        if line < 0 or line >= len(lines):
            return None
        row = lines[line]
        if not row:
            return None
        idx = min(character, max(0, len(row) - 1))
        start = idx
        while start > 0 and (row[start - 1].isalnum() or row[start - 1] == "_"):
            start -= 1
        end = idx
        while end < len(row) and (row[end].isalnum() or row[end] == "_"):
            end += 1
        word = row[start:end]
        if not word:
            return None

        # Check `<stdlib_mod>.<member>` hover first
        if start > 0 and row[start - 1] == ".":
            mod_end = start - 1
            mod_start = mod_end
            while mod_start > 0 and (row[mod_start - 1].isalnum() or row[mod_start - 1] == "_"):
                mod_start -= 1
            mod_name = row[mod_start:mod_end]
            if mod_name in STDLIB_MODULES and word in STDLIB_MODULES[mod_name]:
                return {
                    "contents": {
                        "kind": "markdown",
                        "value": get_hover_markdown(STDLIB_MODULES[mod_name][word]),
                    }
                }

        entry = get_entry(word)
        if entry is not None:
            return {
                "contents": {
                    "kind": "markdown",
                    "value": get_hover_markdown(entry),
                }
            }

        stdlib_md = _find_stdlib_member_fallback(word)
        if stdlib_md is not None:
            return {"contents": {"kind": "markdown", "value": stdlib_md}}

        try:
            prog = Parser(Lexer(text).tokenize()).parse()
            for stmt in prog.statements:
                if isinstance(stmt, FuncDecl) and stmt.name == word:
                    ret = f": {stmt.return_type}" if stmt.return_type else ""
                    return {
                        "contents": {
                            "kind": "markdown",
                            "value": f"**{stmt.name}** — *User Function*\n\n```axom\nkaam {stmt.name}({', '.join(stmt.params)}){ret}\n```",
                        }
                    }
                if isinstance(stmt, VarDecl) and stmt.name == word:
                    t = f": {stmt.type_ann}" if stmt.type_ann else ""
                    return {
                        "contents": {
                            "kind": "markdown",
                            "value": f"**{stmt.name}** — *Variable*\n\n```axom\npakdo {stmt.name}{t}\n```",
                        }
                    }
                if isinstance(stmt, ClassDecl) and stmt.name == word:
                    return {
                        "contents": {
                            "kind": "markdown",
                            "value": f"**{stmt.name}** — *Class*\n\n```axom\ndhancha {stmt.name}\n```",
                        }
                    }
                if isinstance(stmt, ComponentDecl) and stmt.name == word:
                    return {
                        "contents": {
                            "kind": "markdown",
                            "value": f"**{stmt.name}** — *Component*\n\n```axom\nhissa {stmt.name}\n```",
                        }
                    }
                if isinstance(stmt, PageNode) and stmt.name == word:
                    return {
                        "contents": {
                            "kind": "markdown",
                            "value": f"**{stmt.name}** — *Page*\n\n```axom\npanna {stmt.name}\n```",
                        }
                    }
        except Exception:
            pass
        return None

    def get_document_colors(self, uri: str) -> List[Dict[str, Any]]:
        text = self.documents.get(uri, "")
        colors: List[Dict[str, Any]] = []
        for line_idx, row in enumerate(text.splitlines()):
            for match in _HEX_COLOR_RE.finditer(row):
                colors.append(
                    {
                        "range": {
                            "start": {"line": line_idx, "character": match.start()},
                            "end": {"line": line_idx, "character": match.end()},
                        },
                        "color": _parse_hex_color(match.group(0)),
                    }
                )
        return colors

    def get_color_presentations(
        self,
        color: Dict[str, Any],
        range_obj: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        hex_str = _color_to_hex(color)
        return [
            {
                "label": hex_str,
                "textEdit": {
                    "range": range_obj,
                    "newText": hex_str,
                },
            }
        ]

    def format_document(self, uri: str, options: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        text = self.documents.get(uri, "")
        if not text:
            return []
        opts = options or {}
        indent_size = int(opts.get("tabSize", 4) or 4)
        formatted = format_axom(text, indent_size=indent_size)
        if formatted == text:
            return []
        lines = text.splitlines()
        end_line = max(0, len(lines) - 1)
        end_char = len(lines[-1]) if lines else 0
        if text.endswith("\n"):
            end_line = len(lines)
            end_char = 0
        return [
            {
                "range": {
                    "start": {"line": 0, "character": 0},
                    "end": {"line": end_line, "character": end_char},
                },
                "newText": formatted,
            }
        ]

    def get_symbols(self, uri: str) -> List[Dict[str, Any]]:
        text = self.documents.get(uri, "")
        symbols: List[Dict[str, Any]] = []
        try:
            prog = Parser(Lexer(text).tokenize()).parse()
            for stmt in prog.statements:
                line = max(0, (getattr(stmt, "line", 1) or 1) - 1)
                if isinstance(stmt, (FuncDecl, ClassDecl, ComponentDecl, PageNode, VarDecl)):
                    kind = (
                        12
                        if isinstance(stmt, FuncDecl)
                        else (5 if isinstance(stmt, (ClassDecl, ComponentDecl, PageNode)) else 13)
                    )
                    symbols.append(
                        {
                            "name": stmt.name,
                            "kind": kind,
                            "location": {
                                "uri": uri,
                                "range": {
                                    "start": {"line": line, "character": 0},
                                    "end": {"line": line, "character": 80},
                                },
                            },
                        }
                    )
                elif isinstance(stmt, ServerRouteDecl):
                    symbols.append(
                        {
                            "name": f"server {stmt.path}",
                            "kind": 12,
                            "location": {
                                "uri": uri,
                                "range": {
                                    "start": {"line": line, "character": 0},
                                    "end": {"line": line, "character": 80},
                                },
                            },
                        }
                    )
        except Exception:
            pass
        return symbols

    def handle_message(self, msg: Dict[str, Any]) -> List[Dict[str, Any]]:
        method = msg.get("method", "")
        msg_id = msg.get("id")
        params = msg.get("params") or {}
        outgoing: List[Dict[str, Any]] = []

        if method == "initialize":
            outgoing.append(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "capabilities": {
                            "textDocumentSync": 1,
                            "completionProvider": {"triggerCharacters": [".", ":", "#"]},
                            "hoverProvider": True,
                            "documentSymbolProvider": True,
                            "colorProvider": True,
                            "documentFormattingProvider": True,
                        }
                    },
                }
            )
        elif method == "textDocument/didOpen":
            td = params.get("textDocument") or {}
            uri = td.get("uri", "")
            text = td.get("text", "")
            self.documents[uri] = text
            outgoing.append(
                {
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {"uri": uri, "diagnostics": self.analyze_text(text)},
                }
            )
        elif method == "textDocument/didChange":
            td = params.get("textDocument") or {}
            uri = td.get("uri", "")
            changes = params.get("contentChanges") or []
            if changes:
                text = changes[-1].get("text", "")
                self.documents[uri] = text
                outgoing.append(
                    {
                        "jsonrpc": "2.0",
                        "method": "textDocument/publishDiagnostics",
                        "params": {"uri": uri, "diagnostics": self.analyze_text(text)},
                    }
                )
        elif method == "textDocument/completion":
            uri = (params.get("textDocument") or {}).get("uri", "")
            pos = params.get("position")
            if isinstance(pos, dict):
                line = int(pos.get("line", 0))
                character = int(pos.get("character", 0))
                result = self.get_completions(uri, line=line, character=character)
            else:
                result = self.get_completions(uri)
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": result})
        elif method == "textDocument/hover":
            uri = (params.get("textDocument") or {}).get("uri", "")
            pos = params.get("position") or {}
            outgoing.append(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": self.get_hover(uri, int(pos.get("line", 0)), int(pos.get("character", 0))),
                }
            )
        elif method == "textDocument/documentSymbol":
            uri = (params.get("textDocument") or {}).get("uri", "")
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": self.get_symbols(uri)})
        elif method == "textDocument/documentColor":
            uri = (params.get("textDocument") or {}).get("uri", "")
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": self.get_document_colors(uri)})
        elif method == "textDocument/colorPresentation":
            color = params.get("color") or {}
            range_obj = params.get("range") or {}
            outgoing.append(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": self.get_color_presentations(color, range_obj),
                }
            )
        elif method == "textDocument/formatting":
            uri = (params.get("textDocument") or {}).get("uri", "")
            options = params.get("options") or {}
            outgoing.append(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": self.format_document(uri, options),
                }
            )
        elif method == "shutdown":
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": None})
        elif msg_id is not None:
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": None})

        return outgoing


def _write_lsp_msg(stream: BinaryIO, payload: Dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    stream.write(header + body)
    stream.flush()


def serve_stdio(in_stream: Optional[BinaryIO] = None, out_stream: Optional[BinaryIO] = None) -> int:
    inp = in_stream or sys.stdin.buffer
    out = out_stream or sys.stdout.buffer
    srv = AxomLanguageServer()
    while True:
        headers: Dict[str, str] = {}
        while True:
            raw_line = inp.readline()
            if not raw_line:
                return 0
            line = raw_line.decode("ascii", errors="replace").strip()
            if not line:
                break
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        length = int(headers.get("content-length", "0") or "0")
        if length <= 0:
            continue
        body_bytes = inp.read(length)
        if not body_bytes:
            return 0
        msg = json.loads(body_bytes.decode("utf-8"))
        if msg.get("method") == "exit":
            return 0
        for resp in srv.handle_message(msg):
            _write_lsp_msg(out, resp)
