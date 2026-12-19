from __future__ import annotations

from typing import Any, Optional, Tuple


_TYPE_ALIASES = {
    "ank": "number",
    "number": "number",
    "int": "number",
    "float": "number",
    "shabd": "text",
    "text": "text",
    "string": "text",
    "str": "text",
    "tark": "boolean",
    "boolean": "boolean",
    "bool": "boolean",
    "suchi": "list",
    "list": "list",
    "naksha": "map",
    "map": "map",
    "khaali": "void",
    "void": "void",
    "kuchbhi": "any",
    "any": "any",
    "null": "null",
    "none": "null",
}


def _split_generic(raw: str) -> Tuple[str, str]:
    idx = raw.find("<")
    if idx == -1 or not raw.endswith(">"):
        return raw.strip(), ""
    return raw[:idx].strip(), raw[idx + 1 : -1].strip()


def _split_top_args(arg_str: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    for ch in arg_str:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())
    return [p for p in parts if p]


def normalize_type(type_name: Optional[str]) -> str:
    if not type_name:
        return "any"
    base, inner = _split_generic(type_name.strip())
    canon = _TYPE_ALIASES.get(base.lower(), base)
    if not inner:
        return canon
    args = [normalize_type(a) for a in _split_top_args(inner)]
    return f"{canon}<{','.join(args)}>"


def is_compatible(expected: Optional[str], actual: Optional[str]) -> bool:
    exp = normalize_type(expected)
    act = normalize_type(actual)
    if exp == "any" or act == "any":
        return True
    if exp == act:
        return True
    exp_base, exp_inner = _split_generic(exp)
    act_base, act_inner = _split_generic(act)
    if exp_base != act_base:
        return False
    if not exp_inner or not act_inner:
        return True
    exp_args = _split_top_args(exp_inner)
    act_args = _split_top_args(act_inner)
    if len(exp_args) != len(act_args):
        return False
    return all(is_compatible(ea, aa) for ea, aa in zip(exp_args, act_args))


def runtime_matches(expected: Optional[str], value: Any) -> bool:
    exp = normalize_type(expected)
    if exp == "any":
        return True
    if exp == "void":
        return value is None
    if exp == "null":
        return value is None
    if exp == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if exp == "text":
        return isinstance(value, str)
    if exp == "boolean":
        return isinstance(value, bool)
    exp_base, exp_inner = _split_generic(exp)
    if exp_base == "list":
        if not isinstance(value, list):
            return False
        if exp_inner:
            elem_t = _split_top_args(exp_inner)[0]
            return all(runtime_matches(elem_t, item) for item in value)
        return True
    if exp_base == "map":
        if not isinstance(value, dict):
            return False
        if exp_inner:
            args = _split_top_args(exp_inner)
            if len(args) == 2:
                return all(runtime_matches(args[0], k) and runtime_matches(args[1], v) for k, v in value.items())
        return True
    return True
