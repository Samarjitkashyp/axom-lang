"""Web transpiler for AXOM LANG v0.2 (generates HTML, CSS, and JS)."""

import html
import json
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Tuple
from axom.ast_nodes import (
    AssignStmt,
    BinaryOp,
    BoxNode,
    ButtonNode,
    CallExpr,
    ComponentCallNode,
    ComponentDecl,
    ExprStmt,
    ForInStmt,
    FuncDecl,
    HeadingNode,
    Identifier,
    IfStmt,
    ImageNode,
    IndexExpr,
    InputNode,
    LinkNode,
    ListLiteral,
    Literal,
    PageNode,
    ParagraphNode,
    PrintStmt,
    Program,
    ReturnStmt,
    RouteDecl,
    UIForInNode,
    UnaryOp,
    VarDecl,
    WhileStmt,
)


CSS_PROP_MAP = {
    "background": "background",
    "color": "color",
    "font": "font-family",
    "fontSize": "font-size",
    "padding": "padding",
    "margin": "margin",
    "radius": "border-radius",
    "border": "border",
    "width": "width",
    "maxWidth": "max-width",
    "align": "text-align",
    "shadow": "box-shadow",
    "gap": "gap",
    "display": "display",
}


class TranspileError(Exception):
    pass


@dataclass
class WebBundle:
    html: str
    css: str
    js: str


class WebTranspiler:
    def __init__(self):
        self._id_counter = 0
        self._css_rules: List[str] = []
        self._bindings: List[Tuple[str, str, Any]] = []  # (el_id, attr, expr)
        self._click_handlers: List[Tuple[str, List[Any]]] = []
        self._input_bindings: List[Tuple[str, str]] = []  # (el_id, var_name)
        self._loop_blocks: List[Tuple[str, UIForInNode]] = []
        self._components: Dict[str, ComponentDecl] = {}

    def _next_id(self, prefix: str = "axom-el") -> str:
        self._id_counter += 1
        return f"{prefix}-{self._id_counter}"

    def transpile(self, program: Program, dev_mode: bool = False) -> WebBundle:
        pages = [s for s in program.statements if isinstance(s, PageNode)]
        if not pages:
            raise TranspileError("No 'page' block found. Add `page Home { ... }` to build a website.")

        for s in program.statements:
            if isinstance(s, ComponentDecl):
                self._components[s.name] = s

        routes = [s for s in program.statements if isinstance(s, RouteDecl)]
        pages_by_name = {p.name: p for p in pages}
        for r in routes:
            if r.page_name not in pages_by_name:
                raise TranspileError(f"Route '{r.path}' points to undefined page '{r.page_name}'.")

        logic_stmts = [
            s for s in program.statements if not isinstance(s, (PageNode, ComponentDecl, RouteDecl))
        ]

        # Base CSS reset + clean defaults
        self._css_rules.append(
            "* { box-sizing: border-box; margin: 0; padding: 0; }\n"
            "body { font-family: system-ui, -apple-system, sans-serif; line-height: 1.6; padding: 32px; }\n"
            "button { cursor: pointer; font-size: 1rem; padding: 10px 20px; border: none; "
            "border-radius: 8px; background: #2563eb; color: #ffffff; transition: opacity 0.15s ease; }\n"
            "button:hover { opacity: 0.9; }\n"
            "input { font-size: 1rem; padding: 10px 14px; border: 1px solid #cbd5e1; border-radius: 8px; "
            "width: 100%; max-width: 360px; margin-bottom: 12px; display: block; }\n"
            "img { max-width: 100%; height: auto; border-radius: 8px; display: block; margin-bottom: 12px; }\n"
            "a { color: #2563eb; text-decoration: none; font-weight: 500; }\n"
            "a:hover { text-decoration: underline; }\n"
            "h1 { font-size: 2.25rem; margin-bottom: 12px; }\n"
            "p { font-size: 1.05rem; margin-bottom: 16px; }\n"
            ".axom-box { margin: 16px 0; }"
        )

        if routes:
            body_sections = []
            seen_pages = set()
            for idx, r in enumerate(routes):
                if r.page_name in seen_pages:
                    continue
                seen_pages.add(r.page_name)
                p = pages_by_name[r.page_name]
                sec_id = f"axom-page-{p.name}"
                if p.styles:
                    self._css_rules.append(self._build_css_rule(f"#{sec_id}", p.styles))
                inner = "\n".join(self._render_ui_node(node, indent=4) for node in p.body)
                disp = "block" if idx == 0 else "none"
                body_sections.append(f'  <section id="{sec_id}" class="axom-page" style="display:{disp};">\n{inner}\n  </section>')
            body_html = "\n".join(body_sections)
            page_title = html.escape(pages_by_name[routes[0].page_name].title or routes[0].page_name)
        else:
            page = pages[0]
            if page.styles:
                self._css_rules.append(self._build_css_rule("body", page.styles))
            body_html = "\n".join(self._render_ui_node(node, indent=2) for node in page.body)
            page_title = html.escape(page.title or page.name)
        html_output = (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="UTF-8" />\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
            f"  <title>{page_title}</title>\n"
            '  <link rel="stylesheet" href="style.css" />\n'
            "</head>\n"
            "<body>\n"
            f"{body_html}\n"
            '  <script src="app.js"></script>\n'
            "</body>\n"
            "</html>\n"
        )

        js_lines = ["// Generated by AXOM LANG"]
        for stmt in logic_stmts:
            js_lines.append(self._emit_js_stmt(stmt, indent=0))

        # Reactive DOM bindings & UI loops
        js_lines.append("\nfunction _axomRender() {")
        declared_el_vars = set()
        for el_id, attr, expr in self._bindings:
            js_expr = self._emit_js_expr(expr)
            var = f"_el_{el_id.replace('-', '_')}"
            if var not in declared_el_vars:
                js_lines.append(f'  const {var} = document.getElementById("{el_id}");')
                declared_el_vars.add(var)
            js_lines.append(f"  if ({var}) {var}.{attr} = {js_expr};")

        for el_id, var_name in self._input_bindings:
            var = f"_inp_{el_id.replace('-', '_')}"
            js_lines.append(f'  const {var} = document.getElementById("{el_id}");')
            js_lines.append(f"  if ({var} && {var}.value !== String({var_name})) {var}.value = {var_name};")

        for loop_id, loop_node in self._loop_blocks:
            js_lines.append(self._emit_loop_render_js(loop_id, loop_node))
        js_lines.append("}")

        for el_id, var_name in self._input_bindings:
            js_lines.append(
                f'document.getElementById("{el_id}")?.addEventListener("input", (e) => {{ '
                f"{var_name} = e.target.value; _axomRender(); }});"
            )

        for el_id, stmts in self._click_handlers:
            fn_name = f"_onClick_{el_id.replace('-', '_')}"
            js_lines.append(f"\nfunction {fn_name}() {{")
            for s in stmts:
                js_lines.append(self._emit_js_stmt(s, indent=2))
            js_lines.append("  _axomRender();")
            js_lines.append("}")
            js_lines.append(
                f'document.getElementById("{el_id}")?.addEventListener("click", {fn_name});'
            )

        js_lines.append("\n_axomRender();")

        if routes:
            route_map = {
                r.path: {
                    "id": f"axom-page-{r.page_name}",
                    "title": pages_by_name[r.page_name].title or r.page_name,
                }
                for r in routes
            }
            default_path = routes[0].path
            js_lines.append(f"\nconst _axomRoutes = {json.dumps(route_map)};")
            js_lines.append(
                f"function _axomNavigate(path, push = true) {{\n"
                f"  const target = _axomRoutes[path] || _axomRoutes[{json.dumps(default_path)}];\n"
                f"  document.querySelectorAll('.axom-page').forEach((el) => {{ el.style.display = 'none'; }});\n"
                f"  const active = document.getElementById(target.id);\n"
                f"  if (active) active.style.display = 'block';\n"
                f"  document.title = target.title;\n"
                f"  if (push && location.pathname !== path) history.pushState({{}}, '', path);\n"
                f"}}\n"
                f"document.addEventListener('click', (e) => {{\n"
                f"  const a = e.target.closest('a');\n"
                f"  if (!a) return;\n"
                f"  const href = a.getAttribute('href');\n"
                f"  if (href && _axomRoutes[href]) {{\n"
                f"    e.preventDefault();\n"
                f"    _axomNavigate(href, true);\n"
                f"  }}\n"
                f"}});\n"
                f"window.addEventListener('popstate', () => _axomNavigate(location.pathname, false));\n"
                f"_axomNavigate(location.pathname, false);"
            )

        if dev_mode:
            js_lines.append(
                "\n// AXOM Dev Live Reload\n"
                "let _axomBuildVer = null;\n"
                "setInterval(async () => {\n"
                "  try {\n"
                '    const res = await fetch("/_axom_version");\n'
                "    const ver = await res.text();\n"
                "    if (_axomBuildVer !== null && _axomBuildVer !== ver) location.reload();\n"
                "    _axomBuildVer = ver;\n"
                "  } catch (_) {}\n"
                "}, 800);"
            )

        return WebBundle(
            html=html_output,
            css="\n\n".join(self._css_rules) + "\n",
            js="\n".join(js_lines) + "\n",
        )

    def _render_ui_node(self, node: Any, indent: int = 2) -> str:
        pad = " " * indent

        if isinstance(node, ComponentCallNode):
            if node.name not in self._components:
                raise TranspileError(f"Undefined component '{node.name}'.")
            comp = self._components[node.name]
            if len(node.args) != len(comp.params):
                raise TranspileError(
                    f"Component '{comp.name}' expects {len(comp.params)} argument(s), got {len(node.args)}."
                )
            env_map = dict(zip(comp.params, node.args))
            expanded = [self._substitute_ui(child, env_map) for child in comp.body]
            return "\n".join(self._render_ui_node(c, indent) for c in expanded)

        if isinstance(node, HeadingNode):
            el_id = self._next_id("heading")
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            return f'{pad}<h1 id="{el_id}">{html.escape(self._static_preview(node.text))}</h1>'

        if isinstance(node, ParagraphNode):
            el_id = self._next_id("para")
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            return f'{pad}<p id="{el_id}">{html.escape(self._static_preview(node.text))}</p>'

        if isinstance(node, ButtonNode):
            el_id = self._next_id("btn")
            self._bindings.append((el_id, "textContent", node.label))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            if node.on_click:
                self._click_handlers.append((el_id, node.on_click))
            return f'{pad}<button id="{el_id}" type="button">{html.escape(self._static_preview(node.label))}</button>'

        if isinstance(node, InputNode):
            el_id = self._next_id("input")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            if node.bind_var:
                self._input_bindings.append((el_id, node.bind_var))
            placeholder = html.escape(self._static_preview(node.placeholder))
            return f'{pad}<input id="{el_id}" type="text" placeholder="{placeholder}" />'

        if isinstance(node, ImageNode):
            el_id = self._next_id("img")
            self._bindings.append((el_id, "src", node.src))
            if node.alt is not None:
                self._bindings.append((el_id, "alt", node.alt))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            return f'{pad}<img id="{el_id}" src="{html.escape(self._static_preview(node.src))}" alt="" />'

        if isinstance(node, LinkNode):
            el_id = self._next_id("link")
            self._bindings.append((el_id, "textContent", node.label))
            self._bindings.append((el_id, "href", node.href))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            return f'{pad}<a id="{el_id}" href="#">{html.escape(self._static_preview(node.label))}</a>'

        if isinstance(node, BoxNode):
            el_id = self._next_id("box")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            inner = "\n".join(self._render_ui_node(c, indent + 2) for c in node.children)
            return f'{pad}<div id="{el_id}" class="axom-box">\n{inner}\n{pad}</div>'

        if isinstance(node, UIForInNode):
            loop_id = self._next_id("loop")
            self._loop_blocks.append((loop_id, node))
            return f'{pad}<div id="{loop_id}" class="axom-loop"></div>'

        raise TranspileError(f"Unsupported UI node: {type(node).__name__}")

    def _emit_loop_render_js(self, loop_id: str, node: UIForInNode) -> str:
        c_var = f"_loop_{loop_id.replace('-', '_')}"
        lines = [
            f'  const {c_var} = document.getElementById("{loop_id}");',
            f"  if ({c_var}) {{",
            f'    {c_var}.innerHTML = "";',
            f"    for (const {node.var_name} of {self._emit_js_expr(node.iterable)}) {{",
        ]
        for idx, child in enumerate(node.body):
            lines.extend(self._emit_loop_child_js(child, c_var, f"_item_{idx}"))
        lines.append("    }")
        lines.append("  }")
        return "\n".join(lines)

    def _emit_loop_child_js(self, child: Any, parent_var: str, var_name: str) -> List[str]:
        if isinstance(child, HeadingNode):
            return [
                f'      const {var_name} = document.createElement("h1");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, ParagraphNode):
            return [
                f'      const {var_name} = document.createElement("p");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, LinkNode):
            return [
                f'      const {var_name} = document.createElement("a");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.label)};",
                f"      {var_name}.href = {self._emit_js_expr(child.href)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, BoxNode):
            out = [
                f'      const {var_name} = document.createElement("div");',
                f'      {var_name}.className = "axom-box";',
            ]
            for i, sub in enumerate(child.children):
                out.extend(self._emit_loop_child_js(sub, var_name, f"{var_name}_{i}"))
            out.append(f"      {parent_var}.appendChild({var_name});")
            return out
        raise TranspileError(f"Unsupported element inside 'har ... mein' UI loop: {type(child).__name__}")

    def _substitute_ui(self, node: Any, env: Dict[str, Any]) -> Any:
        if isinstance(node, HeadingNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, ParagraphNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, ButtonNode):
            return replace(node, label=self._substitute_expr(node.label, env))
        if isinstance(node, ImageNode):
            return replace(
                node,
                src=self._substitute_expr(node.src, env),
                alt=self._substitute_expr(node.alt, env) if node.alt is not None else None,
            )
        if isinstance(node, LinkNode):
            return replace(
                node,
                label=self._substitute_expr(node.label, env),
                href=self._substitute_expr(node.href, env),
            )
        if isinstance(node, BoxNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        return node

    def _substitute_expr(self, expr: Any, env: Dict[str, Any]) -> Any:
        if isinstance(expr, Identifier) and expr.name in env:
            return env[expr.name]
        if isinstance(expr, BinaryOp):
            return replace(
                expr,
                left=self._substitute_expr(expr.left, env),
                right=self._substitute_expr(expr.right, env),
            )
        if isinstance(expr, UnaryOp):
            return replace(expr, operand=self._substitute_expr(expr.operand, env))
        if isinstance(expr, IndexExpr):
            return replace(
                expr,
                target=self._substitute_expr(expr.target, env),
                index=self._substitute_expr(expr.index, env),
            )
        return expr

    def _static_preview(self, expr: Any) -> str:
        if isinstance(expr, Literal) and isinstance(expr.value, str):
            return expr.value
        return ""

    def _build_css_rule(self, selector: str, styles: List[Tuple[str, Any]]) -> str:
        lines = [f"{selector} {{"]
        for key, val_expr in styles:
            css_prop = CSS_PROP_MAP.get(key, key)
            val = val_expr.value if isinstance(val_expr, Literal) else str(val_expr)
            lines.append(f"  {css_prop}: {val};")
        lines.append("}")
        return "\n".join(lines)

    def _emit_js_stmt(self, stmt: Any, indent: int = 0) -> str:
        pad = " " * indent
        if isinstance(stmt, VarDecl):
            return f"{pad}let {stmt.name} = {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, AssignStmt):
            return f"{pad}{stmt.name} = {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, PrintStmt):
            return f"{pad}console.log({self._emit_js_expr(stmt.expr)});"
        if isinstance(stmt, ReturnStmt):
            if stmt.value is None:
                return f"{pad}return;"
            return f"{pad}return {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, FuncDecl):
            params = ", ".join(stmt.params)
            body = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.body)
            return f"{pad}function {stmt.name}({params}) {{\n{body}\n{pad}}}"
        if isinstance(stmt, IfStmt):
            cond = self._emit_js_expr(stmt.condition)
            then_s = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.then_body)
            out = f"{pad}if ({cond}) {{\n{then_s}\n{pad}}}"
            if stmt.else_body:
                else_s = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.else_body)
                out += f" else {{\n{else_s}\n{pad}}}"
            return out
        if isinstance(stmt, WhileStmt):
            cond = self._emit_js_expr(stmt.condition)
            body = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.body)
            return f"{pad}while ({cond}) {{\n{body}\n{pad}}}"
        if isinstance(stmt, ForInStmt):
            it = self._emit_js_expr(stmt.iterable)
            body = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.body)
            return f"{pad}for (const {stmt.var_name} of {it}) {{\n{body}\n{pad}}}"
        if isinstance(stmt, ExprStmt):
            return f"{pad}{self._emit_js_expr(stmt.expr)};"
        raise TranspileError(f"Unsupported JS statement: {type(stmt).__name__}")

    def _emit_js_expr(self, expr: Any) -> str:
        if isinstance(expr, Literal):
            if expr.value is None:
                return "null"
            if isinstance(expr.value, bool):
                return "true" if expr.value else "false"
            return json.dumps(expr.value)
        if isinstance(expr, ListLiteral):
            elems = ", ".join(self._emit_js_expr(e) for e in expr.elements)
            return f"[{elems}]"
        if isinstance(expr, IndexExpr):
            return f"{self._emit_js_expr(expr.target)}[{self._emit_js_expr(expr.index)}]"
        if isinstance(expr, Identifier):
            return expr.name
        if isinstance(expr, UnaryOp):
            op = "!" if expr.op == "not" else expr.op
            return f"({op}{self._emit_js_expr(expr.operand)})"
        if isinstance(expr, BinaryOp):
            op_map = {"and": "&&", "or": "||", "==": "===", "!=": "!=="}
            op = op_map.get(expr.op, expr.op)
            return f"({self._emit_js_expr(expr.left)} {op} {self._emit_js_expr(expr.right)})"
        if isinstance(expr, CallExpr):
            args = ", ".join(self._emit_js_expr(a) for a in expr.args)
            return f"{expr.callee}({args})"
        raise TranspileError(f"Unsupported JS expression: {type(expr).__name__}")
