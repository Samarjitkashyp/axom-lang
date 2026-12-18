"""Terminal interpreter for AXOM LANG v0.1 (used by `axom run`)."""

from typing import Any, Dict, List, Optional
from axom.ast_nodes import (
    AnimateDecl,
    AssignStmt,
    BinaryOp,
    CallExpr,
    ComponentDecl,
    ExprStmt,
    ForInStmt,
    FuncDecl,
    GoogleFontDecl,
    Identifier,
    IfStmt,
    IndexExpr,
    ListLiteral,
    Literal,
    PageNode,
    PrintStmt,
    Program,
    ReturnStmt,
    RouteDecl,
    StyleDecl,
    TokensDecl,
    UnaryOp,
    VarDecl,
    WhileStmt,
)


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


class Interpreter:
    def __init__(self, output_fn=print):
        self.globals = Environment()
        self.functions: Dict[str, FuncDecl] = {}
        self.output_fn = output_fn

    def run(self, program: Program) -> None:
        for stmt in program.statements:
            self._exec(stmt, self.globals)

    def _exec(self, stmt: Any, env: Environment) -> None:
        if isinstance(stmt, PageNode):
            raise AxomRuntimeError(
                f"Page '{stmt.name}' is a web UI block. Use 'axom build <file.ax>' to generate the website.",
                stmt.line,
            )

        if isinstance(stmt, (ComponentDecl, RouteDecl, StyleDecl, AnimateDecl, TokensDecl, GoogleFontDecl)):
            return

        if isinstance(stmt, VarDecl):
            val = self._eval(stmt.value, env)
            env.define(stmt.name, val)
            return

        if isinstance(stmt, AssignStmt):
            val = self._eval(stmt.value, env)
            env.assign(stmt.name, val, stmt.line)
            return

        if isinstance(stmt, PrintStmt):
            val = self._eval(stmt.expr, env)
            self.output_fn(format_value(val))
            return

        if isinstance(stmt, FuncDecl):
            self.functions[stmt.name] = stmt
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

        if isinstance(stmt, ExprStmt):
            self._eval(stmt.expr, env)
            return

        raise AxomRuntimeError(f"Unsupported statement: {type(stmt).__name__}")

    def _eval(self, expr: Any, env: Environment) -> Any:
        if isinstance(expr, Literal):
            return expr.value

        if isinstance(expr, ListLiteral):
            return [self._eval(e, env) for e in expr.elements]

        if isinstance(expr, IndexExpr):
            target = self._eval(expr.target, env)
            idx = self._eval(expr.index, env)
            try:
                return target[idx]
            except (IndexError, KeyError, TypeError) as err:
                raise AxomRuntimeError(f"Invalid index access: {err}", expr.line)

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
            raise AxomRuntimeError(f"Unknown operator '{expr.op}'", expr.line)

        if isinstance(expr, CallExpr):
            if expr.callee not in self.functions:
                raise AxomRuntimeError(f"Undefined function '{expr.callee}'.", expr.line)
            fn = self.functions[expr.callee]
            if len(expr.args) != len(fn.params):
                raise AxomRuntimeError(
                    f"Function '{fn.name}' expects {len(fn.params)} argument(s), got {len(expr.args)}.",
                    expr.line,
                )
            fn_env = Environment(parent=self.globals)
            for param, arg_expr in zip(fn.params, expr.args):
                fn_env.define(param, self._eval(arg_expr, env))
            try:
                for s in fn.body:
                    self._exec(s, fn_env)
            except _ReturnSignal as ret:
                return ret.value
            return None

        raise AxomRuntimeError(f"Unsupported expression: {type(expr).__name__}")
