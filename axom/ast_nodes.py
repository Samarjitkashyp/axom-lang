"""AST node definitions for AXOM LANG v0.1."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class Program:
    statements: List[Any]


# --- Statements ---

@dataclass
class VarDecl:
    name: str
    value: Any
    line: int
    type_ann: Optional[str] = None


@dataclass
class AssignStmt:
    name: str
    value: Any
    line: int


@dataclass
class MemberAssignStmt:
    target: Any
    name: str
    value: Any
    line: int


@dataclass
class IndexAssignStmt:
    target: Any
    index: Any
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
class TimerStmt:
    kind: str  # "timeout" or "interval"
    delay_ms: Any
    body: List[Any]
    line: int


@dataclass
class TryCatchStmt:
    try_body: List[Any]
    error_var: str
    catch_body: List[Any]
    line: int


@dataclass
class FetchStmt:
    method: str  # "GET" or "POST"
    url: Any
    body_expr: Optional[Any]
    result_var: str
    callback_body: List[Any]
    line: int


@dataclass
class FuncDecl:
    name: str
    params: List[str]
    body: List[Any]
    line: int
    param_types: Dict[str, Optional[str]] = field(default_factory=dict)
    return_type: Optional[str] = None


@dataclass
class ClassDecl:
    name: str
    methods: List[FuncDecl]
    line: int


@dataclass
class NewExpr:
    class_name: str
    args: List[Any]
    line: int


@dataclass
class ReturnStmt:
    value: Optional[Any]
    line: int


@dataclass
class LaoStmt:
    path: str
    line: int
    alias: Optional[str] = None
    is_bare: bool = False


@dataclass
class ExportStmt:
    target_name: str
    line: int = 0


@dataclass
class ModuleDecl:
    alias: str
    statements: List[Any] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    line: int = 0


@dataclass
class ServerRouteDecl:
    path: str
    handlers: Dict[str, Tuple[Optional[str], List[Any]]] = field(default_factory=dict)
    line: int = 0


@dataclass
class ExprStmt:
    expr: Any
    line: int


# --- Web UI Nodes ---

@dataclass
class PageNode:
    name: str
    title: Optional[str] = None
    meta: List[Tuple[str, str]] = field(default_factory=list)
    favicon: Optional[str] = None
    seo: Dict[str, Any] = field(default_factory=dict)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    on_load: List[Any] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class HeadingNode:
    text: Any
    level: int = 1
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ParagraphNode:
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class BoxNode:
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SemanticBoxNode:
    tag: str
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TextStyleNode:
    tag: str
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class VoidTagNode:
    tag: str
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CanvasNode:
    width: Any = None
    height: Any = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SvgNode:
    content: Any
    width: Any = None
    height: Any = None
    view_box: Any = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class StyleDecl:
    name: str
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    line: int = 0


@dataclass
class AnimateDecl:
    name: str
    steps: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    line: int = 0


@dataclass
class TokensDecl:
    tokens: List[Tuple[str, Any]] = field(default_factory=list)
    line: int = 0


@dataclass
class GoogleFontDecl:
    family: str
    line: int = 0


@dataclass
class GridNode:
    columns: Any = 2
    gap: Any = "16px"
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ModalNode:
    is_open: Any
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ProgressNode:
    value: Any
    max_val: Any = 100
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SkeletonNode:
    width: Any = "100%"
    height: Any = "80px"
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TabNode:
    title: Any
    children: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class TabBoxNode:
    tabs: List[TabNode] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SliderNode:
    images: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class BadgeNode:
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class AvatarNode:
    src: Any
    size: Any = "48px"
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class AccordionItemNode:
    question: Any
    children: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class AccordionNode:
    items: List[AccordionItemNode] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class MenuBoxNode:
    label: Any
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CodeBoxNode:
    code: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class QrNode:
    data: Any
    size: Any = "160px"
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CounterNode:
    target: Any
    duration: Any = "1.5s"
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CameraNode:
    bind_var: str
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SignatureNode:
    bind_var: str
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class DropZoneNode:
    bind_var: str
    label: Any = "File yahan chhodo ya click karo"
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CountdownNode:
    until: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class StarRatingNode:
    bind_var: str
    max_stars: int = 5
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ShortcutStmt:
    combo: Any
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class ListNode:
    ordered: bool = False
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ListItemNode:
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TableNode:
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TableRowNode:
    children: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TableCellNode:
    text: Any
    is_header: bool = False
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class MediaNode:
    tag: str
    src: Any
    title: Any = None
    controls: bool = True
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ButtonNode:
    label: Any
    on_click: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class InputNode:
    placeholder: Any
    bind_var: Optional[str] = None
    input_type: str = "text"
    on_change: List[Any] = field(default_factory=list)
    on_key_press: List[Any] = field(default_factory=list)
    required: bool = False
    min_len: Optional[int] = None
    error_msg: Optional[str] = None
    show_eye: bool = False
    auto_save: bool = False
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class FormNode:
    children: List[Any] = field(default_factory=list)
    on_submit: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class LabelNode:
    text: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class TextareaNode:
    placeholder: Any
    bind_var: Optional[str] = None
    on_change: List[Any] = field(default_factory=list)
    on_key_press: List[Any] = field(default_factory=list)
    required: bool = False
    min_len: Optional[int] = None
    error_msg: Optional[str] = None
    show_eye: bool = False
    auto_save: bool = False
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SelectNode:
    bind_var: str
    options: Any
    on_change: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class CheckboxNode:
    bind_var: str
    label: Any
    on_change: List[Any] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class RadioNode:
    bind_var: str
    value: Any
    label: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ImageNode:
    src: Any
    alt: Any = None
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class LinkNode:
    label: Any
    href: Any
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    hover_styles: List[Tuple[str, Any]] = field(default_factory=list)
    focus_styles: List[Tuple[str, Any]] = field(default_factory=list)
    active_styles: List[Tuple[str, Any]] = field(default_factory=list)
    disabled_styles: List[Tuple[str, Any]] = field(default_factory=list)
    dark_styles: List[Tuple[str, Any]] = field(default_factory=list)
    tablet_styles: List[Tuple[str, Any]] = field(default_factory=list)
    desktop_styles: List[Tuple[str, Any]] = field(default_factory=list)
    mobile_styles: List[Tuple[str, Any]] = field(default_factory=list)
    extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = field(default_factory=list)
    use_styles: List[str] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class SlotNode:
    line: int = 0


@dataclass
class ComponentDecl:
    name: str
    params: List[str] = field(default_factory=list)
    param_defaults: Dict[str, Any] = field(default_factory=dict)
    states: List[Tuple[str, Any]] = field(default_factory=list)
    styles: List[Tuple[str, Any]] = field(default_factory=list)
    on_mount: List[Any] = field(default_factory=list)
    on_unmount: List[Any] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class ComponentCallNode:
    name: str
    args: List[Any] = field(default_factory=list)
    children: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class RouteDecl:
    path: str
    page_name: str
    guard: Optional[Any] = None
    line: int = 0


@dataclass
class JsImportDecl:
    path: str
    line: int = 0


@dataclass
class UIForInNode:
    var_name: str
    iterable: Any
    body: List[Any] = field(default_factory=list)
    line: int = 0


@dataclass
class UIIfNode:
    condition: Any
    then_body: List[Any] = field(default_factory=list)
    else_body: Optional[List[Any]] = None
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
class MapLiteral:
    entries: List[Tuple[Any, Any]]
    line: int


@dataclass
class MemberExpr:
    target: Any
    name: str
    line: int


@dataclass
class MethodCallExpr:
    target: Any
    method: str
    args: List[Any]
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
