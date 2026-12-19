"""Production minifiers and accessibility/SEO linter for AXOM LANG."""

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple
from axom.ast_nodes import HeadingNode, ImageNode, Literal, PageNode, Program, StyleDecl


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def build_sourcemap(js_filename: str, source_name: str = "main.ax") -> str:
    """Generate a valid Source Map v3 JSON for the transpiled JS bundle."""
    payload = {
        "version": 3,
        "file": js_filename,
        "sources": [source_name],
        "names": [],
        "mappings": "AAAA",
    }
    return json.dumps(payload, separators=(",", ":"))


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


def _parse_hex_rgb(val: str) -> Optional[Tuple[int, int, int]]:
    s = val.strip().lstrip("#")
    if len(s) == 3 and all(c in "0123456789abcdefABCDEF" for c in s):
        s = "".join(c * 2 for c in s)
    if len(s) != 6 or not all(c in "0123456789abcdefABCDEF" for c in s):
        return None
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _rel_luminance(rgb: Tuple[int, int, int]) -> float:
    def ch(v: int) -> float:
        c = v / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(fg_hex: str, bg_hex: str) -> Optional[float]:
    fg = _parse_hex_rgb(fg_hex)
    bg = _parse_hex_rgb(bg_hex)
    if fg is None or bg is None:
        return None
    l1, l2 = _rel_luminance(fg), _rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _check_style_contrast(styles: List[Tuple[str, Any]], label: str, warnings: List[str]) -> None:
    smap: Dict[str, str] = {}
    for k, v in styles:
        val = v.value if isinstance(v, Literal) else str(v)
        smap[k] = str(val)
    fg = smap.get("color") or smap.get("rang")
    bg = smap.get("backgroundColor") or smap.get("pichheRang") or smap.get("background") or smap.get("pichhe")
    if fg and bg:
        ratio = _contrast_ratio(fg, bg)
        if ratio is not None and ratio < 4.5:
            warnings.append(
                f"[A11y] {label}: color contrast kam hai ({ratio:.2f}:1 < 4.5:1) — {fg} par {bg}."
            )


def lint_accessibility_and_seo(program: Program) -> List[str]:
    warnings: List[str] = []
    for s in program.statements:
        if isinstance(s, StyleDecl) and getattr(s, "styles", None):
            _check_style_contrast(s.styles, f"Style '{s.name}'", warnings)
    pages = [s for s in program.statements if isinstance(s, PageNode)]
    for page in pages:
        if not page.title:
            warnings.append(f"[SEO] Page '{page.name}' mein 'sheershak' (title) nahi hai.")
        if not getattr(page, "seo", None):
            warnings.append(f"[SEO] Page '{page.name}' mein 'khojPehchaan' SEO block add karne ki salah hai.")
        if getattr(page, "styles", None):
            _check_style_contrast(page.styles, f"Page '{page.name}'", warnings)
        h1_count = 0
        for node in _walk_ui_nodes(page.body):
            if isinstance(node, ImageNode) and node.alt is None:
                warnings.append(f"[A11y] Line {node.line}: 'tasveer' mein 'alt' text add karein.")
            if isinstance(node, HeadingNode) and getattr(node, "level", 1) == 1:
                h1_count += 1
            if getattr(node, "styles", None):
                _check_style_contrast(node.styles, f"Line {getattr(node, 'line', 0)}", warnings)
        if h1_count > 1:
            warnings.append(f"[A11y] Page '{page.name}' mein {h1_count} baar level-1 heading hai (1 hi h1 best hota hai).")
    return warnings
