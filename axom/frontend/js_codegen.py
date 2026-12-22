"""JavaScript statement and expression codegen for AXOM LANG."""

import json
from typing import Any, Type
from axom.interpreter import BUILTIN_ALIASES, METHOD_ALIASES
from axom.ast_nodes import (
    AssignStmt,
    BinaryOp,
    CallExpr,
    ClassDecl,
    ExprStmt,
    FetchStmt,
    ForInStmt,
    FuncDecl,
    Identifier,
    IfStmt,
    IndexAssignStmt,
    IndexExpr,
    ListLiteral,
    Literal,
    MapLiteral,
    MemberAssignStmt,
    MemberExpr,
    MethodCallExpr,
    NewExpr,
    PrintStmt,
    ReturnStmt,
    ShortcutStmt,
    TimerStmt,
    TryCatchStmt,
    UnaryOp,
    VarDecl,
    WhileStmt,
)


def emit_js_stmt(stmt: Any, indent: int = 0, error_cls: Type[Exception] = ValueError) -> str:
    pad = " " * indent
    if isinstance(stmt, VarDecl):
        return f"{pad}let {stmt.name} = {emit_js_expr(stmt.value, error_cls=error_cls)};"
    if isinstance(stmt, AssignStmt):
        return f"{pad}{stmt.name} = {emit_js_expr(stmt.value, error_cls=error_cls)};"
    if isinstance(stmt, MemberAssignStmt):
        return f"{pad}{emit_js_expr(stmt.target, error_cls=error_cls)}.{stmt.name} = {emit_js_expr(stmt.value, error_cls=error_cls)};"
    if isinstance(stmt, IndexAssignStmt):
        return f"{pad}{emit_js_expr(stmt.target, error_cls=error_cls)}[{emit_js_expr(stmt.index, error_cls=error_cls)}] = {emit_js_expr(stmt.value, error_cls=error_cls)};"
    if isinstance(stmt, PrintStmt):
        return f"{pad}console.log({emit_js_expr(stmt.expr, error_cls=error_cls)});"
    if isinstance(stmt, ReturnStmt):
        if stmt.value is None:
            return f"{pad}return;"
        return f"{pad}return {emit_js_expr(stmt.value, error_cls=error_cls)};"
    if isinstance(stmt, FuncDecl):
        params = ", ".join(stmt.params)
        body = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.body)
        return f"{pad}function {stmt.name}({params}) {{\n{body}\n{pad}}}"
    from axom.ast_nodes import ExportStmt, ModuleDecl
    if isinstance(stmt, ExportStmt):
        return ""
    if isinstance(stmt, ModuleDecl):
        mod_body = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.statements)
        exp_list = ", ".join(stmt.exports)
        return f"{pad}const {stmt.alias} = (() => {{\n{mod_body}\n{pad}  return {{ {exp_list} }};\n{pad}}})();"
    if isinstance(stmt, ClassDecl):
        methods_js = []
        for m in stmt.methods:
            m_name = "constructor" if m.name == "init" else m.name
            m_params = ", ".join(m.params)
            m_body = "\n".join(emit_js_stmt(s, indent + 4, error_cls=error_cls) for s in m.body)
            methods_js.append(f"{pad}  {m_name}({m_params}) {{\n{m_body}\n{pad}  }}")
        inner = "\n".join(methods_js)
        return f"{pad}class {stmt.name} {{\n{inner}\n{pad}}}"
    if isinstance(stmt, IfStmt):
        cond = emit_js_expr(stmt.condition, error_cls=error_cls)
        then_s = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.then_body)
        out = f"{pad}if ({cond}) {{\n{then_s}\n{pad}}}"
        if stmt.else_body:
            else_s = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.else_body)
            out += f" else {{\n{else_s}\n{pad}}}"
        return out
    if isinstance(stmt, WhileStmt):
        cond = emit_js_expr(stmt.condition, error_cls=error_cls)
        body = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.body)
        return f"{pad}while ({cond}) {{\n{body}\n{pad}}}"
    if isinstance(stmt, ForInStmt):
        it = emit_js_expr(stmt.iterable, error_cls=error_cls)
        body = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.body)
        return f"{pad}for (const {stmt.var_name} of {it}) {{\n{body}\n{pad}}}"
    if isinstance(stmt, TimerStmt):
        js_fn = "setTimeout" if stmt.kind == "timeout" else "setInterval"
        delay = emit_js_expr(stmt.delay_ms, error_cls=error_cls)
        body = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.body)
        scope = "(typeof _axomCurrentPageId === 'string' ? _axomCurrentPageId : '_global')"
        return f"{pad}_axomRuntime.{js_fn}({scope}, () => {{\n{body}\n{pad}  _axomRender();\n{pad}}}, {delay});"
    if isinstance(stmt, TryCatchStmt):
        try_s = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.try_body)
        catch_s = "\n".join(emit_js_stmt(s, indent + 2, error_cls=error_cls) for s in stmt.catch_body)
        return f"{pad}try {{\n{try_s}\n{pad}}} catch ({stmt.error_var}) {{\n{catch_s}\n{pad}}}"
    if isinstance(stmt, ShortcutStmt):
        combo_js = emit_js_expr(stmt.combo, error_cls=error_cls)
        body = "\n".join(emit_js_stmt(s, indent + 4, error_cls=error_cls) for s in stmt.body)
        return (
            f"{pad}document.addEventListener('keydown', (e) => {{\n"
            f"{pad}  if (_axomMatchShortcut(e, {combo_js})) {{\n"
            f"{pad}    e.preventDefault();\n"
            f"{body}\n"
            f"{pad}    _axomRender();\n"
            f"{pad}  }}\n"
            f"{pad}}});"
        )
    if isinstance(stmt, FetchStmt):
        url_js = emit_js_expr(stmt.url, error_cls=error_cls)
        if stmt.method == "POST":
            body_js = emit_js_expr(stmt.body_expr, error_cls=error_cls) if stmt.body_expr is not None else "{}"
            fetch_call = (
                f"await fetch({url_js}, {{ method: 'POST', "
                f"headers: {{ 'Content-Type': 'application/json' }}, "
                f"body: JSON.stringify({body_js}) }})"
            )
        else:
            fetch_call = f"await fetch({url_js})"
        cb_s = "\n".join(emit_js_stmt(s, indent + 4, error_cls=error_cls) for s in stmt.callback_body)
        return (
            f"{pad}(async () => {{\n"
            f"{pad}  try {{\n"
            f"{pad}    const _res = {fetch_call};\n"
            f"{pad}    let {stmt.result_var};\n"
            f"{pad}    try {{ {stmt.result_var} = await _res.clone().json(); }} catch (_) {{ {stmt.result_var} = await _res.text(); }}\n"
            f"{cb_s}\n"
            f"{pad}    _axomRender();\n"
            f"{pad}  }} catch (_fetchErr) {{ console.error(_fetchErr); }}\n"
            f"{pad}}})();"
        )
    if isinstance(stmt, ExprStmt):
        return f"{pad}{emit_js_expr(stmt.expr, error_cls=error_cls)};"
    raise error_cls(f"Unsupported JS statement: {type(stmt).__name__}")


def emit_js_expr(expr: Any, error_cls: Type[Exception] = ValueError) -> str:
    if isinstance(expr, Literal):
        if expr.value is None:
            return "null"
        if isinstance(expr.value, bool):
            return "true" if expr.value else "false"
        return json.dumps(expr.value)
    if isinstance(expr, ListLiteral):
        elems = ", ".join(emit_js_expr(e, error_cls=error_cls) for e in expr.elements)
        return f"[{elems}]"
    if isinstance(expr, MapLiteral):
        pairs = ", ".join(
            f"{emit_js_expr(k, error_cls=error_cls)}: {emit_js_expr(v, error_cls=error_cls)}"
            for k, v in expr.entries
        )
        return f"({{{pairs}}})"
    if isinstance(expr, IndexExpr):
        return f"{emit_js_expr(expr.target, error_cls=error_cls)}[{emit_js_expr(expr.index, error_cls=error_cls)}]"
    if isinstance(expr, MemberExpr):
        return f"{emit_js_expr(expr.target, error_cls=error_cls)}.{expr.name}"
    if isinstance(expr, MethodCallExpr):
        t = emit_js_expr(expr.target, error_cls=error_cls)
        args = [emit_js_expr(a, error_cls=error_cls) for a in expr.args]
        method_name = METHOD_ALIASES.get(expr.method, expr.method)
        if method_name == "add":
            return f"{t}.push({', '.join(args)})"
        if method_name == "remove":
            return f"{t}.splice({args[0]}, 1)"
        if method_name == "clear":
            return f"({t}.length = 0)"
        return f"{t}.{method_name}({', '.join(args)})"
    if isinstance(expr, Identifier):
        return "this" if expr.name == "yeh" else expr.name
    if isinstance(expr, NewExpr):
        args = ", ".join(emit_js_expr(a, error_cls=error_cls) for a in expr.args)
        return f"new {expr.class_name}({args})"
    if isinstance(expr, UnaryOp):
        op = "!" if expr.op == "not" else expr.op
        return f"({op}{emit_js_expr(expr.operand, error_cls=error_cls)})"
    if isinstance(expr, BinaryOp):
        op_map = {"and": "&&", "or": "||", "==": "===", "!=": "!=="}
        op = op_map.get(expr.op, expr.op)
        return f"({emit_js_expr(expr.left, error_cls=error_cls)} {op} {emit_js_expr(expr.right, error_cls=error_cls)})"
    if isinstance(expr, CallExpr):
        args = [emit_js_expr(a, error_cls=error_cls) for a in expr.args]
        callee = BUILTIN_ALIASES.get(expr.callee, expr.callee)
        if callee == "length":
            return f"({args[0]}).length"
        if callee == "upper":
            return f"String({args[0]}).toUpperCase()"
        if callee == "lower":
            return f"String({args[0]}).toLowerCase()"
        if callee == "trim":
            return f"String({args[0]}).trim()"
        if callee == "random":
            if len(args) == 2:
                return f"(Math.floor(Math.random() * ({args[1]} - {args[0]} + 1)) + {args[0]})"
            return "Math.random()"
        if callee == "round":
            return f"Math.round({args[0]})"
        if callee == "saveData":
            return f"localStorage.setItem(String({args[0]}), JSON.stringify({args[1]}))"
        if callee == "loadData":
            fb = args[1] if len(args) > 1 else "null"
            return (
                f"((() => {{ try {{ const _v = localStorage.getItem(String({args[0]})); "
                f"return _v !== null ? JSON.parse(_v) : {fb}; }} catch (_) {{ return {fb}; }} }})())"
            )
        if callee == "deleteData":
            return f"localStorage.removeItem(String({args[0]}))"
        if callee == "navigate":
            return f"(typeof _axomNavigate === 'function' ? _axomNavigate({args[0]}, true) : (location.href = {args[0]}))"
        if callee == "scrollToTop":
            return "window.scrollTo({ top: 0, behavior: 'smooth' })"
        if callee == "copyText":
            return f"navigator.clipboard?.writeText(String({args[0]}))"
        if callee == "split":
            return f"String({args[0]}).split(String({args[1]}))"
        if callee == "replace":
            return f"String({args[0]}).replaceAll(String({args[1]}), String({args[2]}))"
        if callee == "contains":
            return f"({args[0]}).includes({args[1]})"
        if callee == "toNumber":
            return f"Number({args[0]})"
        if callee == "toText":
            return f"String({args[0]})"
        if callee == "jsonParse":
            return f"JSON.parse(String({args[0]}))"
        if callee == "jsonStringify":
            return f"JSON.stringify({args[0]})"
        if callee == "sandeshDikhao":
            kind_arg = args[1] if len(args) > 1 else "'jaankari'"
            return f"_axomToast({args[0]}, {kind_arg})"
        if callee == "themeBadlo":
            return "_axomToggleTheme()"
        if callee == "downloadKaro":
            return f"_axomDownload({args[0]}, {args[1]})"
        if callee == "khojo":
            return f"_axomSearch({args[0]}, {args[1]})"
        if callee == "bolkarBatao":
            return f"_axomSpeak({args[0]})"
        if callee == "awaazLikho":
            if expr.args and isinstance(expr.args[0], Identifier):
                v_name = expr.args[0].name
                return f"_axomListen((_v) => {{ {v_name} = _v; }})"
            return "_axomListen(() => {})"
        if callee == "baanto":
            t_arg = args[0] if len(args) > 0 else "document.title"
            txt_arg = args[1] if len(args) > 1 else "''"
            u_arg = args[2] if len(args) > 2 else "location.href"
            return f"_axomShare({t_arg}, {txt_arg}, {u_arg})"
        if callee == "chhapaaiKaro":
            return "_axomPrint()"
        if callee == "netJaanch":
            return "_axomNetWatch()"
        if callee == "bhashaBadlo":
            return f"_axomSetLang({args[0]})"
        if callee == "bhasha":
            return f"_axomLangText({args[0]})"
        if callee == "jashnManao":
            return "_axomConfetti()"
        if callee == "padhneKaSamay":
            return f"_axomReadTime({args[0]})"
        if callee == "shabdGino":
            return f"_axomWordCount({args[0]})"
        if callee == "nakalKaro":
            return f"_axomCopy({args[0]})"
        if callee == "chipkaao":
            if expr.args and isinstance(expr.args[0], Identifier):
                v_name = expr.args[0].name
                return f"_axomPaste((_v) => {{ {v_name} = _v; }})"
            return "_axomPaste(() => {})"
        if callee == "uparJaao":
            return "_axomScrollTopBtn()"
        if callee == "padhaiPatrika":
            return "_axomScrollProgress()"
        if callee == "raastaParam":
            return f"(_axomRouteParams[String({args[0]})] || '')"
        if callee == "queryParam":
            return f"(new URLSearchParams(location.search).get(String({args[0]})) || '')"
        if callee == "jaao":
            return f"_axomNavigate(String({args[0]}), true)"
        if callee == "jagahBatao":
            if len(expr.args) >= 2 and isinstance(expr.args[0], Identifier) and isinstance(expr.args[1], Identifier):
                lat_v = expr.args[0].name
                lon_v = expr.args[1].name
                return f"_axomGeo((_la, _lo) => {{ {lat_v} = _la; {lon_v} = _lo; }})"
            return "_axomGeo(() => {})"
        if callee == "taarJodo":
            if len(expr.args) >= 2 and isinstance(expr.args[1], Identifier):
                msg_v = expr.args[1].name
                return f"_axomWs({args[0]}, (_d) => {{ {msg_v} = _d; }})"
            return f"_axomWs({args[0]}, () => {{}})"
        return f"{callee}({', '.join(args)})"
    raise error_cls(f"Unsupported JS expression: {type(expr).__name__}")
