"""AST node definitions for AXOM LANG v0.1."""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple


@dataclass
class Program:
    statements: List[Any]


# --- Statements ---

@dataclass
class VarDecl:
    name: str
    value: Any
    line: int


@dataclass
class AssignStmt:
    name: str
    value: Any
    line: int


@dataclass
class PrintStmt:
    expr: Any
    line: int


@dataclass
class IfStmt:
    condition: Any
    then_body: List[Any]
    else_body: Optional[List[Any]]
    line: int


@dataclass
class WhileStmt:
    condition: Any
    body: List[Any]
    line: int


@dataclass
class ForInStmt:
    var_name: str
    iterable: Any
    body: List[Any]
    line: int


@dataclass
class FuncDecl:
    name: str
    params: List[str]
    body: List[Any]
    line: int


@dataclass
class ReturnStmt:
    value: Optional[Any]
    line: int


@dataclass
class ExprStmt:
    expr: Any
    line: int


# --- Web UI Nodes ---

@dataclass
class PageNode:
    name: str
    title: Optional[str] = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class HeadingNode:
    text: Any
    level: int = 1
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class ParagraphNode:
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class BoxNode:
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class ButtonNode:
    label: Any
    on_click: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class InputNode:
    placeholder: Any
    bind_var: Optional[str] = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class ImageNode:
    src: Any
    alt: Any = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class LinkNode:
    label: Any
    href: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class ComponentDecl:
    name: str
    params: List[str] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class ComponentCallNode:
    name: str
    args: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class RouteDecl:
    path: str
    page_name: str
    line: int = 0


@dataclass
class UIForInNode:
    var_name: str
    iterable: Any
    body: List[Any] = field(default_factory=list)
    line: int = 0


# --- Expressions ---

@dataclass
class Literal:
    value: Any
    line: int


@dataclass
class ListLiteral:
    elements: List[Any]
    line: int


@dataclass
class IndexExpr:
    target: Any
    index: Any
    line: int


@dataclass
class Identifier:
    name: str
    line: int


@dataclass
class BinaryOp:
    left: Any
    op: str
    right: Any
    line: int


@dataclass
class UnaryOp:
    op: str
    operand: Any
    line: int


@dataclass
class CallExpr:
    callee: str
    args: List[Any]
    line: int
