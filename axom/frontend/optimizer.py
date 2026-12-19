"""Production minifiers and accessibility/SEO linter for AXOM LANG."""

import hashlib
import re
from typing import Any, List
from axom.ast_nodes import HeadingNode, ImageNode, PageNode, Program


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


_DYNAMIC_JS_CLASSES = {
    "axom-toast",
    "axom-toast-safal",
    "axom-toast-galti",
    "axom-toast-chetaavni",
    "axom-visible",
    "axom-dark",
    "axom-confetti",
    "axom-page",
    "axom-err",
}


def purge_unused_css(css_text: str, html_text: str, js_text: str) -> str:
    """Drop unused .axom-* widget rules when not present in HTML."""
    kept: List[str] = []
    for block in css_text.split("\n"):
        m = re.match(r"^\.(axom-[a-z0-9-]+)\b", block.strip())
        if m:
            cls = m.group(1)
            if cls not in _DYNAMIC_JS_CLASSES and cls not in html_text:
                continue
        kept.append(block)
    return "\n".join(kept)


def minify_css(css_text: str) -> str:
    no_comments = re.sub(r"/\*.*?\*/", "", css_text, flags=re.DOTALL)
    lines = [line.strip() for line in no_comments.splitlines() if line.strip()]
    out = " ".join(lines)
    out = re.sub(r"\s*([{}:;,])\s*", r"\1", out)
    return out.strip()


def minify_js(js_text: str) -> str:
    lines = []
    for raw in js_text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("//"):
            continue
        lines.append(stripped)
    return "\n".join(lines)


def minify_html(html_text: str) -> str:
    lines = [line.strip() for line in html_text.splitlines() if line.strip()]
    return "".join(lines)


def _walk_ui_nodes(nodes: List[Any]):
    for n in nodes:
        yield n
        for attr in ("children", "then_body", "else_body", "body", "items"):
            sub = getattr(n, attr, None)
            if isinstance(sub, list):
                yield from _walk_ui_nodes(sub)


def lint_accessibility_and_seo(program: Program) -> List[str]:
    warnings: List[str] = []
    pages = [s for s in program.statements if isinstance(s, PageNode)]
    for page in pages:
        if not page.title:
            warnings.append(f"[SEO] Page '{page.name}' mein 'sheershak' (title) nahi hai.")
        if not getattr(page, "seo", None):
            warnings.append(f"[SEO] Page '{page.name}' mein 'khojPehchaan' SEO block add karne ki salah hai.")
        h1_count = 0
        for node in _walk_ui_nodes(page.body):
            if isinstance(node, ImageNode) and node.alt is None:
                warnings.append(f"[A11y] Line {node.line}: 'tasveer' mein 'alt' text add karein.")
            if isinstance(node, HeadingNode) and getattr(node, "level", 1) == 1:
                h1_count += 1
        if h1_count > 1:
            warnings.append(f"[A11y] Page '{page.name}' mein {h1_count} baar level-1 heading hai (1 hi h1 best hota hai).")
    return warnings
