"""Terminal interpreter for AXOM LANG v0.12 (used by `axom run`)."""

import json as _py_json
import random as _py_random
import urllib.request as _py_urllib_req
from typing import Any, Dict, List, Optional
from axom.ast_nodes import (
    AnimateDecl,
    AssignStmt,
    BinaryOp,
    CallExpr,
    ClassDecl,
    ComponentDecl,
    ExprStmt,
    FetchStmt,
    ForInStmt,
    FuncDecl,
    GoogleFontDecl,
    Identifier,
    IfStmt,
    IndexAssignStmt,
    IndexExpr,
    LaoStmt,
    ListLiteral,
    Literal,
    MapLiteral,
    MemberAssignStmt,
    MemberExpr,
    MethodCallExpr,
    NewExpr,
    PageNode,
    PrintStmt,
    Program,
    ReturnStmt,
    RouteDecl,
    StyleDecl,
    TimerStmt,
    TokensDecl,
    TryCatchStmt,
    UnaryOp,
    VarDecl,
    WhileStmt,
)


METHOD_ALIASES = {
    "daalo": "add",
    "hatao": "remove",
    "saaf": "clear",
    "shamil": "includes",
    "jodoText": "join",
    "ulta": "reverse",
    "sajaao": "sort",
}

BUILTIN_ALIASES = {
    "yaadRakho": "saveData",
    "yaadLao": "loadData",
    "bhoolJao": "deleteData",
    "leJao": "navigate",
    "uparJao": "scrollToTop",
    "nakalKaro": "copyText",
    "lambai": "length",
    "bada": "upper",
    "chhota": "lower",
    "kaato": "trim",
    "todDo": "split",
    "badlo": "replace",
    "kyaHai": "contains",
    "numberBanao": "toNumber",
    "textBanao": "toText",
    "jsonKholo": "jsonParse",
    "jsonBanao": "jsonStringify",
    "goloKaro": "round",
    "ankChuno": "random",
}


class AxomRuntimeError(Exception):
    def __init__(self, message: str, line: int = 0):
        prefix = f"[Line {line}] " if line else ""
        super().__init__(f"{prefix}Runtime Error: {message}")
        self.line = line


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class Environment:
    def __init__(self, parent: Optional["Environment"] = None):
        self.values: Dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        self.values[name] = value

    def assign(self, name: str, value: Any, line: int) -> None:
        if name in self.values:
            self.values[name] = value
            return
        if self.parent is not None:
            self.parent.assign(name, value, line)
            return
        raise AxomRuntimeError(f"Variable '{name}' is not defined. Use 'pakdo {name} = ...' first.", line)

    def get(self, name: str, line: int) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name, line)
        raise AxomRuntimeError(f"Undefined variable '{name}'.", line)


def format_value(value: Any) -> str:
    if value is None:
        return "khali"
    if isinstance(value, bool):
        return "sahi" if value else "galat"
    return str(value)


class AxomInstance:
    def __init__(self, class_name: str):
        self.class_name = class_name
        self.fields: Dict[str, Any] = {}

    def __str__(self) -> str:
        return f"<{self.class_name} {self.fields}>"


class Interpreter:
    def __init__(self, output_fn=print, fs_root=None):
        self.globals = Environment()
        self.functions: Dict[str, FuncDecl] = {}
        self.classes: Dict[str, ClassDecl] = {}
        self.storage: Dict[str, Any] = {}
        self.server_routes: List[Any] = []
        self._active_server = None
        self._timers: List[Any] = []
        self.output_fn = output_fn
        self.fs_root = fs_root
        from axom.stdlib import build_stdlib_modules
        for mod_name, mod_ns in build_stdlib_modules(fs_root=fs_root).items():
            self.globals.define(mod_name, mod_ns)

    def _run_http_handler(self, req_param: Optional[str], req_obj: Dict[str, Any], body_stmts: List[Any]) -> Any:
        h_env = Environment(parent=self.globals)
        if req_param:
            h_env.define(req_param, req_obj)
        try:
            for s in body_stmts:
                self._exec(s, h_env)
        except _ReturnSignal as ret:
            return ret.value
        return None

    def start_server(self, port: int = 8080, background: bool = False, cors: bool = False) -> Any:
        from axom.stdlib.http_server import AxomBackendServer
        srv = AxomBackendServer(self.server_routes, self, port=int(port), cors=bool(cors))
        self._active_server = srv
        if background:
            import threading
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            return srv
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            srv.shutdown()
        return srv

    def run(self, program: Program) -> None:
        for stmt in program.statements:
            self._exec(stmt, self.globals)

    def _exec(self, stmt: Any, env: Environment) -> None:
        if isinstance(stmt, PageNode):
            raise AxomRuntimeError(
                f"Page '{stmt.name}' is a web UI block. Use 'axom build <file.ax>' to generate the website.",
                stmt.line,
            )

        if isinstance(stmt, (ComponentDecl, RouteDecl, StyleDecl, AnimateDecl, TokensDecl, GoogleFontDecl, LaoStmt)):
            return

        if type(stmt).__name__ == "ServerRouteDecl":
            self.server_routes.append(stmt)
            return

        if isinstance(stmt, VarDecl):
            val = self._eval(stmt.value, env)
            type_ann = getattr(stmt, "type_ann", None)
            if type_ann:
                from axom.semantic.types import normalize_type, runtime_matches
                if not runtime_matches(type_ann, val):
                    raise AxomRuntimeError(
                        f"Type mismatch for '{stmt.name}': expected '{normalize_type(type_ann)}', got {type(val).__name__}.",
                        stmt.line,
                    )
            env.define(stmt.name, val)
            return

        if isinstance(stmt, AssignStmt):
            val = self._eval(stmt.value, env)
            env.assign(stmt.name, val, stmt.line)
            return

        if isinstance(stmt, MemberAssignStmt):
            target = self._eval(stmt.target, env)
            val = self._eval(stmt.value, env)
            if isinstance(target, AxomInstance):
                target.fields[stmt.name] = val
                return
            if not isinstance(target, dict):
                raise AxomRuntimeError("Member assignment '.' is only supported on maps/objects.", stmt.line)
            target[stmt.name] = val
            return

        if isinstance(stmt, IndexAssignStmt):
            target = self._eval(stmt.target, env)
            idx = self._eval(stmt.index, env)
            val = self._eval(stmt.value, env)
            try:
                target[idx] = val
            except (IndexError, KeyError, TypeError) as err:
                raise AxomRuntimeError(f"Invalid index assignment: {err}", stmt.line)
            return

        if isinstance(stmt, PrintStmt):
            val = self._eval(stmt.expr, env)
            self.output_fn(format_value(val))
            return

        if isinstance(stmt, FuncDecl):
            self.functions[stmt.name] = stmt
            return

        if isinstance(stmt, ClassDecl):
            self.classes[stmt.name] = stmt
            return

        if type(stmt).__name__ == "ExportStmt":
            return

        if type(stmt).__name__ == "ModuleDecl":
            fs_root = getattr(self, "fs_root", None)
            mod_interp = Interpreter(output_fn=self.output_fn, fs_root=fs_root)
            for ms in stmt.statements:
                mod_interp._exec(ms, mod_interp.globals)
            exports_map: Dict[str, Any] = {}
            for exp_name in stmt.exports:
                if exp_name in mod_interp.functions:
                    exports_map[exp_name] = (mod_interp, mod_interp.functions[exp_name])
                elif exp_name in mod_interp.globals.values:
                    exports_map[exp_name] = mod_interp.globals.values[exp_name]
                elif exp_name in mod_interp.classes:
                    exports_map[exp_name] = mod_interp.classes[exp_name]
                else:
                    raise AxomRuntimeError(f"Exported symbol '{exp_name}' not found in module '{stmt.alias}'.", stmt.line)
            mod_obj = type("AxomModule", (), {"name": stmt.alias, "_axom_exports": exports_map})()
            env.define(stmt.alias, mod_obj)
            return

        if isinstance(stmt, ReturnStmt):
            val = self._eval(stmt.value, env) if stmt.value is not None else None
            raise _ReturnSignal(val)

        if isinstance(stmt, IfStmt):
            cond = self._eval(stmt.condition, env)
            branch = stmt.then_body if bool(cond) else (stmt.else_body or [])
            child_env = Environment(parent=env)
            for s in branch:
                self._exec(s, child_env)
            return

        if isinstance(stmt, WhileStmt):
            while bool(self._eval(stmt.condition, env)):
                child_env = Environment(parent=env)
                for s in stmt.body:
                    self._exec(s, child_env)
            return

        if isinstance(stmt, ForInStmt):
            items = self._eval(stmt.iterable, env)
            if not isinstance(items, list):
                raise AxomRuntimeError("'har ... mein ...' requires a list.", stmt.line)
            for item in items:
                child_env = Environment(parent=env)
                child_env.define(stmt.var_name, item)
                for s in stmt.body:
                    self._exec(s, child_env)
            return

        if isinstance(stmt, TimerStmt):
            if stmt.kind == "timeout":
                import threading
                delay = max(0.0, float(self._eval(stmt.delay_ms, env)) / 1000.0)
                captured = Environment(parent=env)
                timer = threading.Timer(delay, lambda: self._exec_timer_body(stmt.body, captured))
                timer.daemon = True
                self._timers.append(timer)
                timer.start()
            elif stmt.kind == "interval":
                import threading
                delay = max(0.001, float(self._eval(stmt.delay_ms, env)) / 1000.0)
                self._start_interval(stmt.body, env, delay)
            return

        if isinstance(stmt, TryCatchStmt):
            try:
                child_env = Environment(parent=env)
                for s in stmt.try_body:
                    self._exec(s, child_env)
            except AxomRuntimeError as err:
                catch_env = Environment(parent=env)
                catch_env.define(stmt.error_var, str(err))
                for s in stmt.catch_body:
                    self._exec(s, catch_env)
            return

        if isinstance(stmt, FetchStmt):
            url_val = str(self._eval(stmt.url, env))
            try:
                if stmt.method == "POST":
                    payload = self._eval(stmt.body_expr, env) if stmt.body_expr is not None else {}
                    data_bytes = _py_json.dumps(payload).encode("utf-8")
                    req = _py_urllib_req.Request(
                        url_val,
                        data=data_bytes,
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                else:
                    req = _py_urllib_req.Request(url_val, method="GET")
                with _py_urllib_req.urlopen(req, timeout=10) as resp:
                    raw = resp.read().decode("utf-8")
                    try:
                        parsed = _py_json.loads(raw)
                    except _py_json.JSONDecodeError:
                        parsed = raw
            except Exception as err:
                raise AxomRuntimeError(f"Fetch error: {err}", stmt.line)
            cb_env = Environment(parent=env)
            cb_env.define(stmt.result_var, parsed)
            for s in stmt.callback_body:
                self._exec(s, cb_env)
            return

        if isinstance(stmt, ExprStmt):
            self._eval(stmt.expr, env)
            return

        raise AxomRuntimeError(f"Unsupported statement: {type(stmt).__name__}")

    def _exec_timer_body(self, body: List[Any], env: Environment) -> None:
        try:
            for stmt in body:
                self._exec(stmt, env)
        except AxomRuntimeError as err:
            self.output_fn(str(err))

    def _start_interval(self, body: List[Any], parent: Environment, delay: float) -> None:
        import threading
        stopped = threading.Event()
        self._timers.append(stopped)

        def tick() -> None:
            if stopped.is_set():
                return
            self._exec_timer_body(body, Environment(parent=parent))
            if stopped.is_set():
                return
            timer = threading.Timer(delay, tick)
            timer.daemon = True
            self._timers.append(timer)
            timer.start()

        timer = threading.Timer(delay, tick)
        timer.daemon = True
        self._timers.append(timer)
        timer.start()

    def stop_timers(self) -> None:
        """Stop all pending terminal timers and recurring intervals."""
        import threading

        for timer in self._timers:
            if isinstance(timer, threading.Event):
                timer.set()
            else:
                timer.cancel()
        self._timers.clear()

    def _eval(self, expr: Any, env: Environment) -> Any:
        if isinstance(expr, Literal):
            return expr.value

        if isinstance(expr, ListLiteral):
            return [self._eval(e, env) for e in expr.elements]

        if isinstance(expr, MapLiteral):
            out: Dict[str, Any] = {}
            for k_expr, v_expr in expr.entries:
                key = self._eval(k_expr, env)
                out[str(key)] = self._eval(v_expr, env)
            return out

        if isinstance(expr, IndexExpr):
            target = self._eval(expr.target, env)
            idx = self._eval(expr.index, env)
            try:
                return target[idx]
            except (IndexError, KeyError, TypeError) as err:
                raise AxomRuntimeError(f"Invalid index access: {err}", expr.line)

        if isinstance(expr, MemberExpr):
            target = self._eval(expr.target, env)
            if isinstance(target, AxomInstance):
                if expr.name not in target.fields:
                    raise AxomRuntimeError(f"Field '{expr.name}' not found on {target.class_name}.", expr.line)
                return target.fields[expr.name]
            if expr.name == "length" and isinstance(target, (list, str, dict)):
                return len(target)
            if isinstance(target, dict):
                if expr.name not in target:
                    raise AxomRuntimeError(f"Key '{expr.name}' not found in map.", expr.line)
                return target[expr.name]
            if hasattr(target, "_axom_exports"):
                if expr.name not in target._axom_exports:
                    raise AxomRuntimeError(f"Symbol '{expr.name}' not exported by module '{target.name}'.", expr.line)
                return target._axom_exports[expr.name]
            if hasattr(target, "_stdlib_members"):
                if expr.name not in target._stdlib_members:
                    raise AxomRuntimeError(f"Member '{expr.name}' not found in stdlib module '{target.name}'.", expr.line)
                return target._stdlib_members[expr.name]
            raise AxomRuntimeError(f"Cannot access '.{expr.name}' on {type(target).__name__}.", expr.line)

        if isinstance(expr, MethodCallExpr):
            target = self._eval(expr.target, env)
            args = [self._eval(a, env) for a in expr.args]
            if hasattr(target, "_stdlib_members"):
                if expr.method not in target._stdlib_members:
                    raise AxomRuntimeError(f"Function '{expr.method}' not found in stdlib module '{target.name}'.", expr.line)
                fn_obj = target._stdlib_members[expr.method]
                if not callable(fn_obj):
                    raise AxomRuntimeError(f"'{expr.method}' in '{target.name}' is not callable.", expr.line)
                try:
                    return fn_obj(*args)
                except Exception as err:
                    raise AxomRuntimeError(f"{target.name}.{expr.method} failed: {err}", expr.line)
            if hasattr(target, "_axom_exports"):
                if expr.method not in target._axom_exports:
                    raise AxomRuntimeError(f"Function '{expr.method}' not exported by module '{target.name}'.", expr.line)
                fn_entry = target._axom_exports[expr.method]
                if not isinstance(fn_entry, tuple) or len(fn_entry) != 2:
                    raise AxomRuntimeError(f"'{expr.method}' in module '{target.name}' is not callable.", expr.line)
                mod_interp, fn_decl = fn_entry
                if len(args) != len(fn_decl.params):
                    raise AxomRuntimeError(
                        f"Function '{fn_decl.name}' expects {len(fn_decl.params)} argument(s), got {len(args)}.",
                        expr.line,
                    )
                fn_env = Environment(parent=mod_interp.globals)
                for p, a_val in zip(fn_decl.params, args):
                    fn_env.define(p, a_val)
                try:
                    for s in fn_decl.body:
                        mod_interp._exec(s, fn_env)
                except _ReturnSignal as ret:
                    return ret.value
                return None
            if isinstance(target, AxomInstance):
                cls_decl = self.classes.get(target.class_name)
                method_fn = next((m for m in cls_decl.methods if m.name == expr.method), None) if cls_decl else None
                if method_fn is None:
                    raise AxomRuntimeError(f"Method '{expr.method}' not found on {target.class_name}.", expr.line)
                if len(args) != len(method_fn.params):
                    raise AxomRuntimeError(
                        f"Method '{method_fn.name}' expects {len(method_fn.params)} argument(s), got {len(args)}.",
                        expr.line,
                    )
                m_env = Environment(parent=self.globals)
                m_env.define("yeh", target)
                for p, a_val in zip(method_fn.params, args):
                    m_env.define(p, a_val)
                try:
                    for s in method_fn.body:
                        self._exec(s, m_env)
                except _ReturnSignal as ret:
                    return ret.value
                return None
            if isinstance(target, list):
                method_name = METHOD_ALIASES.get(expr.method, expr.method)
                if method_name == "add":
                    if len(args) != 1:
                        raise AxomRuntimeError("list.add(x) / list.daalo(x) expects 1 argument.", expr.line)
                    target.append(args[0])
                    return len(target)
                if method_name == "remove":
                    if len(args) != 1:
                        raise AxomRuntimeError("list.remove(index) / list.hatao(index) expects 1 argument.", expr.line)
                    try:
                        return target.pop(args[0])
                    except (IndexError, TypeError) as err:
                        raise AxomRuntimeError(f"list.remove error: {err}", expr.line)
                if method_name == "clear":
                    if args:
                        raise AxomRuntimeError("list.clear() expects no arguments.", expr.line)
                    target.clear()
                    return None
                if method_name == "includes":
                    if len(args) != 1:
                        raise AxomRuntimeError("list.includes(x) / list.shamil(x) expects 1 argument.", expr.line)
                    return args[0] in target
                if method_name == "join":
                    sep = str(args[0]) if args else ","
                    return sep.join(format_value(x) for x in target)
                if method_name == "reverse":
                    target.reverse()
                    return target
                if method_name == "sort":
                    try:
                        target.sort()
                    except TypeError as err:
                        raise AxomRuntimeError(f"list.sort error: {err}", expr.line)
                    return target
            raise AxomRuntimeError(f"Unknown method '.{expr.method}()' on {type(target).__name__}.", expr.line)

        if isinstance(expr, NewExpr):
            if expr.class_name not in self.classes:
                raise AxomRuntimeError(f"Undefined class '{expr.class_name}'.", expr.line)
            cls_decl = self.classes[expr.class_name]
            inst = AxomInstance(expr.class_name)
            args = [self._eval(a, env) for a in expr.args]
            init_fn = next((m for m in cls_decl.methods if m.name == "init"), None)
            if init_fn is not None:
                if len(args) != len(init_fn.params):
                    raise AxomRuntimeError(
                        f"Constructor '{cls_decl.name}' expects {len(init_fn.params)} argument(s), got {len(args)}.",
                        expr.line,
                    )
                c_env = Environment(parent=self.globals)
                c_env.define("yeh", inst)
                for p, a_val in zip(init_fn.params, args):
                    c_env.define(p, a_val)
                try:
                    for s in init_fn.body:
                        self._exec(s, c_env)
                except _ReturnSignal:
                    pass
            return inst

        if isinstance(expr, Identifier):
            return env.get(expr.name, expr.line)

        if isinstance(expr, UnaryOp):
            val = self._eval(expr.operand, env)
            if expr.op == "-":
                return -val
            if expr.op == "not":
                return not bool(val)
            raise AxomRuntimeError(f"Unknown unary operator '{expr.op}'", expr.line)

        if isinstance(expr, BinaryOp):
            if expr.op == "and":
                left = self._eval(expr.left, env)
                return bool(left) and bool(self._eval(expr.right, env))
            if expr.op == "or":
                left = self._eval(expr.left, env)
                return bool(left) or bool(self._eval(expr.right, env))

            left = self._eval(expr.left, env)
            right = self._eval(expr.right, env)

            try:
                if expr.op == "+":
                    if isinstance(left, str) or isinstance(right, str):
                        return format_value(left) + format_value(right)
                    return left + right
                if expr.op == "-":
                    return left - right
                if expr.op == "*":
                    return left * right
                if expr.op == "/":
                    if right == 0:
                        raise AxomRuntimeError("Division by zero is not allowed.", expr.line)
                    return left / right
                if expr.op == "%":
                    return left % right
                if expr.op == "==":
                    return left == right
                if expr.op == "!=":
                    return left != right
                if expr.op == ">":
                    return left > right
                if expr.op == ">=":
                    return left >= right
                if expr.op == "<":
                    return left < right
                if expr.op == "<=":
                    return left <= right
            except AxomRuntimeError:
                raise
            except (TypeError, ValueError, OverflowError, ZeroDivisionError) as err:
                raise AxomRuntimeError(f"Invalid operands for '{expr.op}': {err}", expr.line) from err
            raise AxomRuntimeError(f"Unknown operator '{expr.op}'", expr.line)

        if isinstance(expr, CallExpr):
            callee = BUILTIN_ALIASES.get(expr.callee, expr.callee)
            builtin_args = [self._eval(a, env) for a in expr.args] if callee in (
                "length", "upper", "lower", "trim", "random", "round",
                "saveData", "loadData", "deleteData",
                "split", "replace", "contains", "toNumber", "toText", "jsonParse", "jsonStringify",
                "khojo"
            ) else None
            if callee == "khojo":
                items = builtin_args[0]
                q = str(builtin_args[1]).lower()
                return [it for it in items if q in _py_json.dumps(it).lower() or q in str(it).lower()]
            if callee == "split":
                return str(builtin_args[0]).split(str(builtin_args[1]))
            if callee == "replace":
                return str(builtin_args[0]).replace(str(builtin_args[1]), str(builtin_args[2]))
            if callee == "contains":
                return builtin_args[1] in builtin_args[0]
            if callee == "toNumber":
                s = str(builtin_args[0]).strip()
                return float(s) if "." in s else int(s)
            if callee == "toText":
                return format_value(builtin_args[0])
            if callee == "jsonParse":
                return _py_json.loads(str(builtin_args[0]))
            if callee == "jsonStringify":
                return _py_json.dumps(builtin_args[0])
            if callee == "saveData":
                self.storage[str(builtin_args[0])] = builtin_args[1]
                return builtin_args[1]
            if callee == "loadData":
                fallback = builtin_args[1] if len(builtin_args) > 1 else None
                return self.storage.get(str(builtin_args[0]), fallback)
            if callee == "deleteData":
                self.storage.pop(str(builtin_args[0]), None)
                return None
            if callee == "length":
                return len(builtin_args[0])
            if callee == "upper":
                return str(builtin_args[0]).upper()
            if callee == "lower":
                return str(builtin_args[0]).lower()
            if callee == "trim":
                return str(builtin_args[0]).strip()
            if callee == "random":
                if len(builtin_args) == 2:
                    return _py_random.randint(int(builtin_args[0]), int(builtin_args[1]))
                return _py_random.random()
            if callee == "round":
                return round(builtin_args[0])
            if callee == "json":
                from axom.stdlib import json_response
                val = self._eval(expr.args[0], env) if expr.args else None
                status = int(self._eval(expr.args[1], env)) if len(expr.args) > 1 else 200
                hdrs = self._eval(expr.args[2], env) if len(expr.args) > 2 else None
                return json_response(val, status=status, headers=hdrs)
            if callee in ("response", "jawaab"):
                from axom.stdlib.builtins_std import text_response
                val = self._eval(expr.args[0], env) if expr.args else ""
                status = int(self._eval(expr.args[1], env)) if len(expr.args) > 1 else 200
                hdrs = self._eval(expr.args[2], env) if len(expr.args) > 2 else None
                return text_response(val, status=status, headers=hdrs)
            if callee in ("serverStart", "sevaChalaao"):
                port = int(self._eval(expr.args[0], env)) if expr.args else 8080
                bg = bool(self._eval(expr.args[1], env)) if len(expr.args) > 1 else False
                cors = bool(self._eval(expr.args[2], env)) if len(expr.args) > 2 else False
                return self.start_server(port=port, background=bg, cors=cors)
            if callee not in self.functions:
                raise AxomRuntimeError(f"Undefined function '{expr.callee}'.", expr.line)
            fn = self.functions[expr.callee]
            if len(expr.args) != len(fn.params):
                raise AxomRuntimeError(
                    f"Function '{fn.name}' expects {len(fn.params)} argument(s), got {len(expr.args)}.",
                    expr.line,
                )
            fn_env = Environment(parent=self.globals)
            ptypes = getattr(fn, "param_types", {})
            from axom.semantic.types import normalize_type, runtime_matches
            for param, arg_expr in zip(fn.params, expr.args):
                arg_val = self._eval(arg_expr, env)
                p_ann = ptypes.get(param)
                if p_ann and not runtime_matches(p_ann, arg_val):
                    raise AxomRuntimeError(
                        f"Parameter '{param}' of '{fn.name}' expects '{normalize_type(p_ann)}', got {type(arg_val).__name__}.",
                        expr.line,
                    )
                fn_env.define(param, arg_val)
            ret_type = getattr(fn, "return_type", None)
            try:
                for s in fn.body:
                    self._exec(s, fn_env)
            except _ReturnSignal as ret:
                if ret_type and not runtime_matches(ret_type, ret.value):
                    raise AxomRuntimeError(
                        f"Return value of '{fn.name}' expects '{normalize_type(ret_type)}', got {type(ret.value).__name__}.",
                        expr.line,
                    )
                return ret.value
            return None

        raise AxomRuntimeError(f"Unsupported expression: {type(expr).__name__}")
