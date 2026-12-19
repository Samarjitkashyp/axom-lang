from __future__ import annotations

import json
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
from axom.parser import ParseError, Parser
from axom.semantic import analyze_program


_KEYWORD_DOCS: Dict[str, str] = {
    "pakdo": "Variable declaration: `pakdo naam = \"Axom\"` or `pakdo age: ank = 25`",
    "kaam": "Function declaration: `kaam jodo(a: number, b: number): number { bhejo a + b }`",
    "bhejo": "Return statement inside a function or server handler.",
    "bhejoBahar": "Export a symbol from an AXOM module (`export` / `bhejoBahar`).",
    "dikhao": "Print output to terminal or console.",
    "agar": "Conditional statement (`if`).",
    "warna": "Fallback branch (`else`).",
    "jabtak": "While loop (`while`).",
    "har": "Iterate over items (`har x mein list { ... }`).",
    "hissa": "Reusable UI component (`component` / `hissa`).",
    "stithi": "Component reactive state (`state` / `stithi`).",
    "panna": "Web page block (`page` / `panna`).",
    "rasta": "Route mapping (`rasta \"/\" => Home`).",
    "server": "Backend HTTP route handler (`server \"/api\" { get { ... } }`).",
    "seva": "Hinglish alias for `server` backend HTTP route block.",
    "ganit": "Standard library math module (`ganit.sqrt`, `ganit.PI`, `ganit.pow`).",
    "fayal": "Standard library file module (`fayal.padho`, `fayal.likho`).",
    "samay": "Standard library date/time module (`samay.abhi`, `samay.timestamp`).",
    "gupt": "Standard library crypto module (`gupt.sha256`, `gupt.uuid`).",
    "mahaul": "Standard library environment module (`mahaul.get`).",
    "lao": "Import file or module (`lao math as ganit`).",
}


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
        return diags

    def get_completions(self, uri: str) -> List[Dict[str, Any]]:
        items = [
            {"label": kw, "kind": 14, "detail": doc}
            for kw, doc in _KEYWORD_DOCS.items()
        ]
        text = self.documents.get(uri, "")
        if text:
            try:
                prog = Parser(Lexer(text).tokenize()).parse()
                for stmt in prog.statements:
                    if isinstance(stmt, FuncDecl):
                        items.append({"label": stmt.name, "kind": 3, "detail": f"kaam {stmt.name}({', '.join(stmt.params)})"})
                    elif isinstance(stmt, VarDecl):
                        items.append({"label": stmt.name, "kind": 6, "detail": f"pakdo {stmt.name}"})
                    elif isinstance(stmt, ClassDecl):
                        items.append({"label": stmt.name, "kind": 7, "detail": f"dhancha {stmt.name}"})
                    elif isinstance(stmt, ComponentDecl):
                        items.append({"label": stmt.name, "kind": 7, "detail": f"hissa {stmt.name}"})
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
        if word in _KEYWORD_DOCS:
            return {"contents": {"kind": "markdown", "value": f"**{word}**\n\n{_KEYWORD_DOCS[word]}"}}
        try:
            prog = Parser(Lexer(text).tokenize()).parse()
            for stmt in prog.statements:
                if isinstance(stmt, FuncDecl) and stmt.name == word:
                    ret = f": {stmt.return_type}" if stmt.return_type else ""
                    return {"contents": {"kind": "markdown", "value": f"`kaam {stmt.name}({', '.join(stmt.params)}){ret}`"}}
                if isinstance(stmt, VarDecl) and stmt.name == word:
                    t = f": {stmt.type_ann}" if stmt.type_ann else ""
                    return {"contents": {"kind": "markdown", "value": f"`pakdo {stmt.name}{t}`"}}
        except Exception:
            pass
        return None

    def get_symbols(self, uri: str) -> List[Dict[str, Any]]:
        text = self.documents.get(uri, "")
        symbols: List[Dict[str, Any]] = []
        try:
            prog = Parser(Lexer(text).tokenize()).parse()
            for stmt in prog.statements:
                line = max(0, (getattr(stmt, "line", 1) or 1) - 1)
                if isinstance(stmt, (FuncDecl, ClassDecl, ComponentDecl, PageNode, VarDecl)):
                    kind = 12 if isinstance(stmt, FuncDecl) else (5 if isinstance(stmt, (ClassDecl, ComponentDecl, PageNode)) else 13)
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
                            "completionProvider": {"triggerCharacters": ["."]},
                            "hoverProvider": True,
                            "documentSymbolProvider": True,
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
            outgoing.append({"jsonrpc": "2.0", "id": msg_id, "result": self.get_completions(uri)})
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
