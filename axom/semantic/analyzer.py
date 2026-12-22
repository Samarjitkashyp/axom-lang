from __future__ import annotations

from dataclasses import dataclass, field
from dataclasses import fields, is_dataclass
from typing import Any, Dict, List, Optional, Set

from axom.ast_nodes import (
    AssignStmt,
    BinaryOp,
    CallExpr,
    ClassDecl,
    ComponentDecl,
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
    PageNode,
    PrintStmt,
    Program,
    ReturnStmt,
    RouteDecl,
    TimerStmt,
    TryCatchStmt,
    UnaryOp,
    VarDecl,
    WhileStmt,
)
from axom.semantic.types import is_compatible, normalize_type


_BUILTIN_CALLS = frozenset({
    "length", "upper", "lower", "trim", "random", "round", "saveData",
    "loadData", "deleteData", "navigate", "scrollToTop", "copyText", "split",
    "replace", "contains", "toNumber", "toText", "jsonParse", "jsonStringify",
    "khojo", "sandeshDikhao", "themeBadlo", "downloadKaro", "bolkarBatao",
    "awaazLikho", "baanto", "chhapaaiKaro", "netJaanch", "bhashaBadlo",
    "bhasha", "jashnManao", "padhneKaSamay", "shabdGino", "nakalKaro",
    "chipkaao", "uparJaao", "padhaiPatrika", "raastaParam", "queryParam",
    "jaao", "jagahBatao", "taarJodo", "json", "response", "jawaab",
    "serverStart", "sevaChalaao", "yaadRakho", "yaadLao", "bhoolJao",
    "leJao", "uparJao", "nakalKaro", "lambai", "bada", "chhota", "kaato",
    "todDo", "badlo", "kyaHai", "numberBanao", "textBanao", "jsonKholo",
    "jsonBanao", "goloKaro", "ankChuno",
})


@dataclass
class SemanticDiagnostic:
    level: str  # "error" | "warning"
    message: str
    line: int = 0

    def format(self) -> str:
        prefix = "Error" if self.level == "error" else "Warning"
        loc = f"[Line {self.line}] " if self.line else ""
        return f"{loc}{prefix}: {self.message}"


@dataclass
class SemanticReport:
    errors: List[SemanticDiagnostic] = field(default_factory=list)
    warnings: List[SemanticDiagnostic] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


class _LexicalScope:
    def __init__(self, parent: Optional["_LexicalScope"] = None) -> None:
        self.parent = parent
        self.vars: Dict[str, str] = {}

    def define(self, name: str, type_name: str) -> None:
        self.vars[name] = type_name

    def lookup(self, name: str) -> Optional[str]:
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None

    def exists_here(self, name: str) -> bool:
        return name in self.vars


@dataclass
class _FuncSig:
    name: str
    params: List[str]
    param_types: Dict[str, str]
    return_type: str
    line: int


class SemanticAnalyzer:
    """Static semantic & optional type analyzer for AXOM LANG."""

    def __init__(self) -> None:
        self.errors: List[SemanticDiagnostic] = []
        self.warnings: List[SemanticDiagnostic] = []
        self.functions: Dict[str, _FuncSig] = {}
        self.classes: Set[str] = set()
        self.components: Set[str] = set()
        self.pages: Set[str] = set()
        self._collecting_globals = False

    def _err(self, msg: str, line: int = 0) -> None:
        self.errors.append(SemanticDiagnostic(level="error", message=msg, line=line))

    def _warn(self, msg: str, line: int = 0) -> None:
        self.warnings.append(SemanticDiagnostic(level="warning", message=msg, line=line))

    def analyze(self, program: Program) -> SemanticReport:
        self.errors = []
        self.warnings = []
        self.functions = {}
        self.classes = set()
        self.components = set()
        self.pages = set()
        self._collecting_globals = True

        global_scope = _LexicalScope()
        for std_mod in ("math", "ganit", "file", "fayal", "date", "samay", "crypto", "gupt", "env", "mahaul"):
            global_scope.define(std_mod, "module")

        # First pass: collect top-level declarations for forward references & duplicate checks
        for stmt in program.statements:
            if isinstance(stmt, FuncDecl):
                if stmt.name in self.functions:
                    self._err(f"Duplicate function declaration '{stmt.name}'.", stmt.line)
                else:
                    ptypes = {p: normalize_type(stmt.param_types.get(p)) for p in stmt.params}
                    rtype = normalize_type(stmt.return_type) if stmt.return_type else "any"
                    self.functions[stmt.name] = _FuncSig(
                        name=stmt.name,
                        params=list(stmt.params),
                        param_types=ptypes,
                        return_type=rtype,
                        line=stmt.line,
                    )
            elif isinstance(stmt, ClassDecl):
                if stmt.name in self.classes:
                    self._err(f"Duplicate class declaration '{stmt.name}'.", stmt.line)
                self.classes.add(stmt.name)
            elif isinstance(stmt, ComponentDecl):
                if stmt.name in self.components:
                    self._err(f"Duplicate component declaration '{stmt.name}'.", stmt.line)
                self.components.add(stmt.name)
            elif isinstance(stmt, PageNode):
                if stmt.name in self.pages:
                    self._err(f"Duplicate page declaration '{stmt.name}'.", stmt.line)
                self.pages.add(stmt.name)
            elif type(stmt).__name__ == "ModuleDecl":
                global_scope.define(stmt.alias, "module")
            elif isinstance(stmt, VarDecl):
                if global_scope.exists_here(stmt.name) and stmt.type_ann:
                    self._warn(f"Variable '{stmt.name}' redeclared in the same scope.", stmt.line)
                inferred = self._infer_expr(stmt.value, global_scope)
                ann = normalize_type(stmt.type_ann) if stmt.type_ann else inferred
                global_scope.define(stmt.name, ann)

        # Second pass: analyze all statements deeply
        self._collecting_globals = False
        self._analyze_block(program.statements, global_scope, expected_return=None, is_top=True)
        return SemanticReport(errors=self.errors, warnings=self.warnings)

    def _analyze_block(
        self,
        stmts: List[Any],
        scope: _LexicalScope,
        expected_return: Optional[str],
        is_top: bool = False,
    ) -> None:
        terminated = False
        for stmt in stmts:
            if terminated:
                self._warn("Unreachable code after 'bhejo' statement.", getattr(stmt, "line", 0))
                break
            self._analyze_stmt(stmt, scope, expected_return=expected_return, is_top=is_top)
            if isinstance(stmt, ReturnStmt):
                terminated = True

    def _analyze_ui_tree(self, node: Any, scope: _LexicalScope, seen: Optional[Set[int]] = None) -> None:
        if node is None or isinstance(node, (str, int, float, bool)):
            return
        visited = seen if seen is not None else set()
        if id(node) in visited:
            return
        visited.add(id(node))
        expr_names = {
            "Literal", "ListLiteral", "MapLiteral", "Identifier", "UnaryOp", "BinaryOp",
            "CallExpr", "IndexExpr", "MemberExpr", "MethodCallExpr", "NewExpr",
        }
        if type(node).__name__ in expr_names:
            self._infer_expr(node, scope)
            return
        if isinstance(node, (list, tuple)):
            for item in node:
                self._analyze_ui_tree(item, scope, visited)
            return
        if not is_dataclass(node):
            return
        kind = type(node).__name__
        if kind == "UIForInNode":
            self._infer_expr(getattr(node, "iterable", None), scope)
            loop_scope = _LexicalScope(parent=scope)
            loop_scope.define(getattr(node, "var_name", "_item"), "any")
            self._analyze_ui_tree(getattr(node, "body", []), loop_scope, visited)
            return
        if kind == "UIIfNode":
            self._infer_expr(getattr(node, "condition", None), scope)
            self._analyze_ui_tree(getattr(node, "then_body", []), _LexicalScope(scope), visited)
            self._analyze_ui_tree(getattr(node, "else_body", []), _LexicalScope(scope), visited)
            return
        if kind == "ComponentCallNode" and getattr(node, "name", None) not in self.components:
            self._err(f"Undefined component '{node.name}'.", getattr(node, "line", 0))
        bind_var = getattr(node, "bind_var", None)
        if isinstance(bind_var, str) and bind_var and scope.lookup(bind_var) is None:
            self._err(f"Undefined variable '{bind_var}'.", getattr(node, "line", 0))
        for field_info in fields(node):
            value = getattr(node, field_info.name)
            if field_info.name in {"line", "name", "tag", "kind", "bind_var"}:
                continue
            if field_info.name in {"on_click", "on_submit", "on_change", "on_key_press", "on_mount", "on_unmount"}:
                if value:
                    self._analyze_block(value, _LexicalScope(parent=scope), expected_return=None)
            else:
                self._analyze_ui_tree(value, scope, visited)

    def _analyze_stmt(
        self,
        stmt: Any,
        scope: _LexicalScope,
        expected_return: Optional[str],
        is_top: bool = False,
    ) -> None:
        if isinstance(stmt, VarDecl):
            val_t = self._infer_expr(stmt.value, scope)
            if stmt.type_ann:
                ann_t = normalize_type(stmt.type_ann)
                if not is_compatible(ann_t, val_t):
                    self._err(
                        f"Type mismatch for '{stmt.name}': expected '{ann_t}', got '{val_t}'.",
                        stmt.line,
                    )
                if not is_top and scope.exists_here(stmt.name):
                    self._warn(f"Variable '{stmt.name}' redeclared in the same scope.", stmt.line)
                scope.define(stmt.name, ann_t)
            else:
                if not is_top and scope.exists_here(stmt.name):
                    self._warn(f"Variable '{stmt.name}' redeclared in the same scope.", stmt.line)
                scope.define(stmt.name, val_t)
            return

        if isinstance(stmt, AssignStmt):
            val_t = self._infer_expr(stmt.value, scope)
            declared_t = scope.lookup(stmt.name)
            if declared_t is None:
                self._err(f"Assignment to undefined variable '{stmt.name}'.", stmt.line)
                return
            if declared_t is not None and declared_t != "any":
                if not is_compatible(declared_t, val_t):
                    self._err(
                        f"Cannot assign '{val_t}' to '{stmt.name}' of type '{declared_t}'.",
                        stmt.line,
                    )
            return

        if isinstance(stmt, (MemberAssignStmt, IndexAssignStmt)):
            self._infer_expr(stmt.value, scope)
            return

        if isinstance(stmt, PrintStmt):
            self._infer_expr(stmt.expr, scope)
            return

        if isinstance(stmt, ExprStmt):
            self._infer_expr(stmt.expr, scope)
            return

        if isinstance(stmt, ReturnStmt):
            ret_t = self._infer_expr(stmt.value, scope) if stmt.value is not None else "void"
            if expected_return is not None and expected_return != "any":
                if expected_return == "void" and stmt.value is not None:
                    self._err("Function with 'void' return type cannot return a value.", stmt.line)
                elif expected_return != "void" and not is_compatible(expected_return, ret_t):
                    self._err(
                        f"Invalid return type: expected '{expected_return}', got '{ret_t}'.",
                        stmt.line,
                    )
            return

        if isinstance(stmt, FuncDecl):
            fn_scope = _LexicalScope(parent=scope)
            for p in stmt.params:
                pt = normalize_type(stmt.param_types.get(p)) if stmt.param_types.get(p) else "any"
                fn_scope.define(p, pt)
            ret = normalize_type(stmt.return_type) if stmt.return_type else None
            self._analyze_block(stmt.body, fn_scope, expected_return=ret)
            return

        if isinstance(stmt, ClassDecl):
            class_scope = _LexicalScope(parent=scope)
            class_scope.define("yeh", stmt.name)
            for m in stmt.methods:
                self._analyze_stmt(m, class_scope, expected_return=None)
            return

        if isinstance(stmt, IfStmt):
            self._infer_expr(stmt.condition, scope)
            self._analyze_block(stmt.then_body, _LexicalScope(scope), expected_return=expected_return)
            if stmt.else_body:
                self._analyze_block(stmt.else_body, _LexicalScope(scope), expected_return=expected_return)
            return

        if isinstance(stmt, WhileStmt):
            self._infer_expr(stmt.condition, scope)
            self._analyze_block(stmt.body, _LexicalScope(scope), expected_return=expected_return)
            return

        if isinstance(stmt, ForInStmt):
            self._infer_expr(stmt.iterable, scope)
            loop_scope = _LexicalScope(scope)
            loop_scope.define(stmt.var_name, "any")
            self._analyze_block(stmt.body, loop_scope, expected_return=expected_return)
            return

        if isinstance(stmt, TimerStmt):
            self._infer_expr(stmt.ms_expr, scope)
            self._analyze_block(stmt.body, _LexicalScope(scope), expected_return=None)
            return

        if isinstance(stmt, TryCatchStmt):
            self._analyze_block(stmt.try_body, _LexicalScope(scope), expected_return=expected_return)
            c_scope = _LexicalScope(scope)
            c_scope.define(stmt.err_var, "any")
            self._analyze_block(stmt.catch_body, c_scope, expected_return=expected_return)
            return

        if isinstance(stmt, FetchStmt):
            self._infer_expr(stmt.url_expr, scope)
            if stmt.body_expr is not None:
                self._infer_expr(stmt.body_expr, scope)
            cb_scope = _LexicalScope(scope)
            cb_scope.define(stmt.resp_var, "any")
            self._analyze_block(stmt.callback_body, cb_scope, expected_return=None)
            return

        if isinstance(stmt, RouteDecl):
            if self.pages and stmt.page_name not in self.pages:
                self._err(f"Route '{stmt.path}' points to undefined page '{stmt.page_name}'.", stmt.line)
            return

        if type(stmt).__name__ == "ServerRouteDecl":
            for req_param, body in stmt.handlers.values():
                handler_scope = _LexicalScope(parent=scope)
                if req_param:
                    handler_scope.define(req_param, "map")
                self._analyze_block(body, handler_scope, expected_return=None)
            return

        if isinstance(stmt, ComponentDecl):
            comp_scope = _LexicalScope(scope)
            for p in stmt.params:
                comp_scope.define(p, "any")
            for s_name, s_init in getattr(stmt, "states", []):
                comp_scope.define(s_name, self._infer_expr(s_init, comp_scope))
            if getattr(stmt, "on_mount", None):
                self._analyze_block(stmt.on_mount, comp_scope, expected_return=None)
            if getattr(stmt, "on_unmount", None):
                self._analyze_block(stmt.on_unmount, comp_scope, expected_return=None)
            self._analyze_ui_tree(stmt.body, comp_scope)
            return

        if isinstance(stmt, PageNode):
            if getattr(stmt, "on_load", None):
                self._analyze_block(stmt.on_load, _LexicalScope(scope), expected_return=None)
            self._analyze_ui_tree(stmt.body, _LexicalScope(scope))
            return

        if type(stmt).__name__ == "ModuleDecl":
            mod_scope = _LexicalScope(parent=None)
            module_classes = {ms.name for ms in stmt.statements if isinstance(ms, ClassDecl)}
            saved_classes = self.classes
            self.classes = set(saved_classes) | module_classes
            for std_mod in ("math", "ganit", "file", "fayal", "date", "samay", "crypto", "gupt", "env", "mahaul"):
                mod_scope.define(std_mod, "module")
            declared: Set[str] = set()
            for ms in stmt.statements:
                if isinstance(ms, (FuncDecl, ClassDecl, VarDecl)):
                    declared.add(ms.name)
                if isinstance(ms, FuncDecl):
                    mod_scope.define(ms.name, "function")
            self._analyze_block(stmt.statements, mod_scope, expected_return=None)
            self.classes = saved_classes
            for exp_name in stmt.exports:
                if exp_name not in declared:
                    self._err(
                        f"Module '{stmt.alias}' exports undefined symbol '{exp_name}'.",
                        stmt.line,
                    )
            return

    def _infer_expr(self, expr: Any, scope: _LexicalScope) -> str:
        if expr is None:
            return "null"
        if isinstance(expr, Literal):
            val = expr.value
            if val is None:
                return "null"
            if isinstance(val, bool):
                return "boolean"
            if isinstance(val, (int, float)):
                return "number"
            if isinstance(val, str):
                return "text"
            return "any"

        if isinstance(expr, ListLiteral):
            if not expr.elements:
                return "list"
            elem_types = {self._infer_expr(it, scope) for it in expr.elements}
            if len(elem_types) == 1:
                only = next(iter(elem_types))
                if only != "any":
                    return f"list<{only}>"
            return "list"

        if isinstance(expr, MapLiteral):
            return "map"

        if isinstance(expr, Identifier):
            found = scope.lookup(expr.name)
            if found is None:
                if not self._collecting_globals:
                    self._err(f"Undefined variable '{expr.name}'.", getattr(expr, "line", 0))
                return "any"
            return found

        if isinstance(expr, UnaryOp):
            rt = self._infer_expr(expr.operand, scope)
            if expr.op == "!":
                return "boolean"
            if expr.op == "-":
                if rt not in ("number", "any"):
                    self._err(f"Unary '-' requires 'number', got '{rt}'.", expr.line)
                return "number"
            return "any"

        if isinstance(expr, BinaryOp):
            lt = self._infer_expr(expr.left, scope)
            rt = self._infer_expr(expr.right, scope)
            if expr.op in ("==", "!=", "<", "<=", ">", ">=", "&&", "||"):
                return "boolean"
            if expr.op == "+":
                if lt == "text" or rt == "text":
                    return "text"
                if lt == "number" and rt == "number":
                    return "number"
                return "any"
            if expr.op in ("-", "*", "/", "%"):
                if lt not in ("number", "any") or rt not in ("number", "any"):
                    self._err(
                        f"Operator '{expr.op}' requires numbers, got '{lt}' and '{rt}'.",
                        expr.line,
                    )
                return "number"
            return "any"

        if isinstance(expr, CallExpr):
            arg_types = [self._infer_expr(a, scope) for a in expr.args]
            sig = self.functions.get(expr.callee)
            if sig is not None:
                if len(expr.args) != len(sig.params):
                    self._err(
                        f"Function '{sig.name}' expects {len(sig.params)} argument(s), got {len(expr.args)}.",
                        expr.line,
                    )
                for idx, (p_name, arg_t) in enumerate(zip(sig.params, arg_types)):
                    expected_t = sig.param_types.get(p_name, "any")
                    if expected_t != "any" and not is_compatible(expected_t, arg_t):
                        self._err(
                            f"Argument {idx + 1} ('{p_name}') of '{sig.name}' expects '{expected_t}', got '{arg_t}'.",
                            expr.line,
                        )
                return sig.return_type
            if expr.callee not in _BUILTIN_CALLS and scope.lookup(expr.callee) is None:
                if not self._collecting_globals:
                    self._err(f"Undefined function '{expr.callee}'.", expr.line)
            return "any"

        if isinstance(expr, IndexExpr):
            self._infer_expr(expr.target, scope)
            self._infer_expr(expr.index, scope)
            return "any"

        if isinstance(expr, MemberExpr):
            self._infer_expr(expr.target, scope)
            return "any"

        if isinstance(expr, MethodCallExpr):
            self._infer_expr(expr.target, scope)
            for a in expr.args:
                self._infer_expr(a, scope)
            return "any"

        if isinstance(expr, NewExpr):
            for a in expr.args:
                self._infer_expr(a, scope)
            if not self._collecting_globals and expr.class_name not in self.classes:
                self._err(f"Undefined class '{expr.class_name}'.", expr.line)
            return expr.class_name

        return "any"


def analyze_program(program: Program) -> SemanticReport:
    return SemanticAnalyzer().analyze(program)
