"""Production minifiers and accessibility/SEO linter for AXOM LANG."""

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Set, Tuple
from axom.ast_nodes import ButtonNode, HeadingNode, ImageNode, InputNode, LabelNode, LinkNode, Literal, PageNode, Program, SelectNode, StyleDecl, TextareaNode


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


_VLQ_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def _encode_vlq(value: int) -> str:
    vlq = (-value << 1) | 1 if value < 0 else (value << 1)
    out = []
    while True:
        digit = vlq & 0x1F
        vlq >>= 5
        if vlq > 0:
            digit |= 0x20
        out.append(_VLQ_CHARS[digit])
        if vlq == 0:
            break
    return "".join(out)


def build_sourcemap(
    js_filename: str,
    source_name: str = "main.ax",
    line_count: int = 1,
    line_map: Optional[Dict[int, int]] = None,
    col_map: Optional[Dict[int, Tuple[int, int]]] = None,
) -> str:
    """Generate a Source Map v3 JSON with Base64-VLQ line and column mappings."""
    segments: List[str] = []
    prev_src_line = 0
    prev_src_col = 0
    for gen_idx in range(max(1, line_count)):
        if col_map and gen_idx in col_map:
            src_line, src_col = max(0, col_map[gen_idx][0] - 1), max(0, col_map[gen_idx][1])
            delta_line = src_line - prev_src_line
            delta_col = src_col - prev_src_col
            prev_src_line, prev_src_col = src_line, src_col
            segments.append(_encode_vlq(0) + _encode_vlq(0) + _encode_vlq(delta_line) + _encode_vlq(delta_col))
        elif line_map and gen_idx in line_map:
            src_line = max(0, line_map[gen_idx] - 1)
            delta_line = src_line - prev_src_line
            delta_col = 0 - prev_src_col
            prev_src_line, prev_src_col = src_line, 0
            segments.append(_encode_vlq(0) + _encode_vlq(0) + _encode_vlq(delta_line) + _encode_vlq(delta_col))
        else:
            segments.append("")
    payload = {
        "version": 3,
        "file": js_filename,
        "sources": [source_name],
        "names": [],
        "mappings": ";".join(segments),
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


def _split_css_blocks(css_text: str) -> List[str]:
    blocks: List[str] = []
    buf: List[str] = []
    depth = 0
    quote: Optional[str] = None
    i = 0
    n = len(css_text)
    while i < n:
        ch = css_text[i]
        buf.append(ch)
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 1
                buf.append(css_text[i])
            elif ch == quote:
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
                if depth == 0:
                    block = "".join(buf).strip()
                    if block:
                        blocks.append(block)
                    buf = []
        i += 1
    tail = "".join(buf).strip()
    if tail:
        blocks.append(tail)
    return blocks


def _split_css_selectors(header: str) -> List[str]:
    parts: List[str] = []
    buf: List[str] = []
    paren_depth = 0
    for ch in header:
        if ch == "(":
            paren_depth += 1
        elif ch == ")":
            paren_depth = max(0, paren_depth - 1)
        elif ch == "," and paren_depth == 0:
            sel = "".join(buf).strip()
            if sel:
                parts.append(sel)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _purge_css_blocks(
    clean_css: str,
    combined: str,
    safelist: Optional[Set[str]] = None,
) -> List[str]:
    kept: List[str] = []
    safe = safelist or set()
    for block in _split_css_blocks(clean_css):
        brace_idx = block.find("{")
        if brace_idx == -1:
            kept.append(block)
            continue
        header = block[:brace_idx].strip()
        lower_h = header.lower()
        if lower_h.startswith(("@media", "@supports", "@container", "@layer")) and block.endswith("}"):
            inner = block[brace_idx + 1 : -1].strip()
            inner_kept = _purge_css_blocks(inner, combined, safe)
            if inner_kept:
                kept.append(f"{header} {{\n" + "\n".join(inner_kept) + "\n}")
            continue
        selectors = _split_css_selectors(header)
        axom_classes: List[str] = []
        for sel in selectors:
            unescaped = sel.replace("\\", "")
            axom_classes.extend(re.findall(r"\.(axom-[a-z0-9-]+)\b", unescaped))
        if axom_classes:
            if not any(
                cls in _DYNAMIC_JS_CLASSES or cls in safe or cls in combined
                for cls in axom_classes
            ):
                continue
        kept.append(block)
    return kept


def purge_unused_css(
    css_text: str,
    html_text: str,
    js_text: str = "",
    safelist: Optional[Set[str]] = None,
) -> str:
    """Drop unused .axom-* widget blocks (including nested @media/@supports/@container) safely."""
    clean_css = _strip_comments_safe(css_text, strip_line_comments=False)
    combined = html_text + "\n" + js_text
    return "\n".join(_purge_css_blocks(clean_css, combined, safelist=safelist))


_REGEX_PREV_WORDS = {
    "return",
    "throw",
    "case",
    "else",
    "typeof",
    "void",
    "delete",
    "in",
    "of",
    "yield",
    "await",
}


def _strip_comments_safe(text: str, strip_line_comments: bool = False, regex_aware: bool = False) -> str:
    out: List[str] = []
    i = 0
    n = len(text)
    quote: Optional[str] = None
    tpl_expr_stack: List[int] = []
    in_regex = False
    in_char_class = False
    prev_non_ws = ""
    prev_word = ""
    while i < n:
        ch = text[i]
        if quote == "`":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(text[i])
            elif ch == "$" and i + 1 < n and text[i + 1] == "{":
                i += 1
                out.append(text[i])
                tpl_expr_stack.append(1)
                quote = None
                prev_non_ws = "{"
                prev_word = ""
            elif ch == "`":
                quote = None
            i += 1
            continue
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(text[i])
            elif ch == quote:
                quote = None
            i += 1
            continue
        if tpl_expr_stack:
            if ch == "{":
                tpl_expr_stack[-1] += 1
            elif ch == "}":
                tpl_expr_stack[-1] -= 1
                if tpl_expr_stack[-1] == 0:
                    tpl_expr_stack.pop()
                    out.append(ch)
                    quote = "`"
                    i += 1
                    continue
        if in_regex:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(text[i])
            elif ch == "[":
                in_char_class = True
            elif ch == "]" and in_char_class:
                in_char_class = False
            elif ch == "/" and not in_char_class:
                in_regex = False
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            prev_non_ws = ch
            prev_word = ""
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = (end + 2) if end != -1 else n
            continue
        if strip_line_comments and ch == "/" and i + 1 < n and text[i + 1] == "/":
            end = text.find("\n", i + 2)
            i = end if end != -1 else n
            continue
        if regex_aware and ch == "/" and (
            prev_word in _REGEX_PREV_WORDS
            or prev_non_ws in ("", "=", "(", "[", ",", ":", ";", "!", "&", "|", "?", "{", "}", "\n", "+", "-", "*", "%", "<", ">", "~", "^")
        ):
            in_regex = True
            out.append(ch)
            prev_non_ws = ch
            prev_word = ""
            i += 1
            continue
        out.append(ch)
        if ch.isalnum() or ch == "_":
            prev_word += ch
            prev_non_ws = ch
        elif not ch.isspace():
            prev_word = ""
            prev_non_ws = ch
        i += 1
    return "".join(out)


def minify_css(css_text: str) -> str:
    no_comments = _strip_comments_safe(css_text, strip_line_comments=False)
    out: List[str] = []
    quote: Optional[str] = None
    i = 0
    n = len(no_comments)
    while i < n:
        ch = no_comments[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(no_comments[i])
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch.isspace():
            # Collapse whitespace outside strings, and skip around { } : ; ,
            prev_c = out[-1] if out else ""
            j = i + 1
            while j < n and no_comments[j].isspace():
                j += 1
            next_c = no_comments[j] if j < n else ""
            if prev_c in "{}:;," or next_c in "{}:;,":
                i = j
                continue
            if out and prev_c != " ":
                out.append(" ")
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out).strip()


def _toggle_template_state(line: str, in_template: bool, quote: Optional[str]) -> Tuple[bool, Optional[str]]:
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_template:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "`":
                in_template = False
        elif quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch == "`":
                in_template = True
            elif ch in ("'", '"'):
                quote = ch
        i += 1
    return in_template, quote


def minify_js(js_text: str) -> str:
    out, _ = minify_js_with_map(js_text, {})
    return out


def minify_js_with_map(
    js_text: str, line_map: Dict[int, int]
) -> Tuple[str, Dict[int, int]]:
    """Minify JS preserving multiline template literal whitespace and accurate source-map lines."""
    out, new_map, _ = minify_js_with_maps(js_text, line_map, {})
    return out, new_map


def minify_js_with_maps(
    js_text: str,
    line_map: Dict[int, int],
    col_map: Dict[int, Tuple[int, int]],
) -> Tuple[str, Dict[int, int], Dict[int, Tuple[int, int]]]:
    """Minify JS preserving multiline template literals, line_map, and col_map."""
    cleaned_full = _strip_comments_safe(js_text, strip_line_comments=True, regex_aware=True)
    new_lines: List[str] = []
    new_map: Dict[int, int] = {}
    new_col_map: Dict[int, Tuple[int, int]] = {}
    in_template = False
    quote: Optional[str] = None
    for orig_idx, raw in enumerate(cleaned_full.splitlines()):
        was_in_template = in_template
        in_template, quote = _toggle_template_state(raw, in_template, quote)
        if was_in_template:
            out_idx = len(new_lines)
            if orig_idx in line_map:
                new_map[out_idx] = line_map[orig_idx]
            if orig_idx in col_map:
                new_col_map[out_idx] = col_map[orig_idx]
            new_lines.append(raw)
        else:
            stripped = raw.strip()
            if not stripped:
                continue
            lead_ws = len(raw) - len(raw.lstrip())
            out_idx = len(new_lines)
            if orig_idx in line_map:
                new_map[out_idx] = line_map[orig_idx]
            if orig_idx in col_map:
                gen_col, src_col = col_map[orig_idx]
                new_col_map[out_idx] = (max(0, gen_col - lead_ws), src_col)
            new_lines.append(stripped)
    return "\n".join(new_lines), new_map, new_col_map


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
        page_nodes = list(_walk_ui_nodes(page.body))
        labelled_ids = set()
        explicit_ids: Set[str] = set()
        for node in page_nodes:
            attrs = getattr(node, "attrs", {}) or {}
            raw_id = attrs.get("id")
            node_id = raw_id.value if isinstance(raw_id, Literal) else raw_id
            if isinstance(node_id, str) and node_id:
                if node_id in explicit_ids:
                    warnings.append(f"[A11y] Line {getattr(node, 'line', 0)}: duplicate id '{node_id}'.")
                explicit_ids.add(node_id)
            if isinstance(node, LabelNode):
                target = (getattr(node, "attrs", {}) or {}).get("for")
                if isinstance(target, Literal):
                    target = target.value
                if isinstance(target, str):
                    labelled_ids.add(target)
        for node in page_nodes:
            if isinstance(node, ImageNode) and node.alt is None:
                warnings.append(f"[A11y] Line {node.line}: 'tasveer' mein 'alt' text add karein.")
            if isinstance(node, (ButtonNode, LinkNode)) and isinstance(node.label, Literal):
                attrs = getattr(node, "attrs", {}) or {}
                aria = attrs.get("aria-label")
                aria = aria.value if isinstance(aria, Literal) else aria
                if not str(node.label.value or "").strip() and not (isinstance(aria, str) and aria.strip()):
                    warnings.append(
                        f"[A11y] Line {getattr(node, 'line', 0)}: button/link ko accessible naam (text ya aria-label) dein."
                    )
            if isinstance(node, (InputNode, TextareaNode, SelectNode)):
                attrs = getattr(node, "attrs", {}) or {}
                has_aria_name = any(str(k).lower() in {"aria-label", "aria-labelledby"} for k in attrs)
                el_id = attrs.get("id")
                if isinstance(el_id, Literal):
                    el_id = el_id.value
                if not has_aria_name and not (isinstance(el_id, str) and el_id in labelled_ids):
                    warnings.append(
                        f"[A11y] Line {getattr(node, 'line', 0)}: form control ko visible label ya aria-label dein."
                    )
            if isinstance(node, HeadingNode) and getattr(node, "level", 1) == 1:
                h1_count += 1
            if getattr(node, "styles", None):
                _check_style_contrast(node.styles, f"Line {getattr(node, 'line', 0)}", warnings)
        if h1_count > 1:
            warnings.append(f"[A11y] Page '{page.name}' mein {h1_count} baar level-1 heading hai (1 hi h1 best hota hai).")
    return warnings
