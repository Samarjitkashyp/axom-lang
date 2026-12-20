"""Security helpers and static AST checks for AXOM LANG v1.0.0."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, List, Set

from axom.ast_nodes import (
    AvatarNode,
    CallExpr,
    ImageNode,
    JsImportDecl,
    LaoStmt,
    LinkNode,
    Literal,
    MediaNode,
    MethodCallExpr,
    SvgNode,
)


@dataclass
class SecurityFinding:
    code: str
    message: str
    line: int = 0
    severity: str = "warning"  # "warning" | "error"


_DANGEROUS_HTML_RE = re.compile(r"<\s*script\b|\bon(?:error|load|click|mouseover|focus)\s*=", re.IGNORECASE)
_DANGEROUS_URI_RE = re.compile(r"^\s*(?:javascript|vbscript|data\s*:\s*text/html)\s*:", re.IGNORECASE)
_DANGEROUS_CALLS = frozenset({"eval", "exec", "innerhtml", "outerhtml", "dangerouslysetinnerhtml"})


def safe_path_join(root: str | Path, target: str | Path) -> Path:
    """Safely join ``target`` under ``root``, rejecting path traversal escapes.

    Raises ``ValueError`` if ``target`` contains null bytes, is an absolute
    path, or resolves outside ``root``.
    """
    target_str = str(target)
    if "\x00" in target_str:
        raise ValueError("Path contains null byte")

    if (
        Path(target_str).is_absolute()
        or PurePosixPath(target_str).is_absolute()
        or PureWindowsPath(target_str).is_absolute()
    ):
        raise ValueError(f"Absolute path is not allowed: {target_str!r}")

    normalized = target_str.replace("\\", "/")
    root_resolved = Path(root).resolve()
    candidate = (root_resolved / normalized).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path traversal detected: {target_str!r} escapes {root_resolved}") from exc
    return candidate


def sanitize_ssr_json(data: Any) -> str:
    """Serialize ``data`` as JSON safe for embedding inside HTML ``<script>`` tags.

    Escapes ``<``, ``>``, ``&``, and JS line separators U+2028/U+2029 so the
    output cannot break out of a script tag or introduce XSS vectors while
    remaining valid JSON.
    """
    raw = json.dumps(data, ensure_ascii=False)
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _has_traversal(path_str: str) -> bool:
    if "\x00" in path_str:
        return True
    parts = re.split(r"[\\/]+", path_str)
    if ".." in parts:
        return True
    if PurePosixPath(path_str).is_absolute() or PureWindowsPath(path_str).is_absolute():
        return True
    return False


def _extract_literal_str(expr: Any) -> str | None:
    if isinstance(expr, Literal) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, str):
        return expr
    return None


def _walk_node(node: Any, findings: List[SecurityFinding], visited: Set[int]) -> None:
    if node is None or isinstance(node, (str, int, float, bool, bytes)):
        return

    obj_id = id(node)
    if obj_id in visited:
        return
    visited.add(obj_id)

    line = int(getattr(node, "line", 0) or 0)

    if isinstance(node, (LaoStmt, JsImportDecl)):
        if _has_traversal(node.path):
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_PATH_TRAVERSAL",
                    message=f"Unsafe import path {node.path!r} uses traversal or absolute path",
                    line=line,
                    severity="error",
                )
            )
        return

    if isinstance(node, LinkNode):
        href = _extract_literal_str(node.href)
        if href and _DANGEROUS_URI_RE.search(href):
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_UNSAFE_URI",
                    message=f"Unsafe URI scheme in link href: {href!r}",
                    line=line,
                    severity="error",
                )
            )

    if isinstance(node, (ImageNode, MediaNode, AvatarNode)):
        src = _extract_literal_str(node.src)
        if src and _DANGEROUS_URI_RE.search(src):
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_UNSAFE_URI",
                    message=f"Unsafe URI scheme in media src: {src!r}",
                    line=line,
                    severity="error",
                )
            )

    if isinstance(node, SvgNode):
        content = _extract_literal_str(node.content)
        if content and _DANGEROUS_HTML_RE.search(content):
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_UNESCAPED_HTML",
                    message="SVG content contains potentially dangerous script or inline event handler",
                    line=line,
                    severity="error",
                )
            )

    if isinstance(node, Literal) and isinstance(node.value, str):
        if _DANGEROUS_HTML_RE.search(node.value):
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_UNESCAPED_HTML",
                    message="String literal contains raw <script> or inline event handler pattern",
                    line=line,
                    severity="warning",
                )
            )

    if isinstance(node, CallExpr):
        if node.callee.lower() in _DANGEROUS_CALLS:
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_DANGEROUS_CALL",
                    message=f"Potentially unsafe call to {node.callee!r}",
                    line=line,
                    severity="warning",
                )
            )

    if isinstance(node, MethodCallExpr):
        if node.method.lower() in _DANGEROUS_CALLS:
            findings.append(
                SecurityFinding(
                    code="AXOM_SEC_DANGEROUS_CALL",
                    message=f"Potentially unsafe method call to {node.method!r}",
                    line=line,
                    severity="warning",
                )
            )

    if is_dataclass(node):
        attrs = getattr(node, "attrs", None)
        if isinstance(attrs, dict):
            for attr_key, attr_val in attrs.items():
                key_low = str(attr_key).lower()
                if key_low.startswith("on"):
                    findings.append(
                        SecurityFinding(
                            code="AXOM_SEC_INLINE_HANDLER",
                            message=f"Inline event handler attribute {attr_key!r} is risky",
                            line=line,
                            severity="warning",
                        )
                    )
                val_str = _extract_literal_str(attr_val)
                if val_str and _DANGEROUS_URI_RE.search(val_str):
                    findings.append(
                        SecurityFinding(
                            code="AXOM_SEC_UNSAFE_URI",
                            message=f"Unsafe URI scheme in attribute {attr_key!r}: {val_str!r}",
                            line=line,
                            severity="error",
                        )
                    )
        for f in fields(node):
            _walk_node(getattr(node, f.name), findings, visited)
        return

    if isinstance(node, (list, tuple, set)):
        for item in node:
            _walk_node(item, findings, visited)
        return

    if isinstance(node, dict):
        for k, v in node.items():
            _walk_node(k, findings, visited)
            _walk_node(v, findings, visited)


def check_project_security(program: Any) -> List[SecurityFinding]:
    """Audit an AXOM AST ``Program`` for common security risks.

    Checks for path traversal in imports, unsafe URI schemes, raw HTML/SVG
    script or inline event handler patterns, and dangerous call sinks.
    """
    findings: List[SecurityFinding] = []
    _walk_node(program, findings, set())
    return findings
