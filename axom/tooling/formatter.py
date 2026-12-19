from __future__ import annotations

from typing import List, Optional


def _count_braces_outside_strings(line: str) -> tuple[int, int]:
    opens = 0
    closes = 0
    quote: Optional[str] = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
        elif ch == "/" and i + 1 < n and line[i + 1] == "/":
            break
        elif ch == "{":
            opens += 1
        elif ch == "}":
            closes += 1
        i += 1
    return opens, closes


def format_axom(source: str, indent_size: int = 4) -> str:
    """Format AXOM .ax source code with consistent brace indentation."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: List[str] = []
    depth = 0
    prev_blank = False

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            if out and not prev_blank:
                out.append("")
                prev_blank = True
            continue
        prev_blank = False

        leading_closes = 0
        for ch in stripped:
            if ch == "}":
                leading_closes += 1
            else:
                break
        line_depth = max(0, depth - leading_closes)
        out.append((" " * (line_depth * indent_size)) + stripped)

        opens, closes = _count_braces_outside_strings(stripped)
        depth = max(0, depth + opens - closes)

    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + ("\n" if out else "")
