"""Web transpiler for AXOM LANG v0.2 (generates HTML, CSS, and JS)."""

import html
import json
import re
from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Tuple
from axom.frontend import (
    BASE_CSS,
    CSS_PROP_MAP,
    RUNTIME_JS_HELPERS,
    build_css_rule,
    build_seo_head_and_files,
    build_sourcemap,
    content_hash,
    minify_css,
    minify_html,
    minify_js,
    minify_js_with_map,
    purge_unused_css,
    to_css_prop as _to_css_prop,
)
from axom.interpreter import BUILTIN_ALIASES, METHOD_ALIASES
from axom.ast_nodes import (
    AccordionNode,
    AnimateDecl,
    AssignStmt,
    AvatarNode,
    BadgeNode,
    BinaryOp,
    BoxNode,
    ButtonNode,
    CallExpr,
    CameraNode,
    CanvasNode,
    CheckboxNode,
    ClassDecl,
    CodeBoxNode,
    ComponentCallNode,
    ComponentDecl,
    CountdownNode,
    CounterNode,
    DropZoneNode,
    ExprStmt,
    FetchStmt,
    ForInStmt,
    FormNode,
    FuncDecl,
    GoogleFontDecl,
    GridNode,
    HeadingNode,
    Identifier,
    IfStmt,
    ImageNode,
    IndexAssignStmt,
    IndexExpr,
    InputNode,
    JsImportDecl,
    LabelNode,
    LinkNode,
    ListItemNode,
    ListLiteral,
    ListNode,
    Literal,
    MapLiteral,
    MediaNode,
    MemberAssignStmt,
    MemberExpr,
    MenuBoxNode,
    MethodCallExpr,
    ModalNode,
    NewExpr,
    PageNode,
    ParagraphNode,
    PrintStmt,
    Program,
    ProgressNode,
    QrNode,
    RadioNode,
    ReturnStmt,
    RouteDecl,
    SelectNode,
    SemanticBoxNode,
    ShortcutStmt,
    SignatureNode,
    SkeletonNode,
    SliderNode,
    SlotNode,
    StarRatingNode,
    StyleDecl,
    SvgNode,
    TabBoxNode,
    TableCellNode,
    TableNode,
    TableRowNode,
    TextStyleNode,
    TextareaNode,
    TimerStmt,
    TokensDecl,
    TryCatchStmt,
    UIForInNode,
    UIIfNode,
    UnaryOp,
    VarDecl,
    VoidTagNode,
    WhileStmt,
)


class TranspileError(Exception):
    pass


@dataclass
class WebBundle:
    html: str
    css: str
    js: str
    sitemap_xml: str = ""
    robots_txt: str = ""
    css_filename: str = "style.css"
    js_filename: str = "app.js"
    sourcemap_json: str = ""
    chunks: Dict[str, str] = field(default_factory=dict)


class WebTranspiler:
    def __init__(self):
        self._reset()

    def _reset(self) -> None:
        self._id_counter = 0
        self._css_rules: List[str] = []
        self._bindings: List[Tuple[str, str, Any]] = []  # (el_id, attr, expr)
        self._click_handlers: List[Tuple[str, List[Any]]] = []
        self._submit_handlers: List[Tuple[str, List[Any]]] = []
        self._change_handlers: List[Tuple[str, List[Any]]] = []
        self._keypress_handlers: List[Tuple[str, List[Any]]] = []
        self._input_bindings: List[Tuple[str, str, bool]] = []  # (el_id, var_name, sync_value)
        self._select_bindings: List[Tuple[str, str, Any]] = []  # (el_id, var_name, options_expr)
        self._checkbox_bindings: List[Tuple[str, str]] = []  # (el_id, var_name)
        self._radio_bindings: List[Tuple[str, str, Any]] = []  # (el_id, var_name, value_expr)
        self._loop_blocks: List[Tuple[str, UIForInNode]] = []
        self._if_blocks: List[Tuple[str, UIIfNode]] = []
        self._modal_bindings: List[Tuple[str, Any]] = []
        self._validations: List[Tuple[str, str, bool, Optional[int], Optional[str]]] = []
        self._slider_bindings: List[Tuple[str, Any]] = []
        self._qr_bindings: List[Tuple[str, Any, Any]] = []
        self._star_bindings: List[Tuple[str, str]] = []
        self._draft_bindings: List[Tuple[str, str]] = []
        self._extra_js_events: List[str] = []
        self._named_styles: Dict[str, StyleDecl] = {}
        self._animations: Dict[str, AnimateDecl] = {}
        self._tokens: List[Tuple[str, Any]] = []
        self._google_fonts: List[str] = []
        self._js_imports: List[str] = []
        self._components: Dict[str, ComponentDecl] = {}
        self._comp_instance_counter = 0
        self._scoped_comp_css_done: set = set()
        self._ssr_enabled: bool = False
        self._ssr_env: Dict[str, Any] = {}

    def _next_id(self, prefix: str = "axom-el") -> str:
        self._id_counter += 1
        return f"{prefix}-{self._id_counter}"

    def transpile(
        self,
        program: Program,
        dev_mode: bool = False,
        single_file: bool = False,
        minify: bool = False,
        hash_assets: bool = False,
        ssr: bool = False,
        sourcemap: bool = False,
        split_routes: bool = False,
    ) -> WebBundle:
        pages = [s for s in program.statements if isinstance(s, PageNode)]
        self._reset()
        if single_file and split_routes:
            raise TranspileError("Cannot combine --single-file and --split (chunks require separate .js files).")

        if not pages:
            raise TranspileError("No 'page' block found. Add `page Home { ... }` to build a website.")

        for s in program.statements:
            if isinstance(s, ComponentDecl):
                self._components[s.name] = s
            elif isinstance(s, StyleDecl):
                self._named_styles[s.name] = s
            elif isinstance(s, AnimateDecl):
                self._animations[s.name] = s
            elif isinstance(s, TokensDecl):
                self._tokens.extend(s.tokens)
            elif isinstance(s, GoogleFontDecl):
                if s.family not in self._google_fonts:
                    self._google_fonts.append(s.family)
            elif isinstance(s, JsImportDecl):
                if s.path not in self._js_imports:
                    self._js_imports.append(s.path)

        routes = [s for s in program.statements if isinstance(s, RouteDecl)]
        pages_by_name = {p.name: p for p in pages}
        seen_route_paths = set()
        for r in routes:
            if r.page_name not in pages_by_name:
                raise TranspileError(f"Route '{r.path}' points to undefined page '{r.page_name}'.")
            if r.path in seen_route_paths:
                raise TranspileError(f"Duplicate route path '{r.path}' declared.")
            seen_route_paths.add(r.path)

        logic_stmts = [
            s
            for s in program.statements
            if not isinstance(
                s,
                (PageNode, ComponentDecl, RouteDecl, StyleDecl, AnimateDecl, TokensDecl, GoogleFontDecl, JsImportDecl),
            )
        ]

        self._ssr_enabled = bool(ssr)
        self._ssr_env = {}
        if self._ssr_enabled:
            for s in logic_stmts:
                if isinstance(s, VarDecl):
                    self._ssr_env[s.name] = self._eval_ssr_expr(s.value)

        # Base CSS reset + clean defaults
        self._css_rules.append(BASE_CSS)

        if self._tokens:
            token_lines = [":root {"]
            for t_name, t_expr in self._tokens:
                t_val = t_expr.value if isinstance(t_expr, Literal) else str(t_expr)
                token_lines.append(f"  --{t_name}: {t_val};")
            token_lines.append("}")
            self._css_rules.append("\n".join(token_lines))

        for anim_name, anim_decl in self._animations.items():
            step_blocks = []
            for step_label, props in anim_decl.steps:
                step_blocks.append(self._build_css_rule(f"  {step_label}", props).replace("\n", "\n  "))
            self._css_rules.append(f"@keyframes {anim_name} {{\n" + "\n".join(step_blocks) + "\n}")

        for style_name, style_decl in self._named_styles.items():
            sel = f".axom-style-{style_name}"
            if style_decl.styles:
                self._css_rules.append(self._build_css_rule(sel, style_decl.styles))
            for pseudo, p_styles in (
                ("hover", style_decl.hover_styles),
                ("focus", getattr(style_decl, "focus_styles", [])),
                ("active", getattr(style_decl, "active_styles", [])),
                ("disabled", getattr(style_decl, "disabled_styles", [])),
            ):
                if p_styles:
                    self._css_rules.append(self._build_css_rule(f"{sel}:{pseudo}", p_styles))
            for media_query, attr_name in (
                ("(prefers-color-scheme: dark)", "dark_styles"),
                ("(max-width: 1024px)", "tablet_styles"),
                ("(min-width: 1025px)", "desktop_styles"),
                ("(max-width: 768px)", "mobile_styles"),
            ):
                m_styles = getattr(style_decl, attr_name, [])
                if m_styles:
                    inner_rule = self._build_css_rule(sel, m_styles)
                    self._css_rules.append(f"@media {media_query} {{\n{inner_rule}\n}}")
                    if attr_name == "dark_styles":
                        self._css_rules.append(self._build_css_rule(f"body.axom-dark {sel}", m_styles))
            self._emit_extra_css(sel, getattr(style_decl, "extra_css", []))

        chunks: Dict[str, str] = {}
        split_page_handlers: Dict[str, List[str]] = {}
        split_el_to_page: Dict[str, str] = {}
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
                before_clicks = len(self._click_handlers)
                inner = "\n".join(self._render_ui_node(node, indent=4) for node in p.body)
                disp = "block" if idx == 0 else "none"
                if split_routes and idx > 0:
                    body_sections.append(f'  <section id="{sec_id}" class="axom-page" style="display:{disp};"></section>')
                    for el_id, _ in self._click_handlers[before_clicks:]:
                        split_el_to_page[el_id] = sec_id
                    split_page_handlers[sec_id] = [
                        f"// Lazy route chunk for {p.name}",
                        f"window.__AXOM_MOUNT_PAGE({json.dumps(sec_id)}, {json.dumps(inner)});",
                    ]
                else:
                    body_sections.append(f'  <section id="{sec_id}" class="axom-page" style="display:{disp};">\n{inner}\n  </section>')
            body_html = "\n".join(body_sections)
            head_page = pages_by_name[routes[0].page_name]
            page_title = html.escape(head_page.title or routes[0].page_name)
        else:
            page = pages[0]
            if page.styles:
                self._css_rules.append(self._build_css_rule("body", page.styles))
            body_html = "\n".join(self._render_ui_node(node, indent=2) for node in page.body)
            head_page = page
            page_title = html.escape(page.title or page.name)

        head_extra_lines = []
        for meta_name, meta_content in getattr(head_page, "meta", []):
            head_extra_lines.append(
                f'  <meta name="{html.escape(meta_name)}" content="{html.escape(meta_content)}" />'
            )
        if getattr(head_page, "favicon", None):
            head_extra_lines.append(f'  <link rel="icon" href="{html.escape(head_page.favicon)}" />')
        for font_fam in self._google_fonts:
            fam_q = html.escape(font_fam.strip().replace(" ", "+"))
            head_extra_lines.append(
                f'  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam_q}:wght@400;500;600;700&display=swap" />'
            )

        seo_lines, html_lang, sitemap_xml, robots_txt = build_seo_head_and_files(head_page, page_title, routes)
        head_extra_lines.extend(seo_lines)
        head_extra_html = ("\n" + "\n".join(head_extra_lines)) if head_extra_lines else ""

        js_lines = list(RUNTIME_JS_HELPERS)
        js_line_map: Dict[int, int] = {}
        cur_js_line = sum(len(x.splitlines()) or 1 for x in js_lines)
        for stmt in logic_stmts:
            emitted = self._emit_js_stmt(stmt, indent=0)
            src_ln = getattr(stmt, "line", 0) or 1
            emitted_lines = emitted.splitlines() or [""]
            for offset in range(len(emitted_lines)):
                js_line_map[cur_js_line + offset] = src_ln
            cur_js_line += len(emitted_lines)
            js_lines.append(emitted)

        # Reactive DOM bindings & UI loops (fine-grained dirty-check cache)
        js_lines.append("\nconst _axomPrev = {};")
        js_lines.append("function _axomRender() {")
        declared_el_vars = set()
        for el_id, attr, expr in self._bindings:
            js_expr = self._emit_js_expr(expr)
            var = f"_el_{self._safe_js_ident(el_id)}"
            cache_key = json.dumps(f"{el_id}:{attr}")
            if var not in declared_el_vars:
                js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
                declared_el_vars.add(var)
            js_lines.append(
                f"  if ({var} && _axomPrev[{cache_key}] !== ({js_expr})) {{ "
                f"{var}.{attr} = {js_expr}; _axomPrev[{cache_key}] = {var}.{attr}; }}"
            )

        for el_id, var_name, sync_value in self._input_bindings:
            if not sync_value:
                continue
            var = f"_inp_{self._safe_js_ident(el_id)}"
            js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
            js_lines.append(f"  if ({var} && {var}.value !== String({var_name})) {var}.value = {var_name};")

        for el_id, var_name, options_expr in self._select_bindings:
            var = f"_sel_{self._safe_js_ident(el_id)}"
            opts_js = self._emit_js_expr(options_expr)
            js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
            js_lines.append(f"  if ({var}) {{")
            js_lines.append(f"    const _opts = {opts_js};")
            js_lines.append(f"    const _sig = JSON.stringify(_opts);")
            js_lines.append(f"    if ({var}.dataset.axomOpts !== _sig) {{")
            js_lines.append(f"      {var}.dataset.axomOpts = _sig;")
            js_lines.append(f'      {var}.innerHTML = "";')
            js_lines.append(f"      for (const _opt of _opts) {{")
            js_lines.append(f'        const _o = document.createElement("option");')
            js_lines.append(f"        _o.value = String(_opt);")
            js_lines.append(f"        _o.textContent = String(_opt);")
            js_lines.append(f"        {var}.appendChild(_o);")
            js_lines.append(f"      }}")
            js_lines.append(f"    }}")
            js_lines.append(f"    if ({var}.value !== String({var_name})) {var}.value = String({var_name});")
            js_lines.append(f"  }}")

        for el_id, var_name in self._checkbox_bindings:
            var = f"_chk_{self._safe_js_ident(el_id)}"
            js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
            js_lines.append(f"  if ({var}) {var}.checked = Boolean({var_name});")

        for el_id, var_name, value_expr in self._radio_bindings:
            var = f"_rad_{self._safe_js_ident(el_id)}"
            val_js = self._emit_js_expr(value_expr)
            js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
            js_lines.append(f"  if ({var}) {var}.checked = ({var_name} === {val_js});")

        for loop_id, loop_node in self._loop_blocks:
            js_lines.append(self._emit_loop_render_js(loop_id, loop_node))

        for if_id, if_node in self._if_blocks:
            cond_js = self._emit_js_expr(if_node.condition)
            c_var = f"_if_{self._safe_js_ident(if_id)}"
            then_var = f"{c_var}_then"
            js_lines.append(f"  const {c_var} = Boolean({cond_js});")
            js_lines.append(f"  const {then_var} = document.getElementById({json.dumps(f'{if_id}-then')});")
            js_lines.append(f"  if ({then_var}) {then_var}.style.display = {c_var} ? 'block' : 'none';")
            if if_node.else_body is not None:
                else_var = f"{c_var}_else"
                js_lines.append(f"  const {else_var} = document.getElementById({json.dumps(f'{if_id}-else')});")
                js_lines.append(f"  if ({else_var}) {else_var}.style.display = {c_var} ? 'none' : 'block';")

        for modal_id, open_expr in self._modal_bindings:
            m_var = f"_modal_{self._safe_js_ident(modal_id)}"
            open_js = self._emit_js_expr(open_expr)
            js_lines.append(f"  const {m_var} = document.getElementById({json.dumps(modal_id)});")
            js_lines.append(f"  if ({m_var}) {{ if ({open_js}) {{ if (!{m_var}.open) {m_var}.showModal(); }} else {{ if ({m_var}.open) {m_var}.close(); }} }}")
        for v_id, v_var, v_req, v_min, v_msg in self._validations:
            err_var = f"_err_{self._safe_js_ident(v_id)}"
            js_lines.append(f"  const {err_var} = document.getElementById({json.dumps(f'{v_id}-err')});")
            js_lines.append(f"  if ({err_var}) {{")
            js_lines.append(f"    const _val = String({v_var} ?? '').trim();")
            conds = []
            if v_req:
                conds.append("!_val")
            if v_min is not None:
                conds.append(f"_val.length < {v_min}")
            cond_js = " || ".join(conds) if conds else "false"
            msg_js = json.dumps(v_msg or "Kripya sahi jaankari likhein")
            js_lines.append(f"    {err_var}.textContent = ({cond_js}) ? {msg_js} : '';")
            js_lines.append("  }")
        for el_id, qr_expr, qr_size in self._qr_bindings:
            var = f"_qr_{self._safe_js_ident(el_id)}"
            data_js = self._emit_js_expr(qr_expr)
            size_js = self._emit_js_expr(qr_size) if not isinstance(qr_size, str) else json.dumps(qr_size)
            js_lines.append(f"  const {var} = document.getElementById({json.dumps(el_id)});")
            js_lines.append(f"  if ({var}) {var}.innerHTML = _axomQrSvg({data_js}, {size_js});")
        for st_id, st_var in self._star_bindings:
            js_lines.append(
                f"  document.querySelectorAll('#{st_id} .axom-star').forEach((b) => "
                f"b.classList.toggle('active', Number(b.dataset.val) <= Number({st_var} || 0)));"
            )
        js_lines.append("}")

        if self._validations:
            js_lines.append("function _axomValidateForm(formEl) {")
            js_lines.append("  _axomRender();")
            js_lines.append("  return !Array.from(formEl.querySelectorAll('.axom-err')).some((el) => el.textContent.length > 0);")
            js_lines.append("}")

        if self._slider_bindings:
            js_lines.append("const _axomSliderIdx = {};")
            for sl_id, imgs_expr in self._slider_bindings:
                imgs_js = self._emit_js_expr(imgs_expr)
                js_lines.append(
                    f"function _axomSlide(id, step) {{\n"
                    f"  const imgs = {imgs_js};\n"
                    f"  if (!imgs || !imgs.length) return;\n"
                    f"  _axomSliderIdx[id] = ((_axomSliderIdx[id] || 0) + step + imgs.length) % imgs.length;\n"
                    f"  const el = document.getElementById(id + '-img');\n"
                    f"  if (el) el.src = imgs[_axomSliderIdx[id]];\n"
                    f"}}\n"
                    f"_axomSlide({json.dumps(sl_id)}, 0);"
                )

        js_lines.append("\nfunction _axomBindEvents() {")
        for el_id, var_name, _ in self._input_bindings:
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; "
                f"_b.addEventListener(\"input\", (e) => {{ {var_name} = e.target.value; _axomRender(); }}); }} }}"
            )
        for d_id, d_var in self._draft_bindings:
            js_lines.append(
                f"  {{ const _di = document.getElementById({json.dumps(d_id)}); "
                f"if (_di && !_di.dataset.axomDraftBound) {{ _di.dataset.axomDraftBound = '1'; "
                f"try {{ const _saved = localStorage.getItem({json.dumps('axom_draft_' + d_var)}); "
                f"if (_saved !== null) {{ {d_var} = _saved; _di.value = _saved; }} }} catch (_) {{}} "
                f"_di.addEventListener('input', (e) => {{ try {{ localStorage.setItem({json.dumps('axom_draft_' + d_var)}, e.target.value); }} catch (_) {{}} }}); }} }}"
            )

        for el_id, var_name, _ in self._select_bindings:
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; "
                f"_b.addEventListener(\"change\", (e) => {{ {var_name} = e.target.value; _axomRender(); }}); }} }}"
            )

        for el_id, var_name in self._checkbox_bindings:
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; "
                f"_b.addEventListener(\"change\", (e) => {{ {var_name} = e.target.checked; _axomRender(); }}); }} }}"
            )

        for el_id, var_name, value_expr in self._radio_bindings:
            val_js = self._emit_js_expr(value_expr)
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; "
                f"_b.addEventListener(\"change\", (e) => {{ if (e.target.checked) {{ {var_name} = {val_js}; _axomRender(); }} }}); }} }}"
            )

        for ev_line in self._extra_js_events:
            js_lines.append("  " + ev_line)

        for el_id, stmts in self._submit_handlers:
            fn_name = f"_onSubmit_{self._safe_js_ident(el_id)}"
            js_lines.append(f"  function {fn_name}(e) {{")
            js_lines.append("    e.preventDefault();")
            if self._validations:
                js_lines.append("    if (typeof _axomValidateForm === 'function' && !_axomValidateForm(e.target)) return;")
            for s in stmts:
                js_lines.append(self._emit_js_stmt(s, indent=4))
            js_lines.append("    _axomRender();")
            js_lines.append("  }")
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; _b.addEventListener(\"submit\", {fn_name}); }} }}"
            )

        for el_id, stmts in self._change_handlers:
            fn_name = f"_onChange_{self._safe_js_ident(el_id)}"
            js_lines.append(f"  function {fn_name}() {{")
            for s in stmts:
                js_lines.append(self._emit_js_stmt(s, indent=4))
            js_lines.append("    _axomRender();")
            js_lines.append("  }")
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; _b.addEventListener(\"change\", {fn_name}); }} }}"
            )

        for el_id, stmts in self._keypress_handlers:
            fn_name = f"_onKeyPress_{self._safe_js_ident(el_id)}"
            js_lines.append(f"  function {fn_name}(e) {{")
            for s in stmts:
                js_lines.append(self._emit_js_stmt(s, indent=4))
            js_lines.append("    _axomRender();")
            js_lines.append("  }")
            js_lines.append(
                f"  {{ const _b = document.getElementById({json.dumps(el_id)}); "
                f"if (_b && !_b.dataset.axomBound) {{ _b.dataset.axomBound = '1'; _b.addEventListener(\"keypress\", {fn_name}); }} }}"
            )
        js_lines.append("}")

        for el_id, stmts in self._click_handlers:
            fn_name = f"_onClick_{self._safe_js_ident(el_id)}"
            fn_lines = [f"function {fn_name}() {{"]
            for s in stmts:
                fn_lines.append(self._emit_js_stmt(s, indent=2))
            fn_lines.append("  _axomRender();")
            fn_lines.append("}")
            fn_lines.append(
                f"document.getElementById({json.dumps(el_id)})?.addEventListener(\"click\", {fn_name});"
            )
            if el_id in split_el_to_page:
                split_page_handlers[split_el_to_page[el_id]].extend(fn_lines)
            else:
                js_lines.append("\n" + "\n".join(fn_lines))

        js_lines.append("\n_axomBindEvents();\n_axomRender();")
        js_lines.append(
            "function _axomRunCounter(el) {\n"
            "  if (el.dataset.axomCounted) return;\n"
            "  el.dataset.axomCounted = '1';\n"
            "  const target = Number(el.dataset.target || 0);\n"
            "  const durMs = Math.max(100, (parseFloat(el.dataset.duration || '1.5') || 1.5) * 1000);\n"
            "  const start = performance.now();\n"
            "  const step = (now) => {\n"
            "    const p = Math.min(1, (now - start) / durMs);\n"
            "    el.textContent = String(Math.round(target * p));\n"
            "    if (p < 1) requestAnimationFrame(step);\n"
            "  };\n"
            "  requestAnimationFrame(step);\n"
            "}\n"
            "const _axomObs = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver((entries) => {\n"
            "  entries.forEach((en) => {\n"
            "    if (en.isIntersecting) {\n"
            "      if (en.target.hasAttribute('data-axom-reveal')) en.target.classList.add('axom-visible');\n"
            "      if (en.target.classList.contains('axom-counter')) _axomRunCounter(en.target);\n"
            "    }\n"
            "  });\n"
            "}, { threshold: 0.1 }) : null;\n"
            "function _axomMountWidgets(root = document) {\n"
            "  root.querySelectorAll('.axom-tab-btn').forEach((btn) => {\n"
            "    if (btn.dataset.axomWidgetBound) return; btn.dataset.axomWidgetBound = '1';\n"
            "    btn.addEventListener('click', () => {\n"
            "      const box = btn.closest('.axom-tabs'); if (!box) return;\n"
            "      const idx = btn.getAttribute('data-tab-idx');\n"
            "      box.querySelectorAll('.axom-tab-btn').forEach((b) => b.classList.toggle('active', b === btn));\n"
            "      box.querySelectorAll('.axom-tab-panel').forEach((p) => p.classList.toggle('active', p.getAttribute('data-tab-idx') === idx));\n"
            "    });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-menu-btn').forEach((btn) => {\n"
            "    if (btn.dataset.axomWidgetBound) return; btn.dataset.axomWidgetBound = '1';\n"
            "    btn.addEventListener('click', () => { const list = btn.parentElement?.querySelector('.axom-menu-list'); if (list) list.classList.toggle('open'); });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-copy-btn').forEach((btn) => {\n"
            "    if (btn.dataset.axomWidgetBound) return; btn.dataset.axomWidgetBound = '1';\n"
            "    btn.addEventListener('click', () => { const codeEl = btn.parentElement?.querySelector('code'); if (codeEl) { navigator.clipboard?.writeText(codeEl.textContent || ''); btn.textContent = 'Copied!'; setTimeout(() => { btn.textContent = 'Copy'; }, 1500); } });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-eye-btn').forEach((btn) => {\n"
            "    if (btn.dataset.axomWidgetBound) return; btn.dataset.axomWidgetBound = '1';\n"
            "    btn.addEventListener('click', () => { const inp = btn.parentElement?.querySelector('input'); if (inp) inp.type = inp.type === 'password' ? 'text' : 'password'; });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-countdown').forEach((el) => {\n"
            "    if (el.dataset.axomWidgetBound) return; el.dataset.axomWidgetBound = '1';\n"
            "    const targetMs = new Date(el.dataset.until || '').getTime();\n"
            "    const tick = () => {\n"
            "      const diff = targetMs - Date.now();\n"
            "      if (!Number.isFinite(targetMs) || diff <= 0) { el.textContent = 'Samay Samapt!'; return; }\n"
            "      const d = Math.floor(diff / 86400000), h = Math.floor((diff % 86400000) / 3600000), m = Math.floor((diff % 3600000) / 60000), s = Math.floor((diff % 60000) / 1000);\n"
            "      el.textContent = `${d}d ${String(h).padStart(2,'0')}h ${String(m).padStart(2,'0')}m ${String(s).padStart(2,'0')}s`;\n"
            "    };\n"
            "    tick(); setInterval(tick, 1000);\n"
            "  });\n"
            "  root.querySelectorAll('.axom-sign-wrap').forEach((wrap) => {\n"
            "    if (wrap.dataset.axomWidgetBound) return; wrap.dataset.axomWidgetBound = '1';\n"
            "    const cv = wrap.querySelector('.axom-sign-canvas'); const clr = wrap.querySelector('.axom-sign-clear'); if (!cv) return;\n"
            "    const ctx = cv.getContext('2d'); let draw = false;\n"
            "    const pos = (e) => { const r = cv.getBoundingClientRect(); const p = e.touches ? e.touches[0] : e; return { x: p.clientX - r.left, y: p.clientY - r.top }; };\n"
            "    const start = (e) => { draw = true; const p = pos(e); ctx.beginPath(); ctx.moveTo(p.x, p.y); };\n"
            "    const move = (e) => { if (!draw) return; const p = pos(e); ctx.lineWidth = 2; ctx.lineCap = 'round'; ctx.lineTo(p.x, p.y); ctx.stroke(); };\n"
            "    const end = () => { if (!draw) return; draw = false; wrap.dispatchEvent(new CustomEvent('axom-sign', { detail: cv.toDataURL('image/png') })); };\n"
            "    cv.addEventListener('mousedown', start); cv.addEventListener('mousemove', move); window.addEventListener('mouseup', end);\n"
            "    cv.addEventListener('touchstart', start); cv.addEventListener('touchmove', move); cv.addEventListener('touchend', end);\n"
            "    clr?.addEventListener('click', () => { ctx.clearRect(0, 0, cv.width, cv.height); wrap.dispatchEvent(new CustomEvent('axom-sign', { detail: '' })); });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-camera').forEach((cam) => {\n"
            "    if (cam.dataset.axomWidgetBound) return; cam.dataset.axomWidgetBound = '1';\n"
            "    const vid = cam.querySelector('video'), img = cam.querySelector('.axom-cam-preview');\n"
            "    const startBtn = cam.querySelector('.axom-cam-start'), snapBtn = cam.querySelector('.axom-cam-snap');\n"
            "    startBtn?.addEventListener('click', async () => { try { const stream = await navigator.mediaDevices.getUserMedia({ video: true }); if (vid) vid.srcObject = stream; } catch (_) { _axomToast('Camera access nahi mila', 'chetavni'); } });\n"
            "    snapBtn?.addEventListener('click', () => { if (!vid || !vid.videoWidth) return; const c = document.createElement('canvas'); c.width = vid.videoWidth; c.height = vid.videoHeight; c.getContext('2d').drawImage(vid, 0, 0); const url = c.toDataURL('image/png'); if (img) { img.src = url; img.style.display = 'block'; } cam.dispatchEvent(new CustomEvent('axom-snap', { detail: url })); });\n"
            "  });\n"
            "  root.querySelectorAll('.axom-dropzone').forEach((dz) => {\n"
            "    if (dz.dataset.axomWidgetBound) return; dz.dataset.axomWidgetBound = '1';\n"
            "    const inp = dz.querySelector('input[type=file]'), info = dz.querySelector('.axom-drop-info');\n"
            "    const pick = (f) => { if (!f) return; if (info) info.textContent = `${f.name} (${Math.round(f.size / 1024)} KB)`; dz.dispatchEvent(new CustomEvent('axom-drop', { detail: f.name })); };\n"
            "    dz.addEventListener('click', () => inp?.click()); inp?.addEventListener('change', () => pick(inp.files?.[0]));\n"
            "    dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('dragover'); });\n"
            "    dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));\n"
            "    dz.addEventListener('drop', (e) => { e.preventDefault(); dz.classList.remove('dragover'); pick(e.dataTransfer?.files?.[0]); });\n"
            "  });\n"
            "  root.querySelectorAll('dialog.axom-modal').forEach((dlg) => {\n"
            "    if (dlg.dataset.axomWidgetBound) return; dlg.dataset.axomWidgetBound = '1';\n"
            "    dlg.addEventListener('keydown', (e) => {\n"
            "      if (e.key !== 'Tab') return;\n"
            "      const f = Array.from(dlg.querySelectorAll('a,button,input,select,textarea,[tabindex]:not([tabindex=\"-1\"])'));\n"
            "      if (!f.length) return; const first = f[0], last = f[f.length - 1];\n"
            "      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }\n"
            "      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }\n"
            "    });\n"
            "  });\n"
            "  if (_axomObs) root.querySelectorAll('[data-axom-reveal], .axom-counter').forEach((el) => _axomObs.observe(el));\n"
            "  else root.querySelectorAll('.axom-counter').forEach(_axomRunCounter);\n"
            "}\n"
            "_axomMountWidgets(document);"
        )

        on_load_stmts: List[Any] = []
        for p in pages:
            if getattr(p, "on_load", None):
                on_load_stmts.extend(p.on_load)
        if on_load_stmts:
            js_lines.append("\n// onLoad lifecycle")
            for s in on_load_stmts:
                js_lines.append(self._emit_js_stmt(s, indent=0))
            js_lines.append("_axomRender();")

        if routes:
            route_list = [
                {
                    "path": r.path,
                    "id": f"axom-page-{r.page_name}",
                    "title": pages_by_name[r.page_name].title or r.page_name,
                }
                for r in routes
            ]
            guard_entries = []
            for r in routes:
                if getattr(r, "guard", None) is not None:
                    guard_entries.append(f"{json.dumps(r.path)}: () => Boolean({self._emit_js_expr(r.guard)})")
            guards_js = "{ " + ", ".join(guard_entries) + " }"
            default_path = routes[0].path
            js_lines.append(f"\nconst _axomRoutes = {json.dumps(route_list)};")
            js_lines.append(f"const _axomGuards = {guards_js};")
            js_lines.append("let _axomRouteParams = {};")
            js_lines.append(
                f"function _axomMatchRoute(urlPath) {{\n"
                f"  const clean = (urlPath || '/').split('?')[0];\n"
                f"  for (const r of _axomRoutes) {{\n"
                f"    if (r.path === '*') continue;\n"
                f"    if (r.path === clean) return {{ route: r, params: {{}} }};\n"
                f"    const rSegs = r.path.split('/').filter(Boolean);\n"
                f"    const uSegs = clean.split('/').filter(Boolean);\n"
                f"    if (rSegs.length === uSegs.length) {{\n"
                f"      const p = {{}}; let ok = true;\n"
                f"      for (let i = 0; i < rSegs.length; i++) {{\n"
                f"        if (rSegs[i].startsWith(':')) p[rSegs[i].slice(1)] = decodeURIComponent(uSegs[i]);\n"
                f"        else if (rSegs[i] !== uSegs[i]) {{ ok = false; break; }}\n"
                f"      }}\n"
                f"      if (ok) return {{ route: r, params: p }};\n"
                f"    }}\n"
                f"  }}\n"
                f"  const notFound = _axomRoutes.find((r) => r.path === '*');\n"
                f"  return {{ route: notFound || _axomRoutes[0], params: {{}} }};\n"
                f"}}\n"
                f"function _axomNavigate(path, push = true) {{\n"
                f"  const matched = _axomMatchRoute(path);\n"
                f"  if (_axomGuards[matched.route.path] && !_axomGuards[matched.route.path]()) {{\n"
                f"    if (path !== {json.dumps(default_path)}) return _axomNavigate({json.dumps(default_path)}, true);\n"
                f"  }}\n"
                f"  _axomRouteParams = matched.params;\n"
                f"  const target = matched.route;\n"
                f"  document.querySelectorAll('.axom-page').forEach((el) => {{ el.style.display = 'none'; }});\n"
                f"  const active = document.getElementById(target.id);\n"
                f"  if (active) {{ active.style.display = 'block'; if (typeof _axomLoadChunk === 'function') _axomLoadChunk(target.id, active); }}\n"
                f"  document.title = target.title;\n"
                f"  if (push && (location.pathname + location.search) !== path) history.pushState({{}}, '', path);\n"
                f"  _axomRender();\n"
                f"}}\n"
                f"document.addEventListener('click', (e) => {{\n"
                f"  const a = e.target.closest('a');\n"
                f"  if (!a) return;\n"
                f"  const href = a.getAttribute('href');\n"
                f"  if (href && href.startsWith('/')) {{\n"
                f"    e.preventDefault();\n"
                f"    _axomNavigate(href, true);\n"
                f"  }}\n"
                f"}});\n"
                f"window.addEventListener('popstate', () => _axomNavigate(location.pathname + location.search, false));\n"
                f"_axomNavigate(location.pathname + location.search, false);"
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

        if split_routes and routes:
            for sec_id, h_lines in split_page_handlers.items():
                chunks[f"chunk-{sec_id}.js"] = "\n".join(h_lines) + "\n"
            js_lines.append("const _axomLoadedChunks = {};")
            js_lines.append(
                "window.__AXOM_MOUNT_PAGE = function(pageId, htmlStr) { const el = document.getElementById(pageId); "
                "if (el && !el.dataset.axomMounted) { el.innerHTML = htmlStr; el.dataset.axomMounted = '1'; _axomBindEvents(); _axomMountWidgets(el); _axomRender(); } };\n"
                "function _axomLoadChunk(pageId, el) { if (_axomLoadedChunks[pageId] || (el && el.innerHTML.trim())) return; "
                "_axomLoadedChunks[pageId] = true; const s = document.createElement('script'); s.src = 'chunk-' + pageId + '.js'; "
                "s.onerror = () => { _axomLoadedChunks[pageId] = false; _axomToast('Page load karne mein samasya aayi', 'galti'); }; "
                "document.head.appendChild(s); }"
            )

        if ssr:
            hydrate_assigns = " ".join(
                f"if (Object.prototype.hasOwnProperty.call(_hs, {json.dumps(s.name)})) {s.name} = _hs[{json.dumps(s.name)}];"
                for s in logic_stmts
                if isinstance(s, VarDecl)
            )
            js_lines.append(
                "let _axomHydrated = false;\n"
                "try { const _stEl = document.getElementById('__AXOM_STATE__'); "
                "if (_stEl) { const _hs = JSON.parse(_stEl.textContent || '{}'); "
                f"window.__AXOM_INITIAL_STATE__ = _hs; {hydrate_assigns} _axomHydrated = true; _axomRender(); }} }} catch (_) {{}}"
            )

        css_output = "\n\n".join(self._css_rules) + "\n"
        js_output = "\n".join(js_lines) + "\n"

        if minify:
            css_output = purge_unused_css(css_output, body_html, js_output)
            css_output = minify_css(css_output)
            js_output, js_line_map = minify_js_with_map(js_output, js_line_map)

        css_filename = f"style.{content_hash(css_output)}.css" if (hash_assets and not single_file) else "style.css"
        js_filename = f"app.{content_hash(js_output)}.js" if (hash_assets and not single_file) else "app.js"
        sourcemap_json = ""
        if sourcemap and not single_file:
            sourcemap_json = build_sourcemap(
                js_filename,
                line_count=len(js_output.splitlines()),
                line_map=js_line_map,
            )
            js_output = js_output.rstrip() + f"\n//# sourceMappingURL={js_filename}.map\n"

        ext_scripts = "\n".join(f'  <script src="{html.escape(p)}"></script>' for p in self._js_imports)
        ext_block = (ext_scripts + "\n") if ext_scripts else ""
        ssr_state_block = ""
        body_attrs = ""
        if ssr:
            state_data = {
                s.name: self._ssr_env.get(s.name)
                for s in logic_stmts
                if isinstance(s, VarDecl)
            }
            safe_json = (
                json.dumps(state_data, ensure_ascii=False)
                .replace("<", "\\u003c")
                .replace(">", "\\u003e")
                .replace("&", "\\u0026")
            )
            ssr_state_block = f'  <script type="application/json" id="__AXOM_STATE__">{safe_json}</script>\n'
            body_attrs = ' data-axom-hydrated="true"'

        if single_file:
            style_block = f"  <style>\n{css_output.rstrip()}\n  </style>"
            script_block = f"{ssr_state_block}{ext_block}  <script>\n{js_output.rstrip()}\n  </script>"
        else:
            style_block = f'  <link rel="stylesheet" href="{css_filename}" />'
            script_block = f'{ssr_state_block}{ext_block}  <script src="{js_filename}"></script>'

        html_output = (
            "<!DOCTYPE html>\n"
            f'<html lang="{html_lang}">\n'
            "<head>\n"
            '  <meta charset="UTF-8" />\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
            f"  <title>{page_title}</title>"
            f"{head_extra_html}\n"
            f"{style_block}\n"
            "</head>\n"
            f"<body{body_attrs}>\n"
            f"{body_html}\n"
            f"{script_block}\n"
            "</body>\n"
            "</html>\n"
        )

        if minify:
            html_output = minify_html(html_output)

        return WebBundle(
            html=html_output,
            css=css_output,
            js=js_output,
            sitemap_xml=sitemap_xml,
            robots_txt=robots_txt,
            css_filename=css_filename,
            js_filename=js_filename,
            sourcemap_json=sourcemap_json,
            chunks=chunks,
        )

    def _render_ui_node(self, node: Any, indent: int = 2, in_form: bool = False) -> str:
        pad = " " * indent

        if isinstance(node, ComponentCallNode):
            if node.name not in self._components:
                raise TranspileError(f"Undefined component '{node.name}'.")
            comp = self._components[node.name]
            defaults = getattr(comp, "param_defaults", {}) or {}
            if len(node.args) > len(comp.params):
                raise TranspileError(
                    f"Component '{comp.name}' expects at most {len(comp.params)} argument(s), got {len(node.args)}."
                )
            env_map: Dict[str, Any] = {}
            for idx, p_name in enumerate(comp.params):
                if idx < len(node.args):
                    env_map[p_name] = node.args[idx]
                elif p_name in defaults:
                    env_map[p_name] = defaults[p_name]
                else:
                    raise TranspileError(
                        f"Component '{comp.name}' missing required argument '{p_name}'."
                    )
            if getattr(comp, "states", None):
                self._comp_instance_counter += 1
                prefix = f"_c{self._comp_instance_counter}_"
                for s_name, s_init in comp.states:
                    scoped_name = f"{prefix}{s_name}"
                    init_sub = self._substitute_expr(s_init, env_map)
                    self._extra_js_events.insert(0, f"let {scoped_name} = {self._emit_js_expr(init_sub)};")
                    env_map[s_name] = Identifier(name=scoped_name, line=comp.line)
            if getattr(comp, "on_mount", None):
                for m_stmt in comp.on_mount:
                    sub_stmt = self._substitute_stmt(m_stmt, env_map)
                    self._extra_js_events.append(self._emit_js_stmt(sub_stmt, indent=0))
            expanded = [self._substitute_ui(child, env_map, slot_children=node.children) for child in comp.body]
            rendered = "\n".join(self._render_ui_node(c, indent, in_form=in_form) for c in expanded)
            if getattr(comp, "styles", None):
                comp_cls = f"axom-comp-{comp.name}"
                if comp.name not in self._scoped_comp_css_done:
                    self._scoped_comp_css_done.add(comp.name)
                    self._css_rules.append(self._build_css_rule(f".{comp_cls}", comp.styles))
                return f'{pad}<div class="{comp_cls}">\n{rendered}\n{pad}</div>'
            return rendered

        if isinstance(node, SlotNode):
            return ""

        if isinstance(node, HeadingNode):
            el_id = self._resolve_id(node.attrs, "heading")
            level = node.level if isinstance(getattr(node, "level", 1), int) else 1
            level = max(1, min(6, level))
            self._bindings.append((el_id, "textContent", node.text))
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            return f"{pad}<h{level} {attr_str}>{html.escape(self._static_preview(node.text))}</h{level}>"

        if isinstance(node, ParagraphNode):
            el_id = self._resolve_id(node.attrs, "para")
            self._bindings.append((el_id, "textContent", node.text))
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            return f"{pad}<p {attr_str}>{html.escape(self._static_preview(node.text))}</p>"

        if isinstance(node, TextStyleNode):
            el_id = self._resolve_id(node.attrs, node.tag)
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<{node.tag} {attr_str}>{html.escape(self._static_preview(node.text))}</{node.tag}>"

        if isinstance(node, VoidTagNode):
            el_id = self._resolve_id(node.attrs, node.tag)
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<{node.tag} {attr_str} />"

        if isinstance(node, ButtonNode):
            el_id = self._resolve_id(node.attrs, "btn")
            self._bindings.append((el_id, "textContent", node.label))
            self._apply_ui_styles(el_id, node)
            if node.on_click:
                self._click_handlers.append((el_id, node.on_click))
            btn_type = "submit" if (in_form and not node.on_click) else "button"
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            return f'{pad}<button {attr_str} type="{btn_type}">{html.escape(self._static_preview(node.label))}</button>'

        if isinstance(node, InputNode):
            el_id = self._resolve_id(node.attrs, "input")
            input_type = getattr(node, "input_type", "text") or "text"
            self._apply_ui_styles(el_id, node)
            if node.bind_var:
                self._input_bindings.append((el_id, node.bind_var, input_type != "file"))
                if getattr(node, "auto_save", False):
                    self._draft_bindings.append((el_id, node.bind_var))
            if getattr(node, "on_change", None):
                self._change_handlers.append((el_id, node.on_change))
            if getattr(node, "on_key_press", None):
                self._keypress_handlers.append((el_id, node.on_key_press))
            placeholder = html.escape(self._static_preview(node.placeholder))
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            inp_html = f'{pad}<input {attr_str} type="{html.escape(input_type)}" placeholder="{placeholder}" />'
            if getattr(node, "show_eye", False):
                inp_html = (
                    f'{pad}<div class="axom-pass-wrap">\n'
                    f'{pad}  <input {attr_str} type="{html.escape(input_type)}" placeholder="{placeholder}" />\n'
                    f'{pad}  <button type="button" class="axom-eye-btn" aria-label="Show or hide password">&#128065;</button>\n'
                    f'{pad}</div>'
                )
            if (getattr(node, "required", False) or getattr(node, "min_len", None) is not None) and node.bind_var:
                self._validations.append((el_id, node.bind_var, node.required, node.min_len, node.error_msg))
                return f'{inp_html}\n{pad}<small id="{html.escape(el_id)}-err" class="axom-err"></small>'
            return inp_html

        if isinstance(node, FormNode):
            el_id = self._resolve_id(node.attrs, "form")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            if node.on_submit:
                self._submit_handlers.append((el_id, node.on_submit))
            attr_str = self._format_attrs(el_id, node.attrs)
            inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=True) for c in node.children)
            if inner:
                return f"{pad}<form {attr_str}>\n{inner}\n{pad}</form>"
            return f"{pad}<form {attr_str}></form>"

        if isinstance(node, LabelNode):
            el_id = self._resolve_id(node.attrs, "label")
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<label {attr_str}>{html.escape(self._static_preview(node.text))}</label>"

        if isinstance(node, TextareaNode):
            el_id = self._resolve_id(node.attrs, "textarea")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            if node.bind_var:
                self._input_bindings.append((el_id, node.bind_var, True))
            if getattr(node, "on_change", None):
                self._change_handlers.append((el_id, node.on_change))
            if getattr(node, "on_key_press", None):
                self._keypress_handlers.append((el_id, node.on_key_press))
            placeholder = html.escape(self._static_preview(node.placeholder))
            attr_str = self._format_attrs(el_id, node.attrs)
            ta_html = f'{pad}<textarea {attr_str} placeholder="{placeholder}"></textarea>'
            if (getattr(node, "required", False) or getattr(node, "min_len", None) is not None) and node.bind_var:
                self._validations.append((el_id, node.bind_var, node.required, node.min_len, node.error_msg))
                return f'{ta_html}\n{pad}<small id="{html.escape(el_id)}-err" class="axom-err"></small>'
            return ta_html

        if isinstance(node, SelectNode):
            el_id = self._resolve_id(node.attrs, "select")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            self._select_bindings.append((el_id, node.bind_var, node.options))
            if getattr(node, "on_change", None):
                self._change_handlers.append((el_id, node.on_change))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<select {attr_str}></select>"

        if isinstance(node, CheckboxNode):
            el_id = self._resolve_id(node.attrs, "checkbox")
            label_id = f"{el_id}-label"
            self._bindings.append((label_id, "textContent", node.label))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            self._checkbox_bindings.append((el_id, node.bind_var))
            if getattr(node, "on_change", None):
                self._change_handlers.append((el_id, node.on_change))
            attr_str = self._format_attrs(el_id, node.attrs)
            preview = html.escape(self._static_preview(node.label))
            return (
                f'{pad}<label class="axom-check">'
                f'<input {attr_str} type="checkbox" /> '
                f'<span id="{html.escape(label_id)}">{preview}</span>'
                f"</label>"
            )

        if isinstance(node, RadioNode):
            el_id = self._resolve_id(node.attrs, "radio")
            label_id = f"{el_id}-label"
            self._bindings.append((label_id, "textContent", node.label))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            self._radio_bindings.append((el_id, node.bind_var, node.value))
            attr_str = self._format_attrs(el_id, node.attrs)
            preview = html.escape(self._static_preview(node.label))
            return (
                f'{pad}<label class="axom-check">'
                f'<input {attr_str} type="radio" name="{html.escape(node.bind_var)}" /> '
                f'<span id="{html.escape(label_id)}">{preview}</span>'
                f"</label>"
            )

        if isinstance(node, ImageNode):
            el_id = self._resolve_id(node.attrs, "img")
            self._bindings.append((el_id, "src", node.src))
            if node.alt is not None:
                self._bindings.append((el_id, "alt", node.alt))
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            return f'{pad}<img {attr_str} src="{html.escape(self._static_preview(node.src))}" alt="" />'

        if isinstance(node, LinkNode):
            el_id = self._resolve_id(node.attrs, "link")
            self._bindings.append((el_id, "textContent", node.label))
            self._bindings.append((el_id, "href", node.href))
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            return f'{pad}<a {attr_str} href="#">{html.escape(self._static_preview(node.label))}</a>'

        if isinstance(node, BoxNode):
            el_id = self._resolve_id(node.attrs, "box")
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node, "axom-box"))
            inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.children)
            if inner:
                return f"{pad}<div {attr_str}>\n{inner}\n{pad}</div>"
            return f"{pad}<div {attr_str}></div>"

        if isinstance(node, SemanticBoxNode):
            el_id = self._resolve_id(node.attrs, node.tag)
            self._apply_ui_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node))
            inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.children)
            if inner:
                return f"{pad}<{node.tag} {attr_str}>\n{inner}\n{pad}</{node.tag}>"
            return f"{pad}<{node.tag} {attr_str}></{node.tag}>"

        if isinstance(node, GridNode):
            el_id = self._resolve_id(node.attrs, "grid")
            cols_val = node.columns.value if isinstance(node.columns, Literal) else node.columns
            gap_val = node.gap.value if isinstance(node.gap, Literal) else node.gap
            grid_styles = [
                ("grid-template-columns", Literal(f"repeat({cols_val}, minmax(0, 1fr))", node.line)),
                ("gap", Literal(str(gap_val), node.line)),
            ] + list(node.styles)
            self._css_rules.append(self._build_css_rule(f"#{el_id}", grid_styles))
            self._apply_hover_mobile_styles(el_id, node)
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node, "axom-grid"))
            inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.children)
            return f"{pad}<div {attr_str}>\n{inner}\n{pad}</div>"

        if isinstance(node, ModalNode):
            el_id = self._resolve_id(node.attrs, "modal")
            self._apply_ui_styles(el_id, node)
            self._modal_bindings.append((el_id, node.is_open))
            attr_str = self._format_attrs(el_id, node.attrs, default_class=self._style_classes(node, "axom-modal"))
            inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.children)
            return f'{pad}<dialog {attr_str} role="dialog" aria-modal="true">\n{inner}\n{pad}</dialog>'

        if isinstance(node, ProgressNode):
            el_id = self._resolve_id(node.attrs, "progress")
            self._bindings.append((el_id, "value", node.value))
            self._bindings.append((el_id, "max", node.max_val))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f'{pad}<progress {attr_str} value="0" max="100"></progress>'

        if isinstance(node, SkeletonNode):
            el_id = self._resolve_id(node.attrs, "skeleton")
            w_val = node.width.value if isinstance(node.width, Literal) else str(node.width)
            h_val = node.height.value if isinstance(node.height, Literal) else str(node.height)
            sk_styles = [("width", Literal(str(w_val), node.line)), ("height", Literal(str(h_val), node.line))] + list(node.styles)
            self._css_rules.append(self._build_css_rule(f"#{el_id}", sk_styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-skeleton")
            return f"{pad}<div {attr_str}></div>"

        if isinstance(node, TabBoxNode):
            el_id = self._resolve_id(node.attrs, "tabs")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-tabs")
            btns = []
            panels = []
            for idx, tab in enumerate(node.tabs):
                btn_id = f"{el_id}-btn-{idx}"
                self._bindings.append((btn_id, "textContent", tab.title))
                active_cls = " active" if idx == 0 else ""
                btns.append(
                    f'{pad}    <button id="{btn_id}" type="button" class="axom-tab-btn{active_cls}" data-tab-idx="{idx}">'
                    f"{html.escape(self._static_preview(tab.title))}</button>"
                )
                inner = "\n".join(self._render_ui_node(c, indent + 4, in_form=in_form) for c in tab.children)
                panels.append(
                    f'{pad}  <div class="axom-tab-panel{active_cls}" data-tab-idx="{idx}">\n{inner}\n{pad}  </div>'
                )
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <div class="axom-tab-bar">\n' + "\n".join(btns) + f"\n{pad}  </div>\n"
                + "\n".join(panels)
                + f"\n{pad}</div>"
            )

        if isinstance(node, SliderNode):
            el_id = self._resolve_id(node.attrs, "slider")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            self._slider_bindings.append((el_id, node.images))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-slider")
            sl_q = html.escape(json.dumps(el_id))
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <img id="{el_id}-img" src="" alt="Slide" />\n'
                f'{pad}  <div class="axom-slider-nav">\n'
                f'{pad}    <button type="button" onclick="_axomSlide({sl_q}, -1)">&#8249; Pichhla</button>\n'
                f'{pad}    <button type="button" onclick="_axomSlide({sl_q}, 1)">Agla &#8250;</button>\n'
                f"{pad}  </div>\n"
                f"{pad}</div>"
            )

        if isinstance(node, BadgeNode):
            el_id = self._resolve_id(node.attrs, "badge")
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-badge")
            return f"{pad}<span {attr_str}>{html.escape(self._static_preview(node.text))}</span>"

        if isinstance(node, AvatarNode):
            el_id = self._resolve_id(node.attrs, "avatar")
            self._bindings.append((el_id, "src", node.src))
            sz = node.size.value if isinstance(node.size, Literal) else str(node.size)
            av_styles = [("width", Literal(str(sz), node.line)), ("height", Literal(str(sz), node.line))] + list(node.styles)
            self._css_rules.append(self._build_css_rule(f"#{el_id}", av_styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-avatar")
            return f'{pad}<img {attr_str} src="{html.escape(self._static_preview(node.src))}" alt="Avatar" />'

        if isinstance(node, AccordionNode):
            el_id = self._resolve_id(node.attrs, "faq")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-accordion")
            items_html = []
            for idx, item in enumerate(node.items):
                q_id = f"{el_id}-q-{idx}"
                self._bindings.append((q_id, "textContent", item.question))
                inner = "\n".join(self._render_ui_node(c, indent + 6, in_form=in_form) for c in item.children)
                items_html.append(
                    f'{pad}  <details class="axom-faq">\n'
                    f'{pad}    <summary id="{q_id}">{html.escape(self._static_preview(item.question))}</summary>\n'
                    f'{pad}    <div class="axom-faq-body">\n{inner}\n{pad}    </div>\n'
                    f"{pad}  </details>"
                )
            return f"{pad}<div {attr_str}>\n" + "\n".join(items_html) + f"\n{pad}</div>"

        if isinstance(node, MenuBoxNode):
            el_id = self._resolve_id(node.attrs, "menu")
            btn_id = f"{el_id}-btn"
            self._bindings.append((btn_id, "textContent", node.label))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-menu")
            inner = "\n".join(self._render_ui_node(c, indent + 4, in_form=in_form) for c in node.children)
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <button id="{btn_id}" type="button" class="axom-menu-btn">{html.escape(self._static_preview(node.label))}</button>\n'
                f'{pad}  <div class="axom-menu-list">\n{inner}\n{pad}  </div>\n'
                f"{pad}</div>"
            )

        if isinstance(node, CodeBoxNode):
            el_id = self._resolve_id(node.attrs, "codebox")
            code_id = f"{el_id}-code"
            self._bindings.append((code_id, "textContent", node.code))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-codebox")
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <button type="button" class="axom-copy-btn">Copy</button>\n'
                f'{pad}  <pre><code id="{code_id}">{html.escape(self._static_preview(node.code))}</code></pre>\n'
                f"{pad}</div>"
            )

        if isinstance(node, QrNode):
            el_id = self._resolve_id(node.attrs, "qr")
            self._qr_bindings.append((el_id, node.data, node.size))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-qr")
            return f"{pad}<div {attr_str}></div>"

        if isinstance(node, CounterNode):
            el_id = self._resolve_id(node.attrs, "counter")
            target_val = node.target.value if isinstance(node.target, Literal) else 0
            dur_val = node.duration.value if isinstance(node.duration, Literal) else str(node.duration)
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-counter")
            return (
                f'{pad}<span {attr_str} data-target="{html.escape(str(target_val))}" '
                f'data-duration="{html.escape(str(dur_val))}">0</span>'
            )

        if isinstance(node, CameraNode):
            el_id = self._resolve_id(node.attrs, "camera")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-camera")
            self._extra_js_events.append(
                f"document.getElementById({json.dumps(el_id)})?.addEventListener('axom-snap', (e) => {{ "
                f"{node.bind_var} = e.detail; _axomRender(); }});"
            )
            return (
                f"{pad}<div {attr_str}>\n"
                f"{pad}  <video autoplay playsinline muted></video>\n"
                f'{pad}  <div style="display:flex;gap:8px;"><button type="button" class="axom-cam-start">Camera Kholo</button>'
                f'<button type="button" class="axom-cam-snap">Photo Kheencho</button></div>\n'
                f'{pad}  <img class="axom-cam-preview" style="display:none;" alt="Selfie preview" />\n'
                f"{pad}</div>"
            )

        if isinstance(node, SignatureNode):
            el_id = self._resolve_id(node.attrs, "sign")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-sign-wrap")
            self._extra_js_events.append(
                f"document.getElementById({json.dumps(el_id)})?.addEventListener('axom-sign', (e) => {{ "
                f"{node.bind_var} = e.detail; _axomRender(); }});"
            )
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <canvas class="axom-sign-canvas" width="360" height="160"></canvas>\n'
                f'{pad}  <button type="button" class="axom-sign-clear">Saaf Karo</button>\n'
                f"{pad}</div>"
            )

        if isinstance(node, DropZoneNode):
            el_id = self._resolve_id(node.attrs, "dropzone")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-dropzone")
            label_txt = html.escape(self._static_preview(node.label) or "File yahan chhodo ya click karo")
            self._extra_js_events.append(
                f"document.getElementById({json.dumps(el_id)})?.addEventListener('axom-drop', (e) => {{ "
                f"{node.bind_var} = e.detail; _axomRender(); }});"
            )
            return (
                f"{pad}<div {attr_str}>\n"
                f'{pad}  <input type="file" hidden />\n'
                f"{pad}  <p>{label_txt}</p>\n"
                f'{pad}  <small class="axom-drop-info"></small>\n'
                f"{pad}</div>"
            )

        if isinstance(node, CountdownNode):
            el_id = self._resolve_id(node.attrs, "countdown")
            until_val = node.until.value if isinstance(node.until, Literal) else str(node.until)
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-countdown")
            return f'{pad}<span {attr_str} data-until="{html.escape(str(until_val))}">--:--:--:--</span>'

        if isinstance(node, StarRatingNode):
            el_id = self._resolve_id(node.attrs, "stars")
            self._star_bindings.append((el_id, node.bind_var))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs, default_class="axom-stars")
            self._extra_js_events.append(
                f"document.querySelectorAll('#{el_id} .axom-star').forEach((b) => b.addEventListener('click', () => {{ "
                f"{node.bind_var} = Number(b.dataset.val); _axomRender(); }}));"
            )
            btns = "".join(
                f'<button type="button" class="axom-star" data-val="{i}">&#9733;</button>'
                for i in range(1, max(1, node.max_stars) + 1)
            )
            return f"{pad}<div {attr_str}>{btns}</div>"

        if isinstance(node, ListNode):
            tag = "ol" if node.ordered else "ul"
            el_id = self._resolve_id(node.attrs, tag)
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            inner = "\n".join(self._render_ui_node(c, indent + 2) for c in node.children)
            if inner:
                return f"{pad}<{tag} {attr_str}>\n{inner}\n{pad}</{tag}>"
            return f"{pad}<{tag} {attr_str}></{tag}>"

        if isinstance(node, ListItemNode):
            el_id = self._resolve_id(node.attrs, "item")
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<li {attr_str}>{html.escape(self._static_preview(node.text))}</li>"

        if isinstance(node, TableNode):
            el_id = self._resolve_id(node.attrs, "table")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            rendered_children = []
            for c in node.children:
                if isinstance(c, UIForInNode):
                    loop_id = self._next_id("loop")
                    self._loop_blocks.append((loop_id, c))
                    rendered_children.append(f'{" " * (indent + 2)}<tbody id="{loop_id}" class="axom-loop"></tbody>')
                else:
                    rendered_children.append(self._render_ui_node(c, indent + 2))
            inner = "\n".join(rendered_children)
            if inner:
                return f"{pad}<table {attr_str}>\n{inner}\n{pad}</table>"
            return f"{pad}<table {attr_str}></table>"

        if isinstance(node, TableRowNode):
            el_id = self._resolve_id(node.attrs, "row")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            inner = "\n".join(self._render_ui_node(c, indent + 2) for c in node.children)
            if inner:
                return f"{pad}<tr {attr_str}>\n{inner}\n{pad}</tr>"
            return f"{pad}<tr {attr_str}></tr>"

        if isinstance(node, TableCellNode):
            tag = "th" if node.is_header else "td"
            el_id = self._resolve_id(node.attrs, tag)
            self._bindings.append((el_id, "textContent", node.text))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            return f"{pad}<{tag} {attr_str}>{html.escape(self._static_preview(node.text))}</{tag}>"

        if isinstance(node, MediaNode):
            el_id = self._resolve_id(node.attrs, node.tag)
            self._bindings.append((el_id, "src", node.src))
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            src_preview = html.escape(self._static_preview(node.src))
            if node.tag in ("video", "audio"):
                controls_attr = " controls" if node.controls else ""
                return f'{pad}<{node.tag} {attr_str} src="{src_preview}"{controls_attr}></{node.tag}>'
            if node.tag == "iframe":
                if node.title is not None:
                    self._bindings.append((el_id, "title", node.title))
                title_preview = html.escape(self._static_preview(node.title)) if node.title is not None else ""
                return f'{pad}<iframe {attr_str} src="{src_preview}" title="{title_preview}"></iframe>'
            raise TranspileError(f"Unsupported media tag: {node.tag}")

        if isinstance(node, CanvasNode):
            el_id = self._resolve_id(node.attrs, "canvas")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            size_attrs = []
            if node.width is not None:
                w_val = node.width.value if isinstance(node.width, Literal) else str(node.width)
                size_attrs.append(f'width="{html.escape(str(w_val))}"')
            if node.height is not None:
                h_val = node.height.value if isinstance(node.height, Literal) else str(node.height)
                size_attrs.append(f'height="{html.escape(str(h_val))}"')
            extra = (" " + " ".join(size_attrs)) if size_attrs else ""
            return f"{pad}<canvas {attr_str}{extra}></canvas>"

        if isinstance(node, SvgNode):
            el_id = self._resolve_id(node.attrs, "svg")
            if node.styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
            attr_str = self._format_attrs(el_id, node.attrs)
            svg_attrs = []
            if node.width is not None:
                w_val = node.width.value if isinstance(node.width, Literal) else str(node.width)
                svg_attrs.append(f'width="{html.escape(str(w_val))}"')
            if node.height is not None:
                h_val = node.height.value if isinstance(node.height, Literal) else str(node.height)
                svg_attrs.append(f'height="{html.escape(str(h_val))}"')
            if node.view_box is not None:
                vb_val = node.view_box.value if isinstance(node.view_box, Literal) else str(node.view_box)
                svg_attrs.append(f'viewBox="{html.escape(str(vb_val))}"')
            extra = (" " + " ".join(svg_attrs)) if svg_attrs else ""
            inner = node.content.value if isinstance(node.content, Literal) else str(node.content)
            return f"{pad}<svg {attr_str}{extra}>{inner}</svg>"

        if isinstance(node, UIForInNode):
            loop_id = self._next_id("loop")
            self._loop_blocks.append((loop_id, node))
            return f'{pad}<div id="{loop_id}" class="axom-loop"></div>'

        if isinstance(node, SvgNode):
            return replace(node, content=self._substitute_expr(node.content, env))
        if isinstance(node, GridNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        if isinstance(node, ModalNode):
            return replace(
                node,
                is_open=self._substitute_expr(node.is_open, env),
                children=[self._substitute_ui(c, env) for c in node.children],
            )
        if isinstance(node, ProgressNode):
            return replace(
                node,
                value=self._substitute_expr(node.value, env),
                max_val=self._substitute_expr(node.max_val, env),
            )
        if isinstance(node, UIIfNode):
            if_id = self._next_id("if")
            self._if_blocks.append((if_id, node))
            then_inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.then_body)
            then_html = (
                f'{pad}<div id="{if_id}-then" class="axom-if-then" style="display:none;">\n{then_inner}\n{pad}</div>'
                if then_inner
                else f'{pad}<div id="{if_id}-then" class="axom-if-then" style="display:none;"></div>'
            )
            if node.else_body is not None:
                else_inner = "\n".join(self._render_ui_node(c, indent + 2, in_form=in_form) for c in node.else_body)
                else_html = (
                    f'{pad}<div id="{if_id}-else" class="axom-if-else" style="display:none;">\n{else_inner}\n{pad}</div>'
                    if else_inner
                    else f'{pad}<div id="{if_id}-else" class="axom-if-else" style="display:none;"></div>'
                )
                return f"{then_html}\n{else_html}"
            return then_html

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
            level = child.level if isinstance(getattr(child, "level", 1), int) else 1
            level = max(1, min(6, level))
            return [
                f'      const {var_name} = document.createElement("h{level}");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, ParagraphNode):
            return [
                f'      const {var_name} = document.createElement("p");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, TextStyleNode):
            return [
                f'      const {var_name} = document.createElement("{child.tag}");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, VoidTagNode):
            return [
                f'      const {var_name} = document.createElement("{child.tag}");',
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
        if isinstance(child, SemanticBoxNode):
            out = [f'      const {var_name} = document.createElement("{child.tag}");']
            for i, sub in enumerate(child.children):
                out.extend(self._emit_loop_child_js(sub, var_name, f"{var_name}_{i}"))
            out.append(f"      {parent_var}.appendChild({var_name});")
            return out
        if isinstance(child, ListItemNode):
            return [
                f'      const {var_name} = document.createElement("li");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        if isinstance(child, TableRowNode):
            out = [f'      const {var_name} = document.createElement("tr");']
            for i, sub in enumerate(child.children):
                out.extend(self._emit_loop_child_js(sub, var_name, f"{var_name}_{i}"))
            out.append(f"      {parent_var}.appendChild({var_name});")
            return out
        if isinstance(child, TableCellNode):
            tag = "th" if child.is_header else "td"
            return [
                f'      const {var_name} = document.createElement("{tag}");',
                f"      {var_name}.textContent = {self._emit_js_expr(child.text)};",
                f"      {parent_var}.appendChild({var_name});",
            ]
        raise TranspileError(f"Unsupported element inside 'har ... mein' UI loop: {type(child).__name__}")

    def _substitute_ui(
        self, node: Any, env: Dict[str, Any], slot_children: Optional[List[Any]] = None
    ) -> Any:
        if isinstance(node, SlotNode):
            if slot_children:
                return BoxNode(children=list(slot_children), line=node.line)
            return SlotNode(line=node.line)
        if isinstance(node, HeadingNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, ParagraphNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, TextStyleNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, ButtonNode):
            return replace(
                node,
                label=self._substitute_expr(node.label, env),
                on_click=[self._substitute_stmt(s, env) for s in node.on_click],
            )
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
            return replace(node, children=[self._substitute_ui(c, env, slot_children) for c in node.children])
        if isinstance(node, SemanticBoxNode):
            return replace(node, children=[self._substitute_ui(c, env, slot_children) for c in node.children])
        if isinstance(node, ListNode):
            return replace(node, children=[self._substitute_ui(c, env, slot_children) for c in node.children])
        if isinstance(node, ListItemNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, TableNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        if isinstance(node, TableRowNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        if isinstance(node, TableCellNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, MediaNode):
            return replace(
                node,
                src=self._substitute_expr(node.src, env),
                title=self._substitute_expr(node.title, env) if node.title is not None else None,
            )
        if isinstance(node, FormNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        if isinstance(node, LabelNode):
            return replace(node, text=self._substitute_expr(node.text, env))
        if isinstance(node, InputNode):
            b_var = env[node.bind_var].name if node.bind_var in env and isinstance(env[node.bind_var], Identifier) else node.bind_var
            return replace(
                node,
                bind_var=b_var,
                placeholder=self._substitute_expr(node.placeholder, env),
                on_change=[self._substitute_stmt(s, env) for s in node.on_change],
                on_key_press=[self._substitute_stmt(s, env) for s in node.on_key_press],
            )
        if isinstance(node, TextareaNode):
            return replace(node, placeholder=self._substitute_expr(node.placeholder, env))
        if isinstance(node, SelectNode):
            return replace(node, options=self._substitute_expr(node.options, env))
        if isinstance(node, CheckboxNode):
            return replace(node, label=self._substitute_expr(node.label, env))
        if isinstance(node, RadioNode):
            return replace(
                node,
                value=self._substitute_expr(node.value, env),
                label=self._substitute_expr(node.label, env),
            )
        if isinstance(node, SvgNode):
            return replace(node, content=self._substitute_expr(node.content, env))
        if isinstance(node, GridNode):
            return replace(node, children=[self._substitute_ui(c, env) for c in node.children])
        if isinstance(node, ModalNode):
            return replace(
                node,
                is_open=self._substitute_expr(node.is_open, env),
                children=[self._substitute_ui(c, env) for c in node.children],
            )
        if isinstance(node, ProgressNode):
            return replace(
                node,
                value=self._substitute_expr(node.value, env),
                max_val=self._substitute_expr(node.max_val, env),
            )
        if isinstance(node, UIIfNode):
            return replace(
                node,
                condition=self._substitute_expr(node.condition, env),
                then_body=[self._substitute_ui(c, env) for c in node.then_body],
                else_body=(
                    [self._substitute_ui(c, env) for c in node.else_body]
                    if node.else_body is not None
                    else None
                ),
            )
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
        if isinstance(expr, CallExpr):
            return replace(expr, args=[self._substitute_expr(a, env) for a in expr.args])
        return expr

    def _substitute_stmt(self, stmt: Any, env: Dict[str, Any]) -> Any:
        if isinstance(stmt, AssignStmt):
            target_name = env[stmt.name].name if stmt.name in env and isinstance(env[stmt.name], Identifier) else stmt.name
            return replace(stmt, name=target_name, value=self._substitute_expr(stmt.value, env))
        if isinstance(stmt, VarDecl):
            return replace(stmt, value=self._substitute_expr(stmt.value, env))
        if isinstance(stmt, ExprStmt):
            return replace(stmt, expr=self._substitute_expr(stmt.expr, env))
        if isinstance(stmt, PrintStmt):
            return replace(stmt, expr=self._substitute_expr(stmt.expr, env))
        if isinstance(stmt, IfStmt):
            return replace(
                stmt,
                condition=self._substitute_expr(stmt.condition, env),
                then_body=[self._substitute_stmt(s, env) for s in stmt.then_body],
                else_body=[self._substitute_stmt(s, env) for s in stmt.else_body],
            )
        return stmt

    def _safe_js_ident(self, raw: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_]", "_", raw)

    def _attr_value(self, attrs: Optional[Dict[str, Any]], key: str) -> str:
        if not attrs:
            return ""
        val = attrs.get(key)
        if isinstance(val, Literal):
            return "" if val.value is None else str(val.value)
        if isinstance(val, str):
            return val
        return ""

    def _resolve_id(self, attrs: Optional[Dict[str, Any]], prefix: str) -> str:
        custom_id = self._attr_value(attrs, "id")
        return custom_id if custom_id else self._next_id(prefix)

    def _style_classes(self, node: Any, base_class: str = "") -> str:
        classes = [base_class] if base_class else []
        for s_name in getattr(node, "use_styles", []):
            if s_name not in self._named_styles:
                raise TranspileError(f"Undefined style '{s_name}'. Declare `style {s_name} {{ ... }}` first.")
            classes.append(f"axom-style-{s_name}")
        return " ".join(classes)

    def _apply_hover_mobile_styles(self, el_id: str, node: Any) -> None:
        for pseudo, attr_name in (
            ("hover", "hover_styles"),
            ("focus", "focus_styles"),
            ("active", "active_styles"),
            ("disabled", "disabled_styles"),
        ):
            p_styles = getattr(node, attr_name, [])
            if p_styles:
                self._css_rules.append(self._build_css_rule(f"#{el_id}:{pseudo}", p_styles))
        for media_query, attr_name in (
            ("(prefers-color-scheme: dark)", "dark_styles"),
            ("(max-width: 1024px)", "tablet_styles"),
            ("(min-width: 1025px)", "desktop_styles"),
            ("(max-width: 768px)", "mobile_styles"),
        ):
            m_styles = getattr(node, attr_name, [])
            if m_styles:
                inner_rule = self._build_css_rule(f"#{el_id}", m_styles)
                self._css_rules.append(f"@media {media_query} {{\n{inner_rule}\n}}")
                if attr_name == "dark_styles":
                    self._css_rules.append(self._build_css_rule(f"body.axom-dark #{el_id}", m_styles))
        self._emit_extra_css(f"#{el_id}", getattr(node, "extra_css", []))

    def _emit_extra_css(self, selector: str, extra_css: List[Tuple[str, List[Tuple[str, Any]]]]) -> None:
        for suffix_or_at, props in extra_css:
            if suffix_or_at.startswith(("@media ", "@container ", "@supports ", "@layer ")):
                inner_rule = self._build_css_rule(selector, props)
                self._css_rules.append(f"{suffix_or_at} {{\n{inner_rule}\n}}")
            else:
                self._css_rules.append(self._build_css_rule(f"{selector}{suffix_or_at}", props))

    def _apply_ui_styles(self, el_id: str, node: Any) -> None:
        if getattr(node, "styles", None):
            self._css_rules.append(self._build_css_rule(f"#{el_id}", node.styles))
        self._apply_hover_mobile_styles(el_id, node)

    def _format_attrs(
        self,
        el_id: str,
        attrs: Optional[Dict[str, Any]],
        default_class: str = "",
    ) -> str:
        parts = [f'id="{html.escape(el_id)}"']
        custom_cls = self._attr_value(attrs, "class")
        cls = f"{default_class} {custom_cls}".strip() if default_class else custom_cls
        if cls:
            parts.append(f'class="{html.escape(cls)}"')
        target = self._attr_value(attrs, "target")
        if target:
            parts.append(f'target="{html.escape(target)}"')
        if attrs:
            for key, raw_val in attrs.items():
                if key in ("id", "class", "target"):
                    continue
                val = raw_val.value if isinstance(raw_val, Literal) else str(raw_val)
                parts.append(f'{html.escape(str(key))}="{html.escape(str(val))}"')
        return " ".join(parts)

    def _eval_ssr_expr(self, expr: Any) -> Any:
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Identifier) and expr.name in self._ssr_env:
            return self._ssr_env[expr.name]
        if isinstance(expr, BinaryOp):
            lv = self._eval_ssr_expr(expr.left)
            rv = self._eval_ssr_expr(expr.right)
            if lv is not None and rv is not None and expr.op == "+":
                if isinstance(lv, str) or isinstance(rv, str):
                    return str(lv) + str(rv)
                return lv + rv
        return None

    def _static_preview(self, expr: Any) -> str:
        if isinstance(expr, Literal) and isinstance(expr.value, str):
            return expr.value
        if self._ssr_enabled:
            val = self._eval_ssr_expr(expr)
            if val is not None:
                return str(val)
        return ""

    def _build_css_rule(self, selector: str, styles: List[Tuple[str, Any]]) -> str:
        return build_css_rule(selector, styles)

    def _emit_js_stmt(self, stmt: Any, indent: int = 0) -> str:
        pad = " " * indent
        if isinstance(stmt, VarDecl):
            return f"{pad}let {stmt.name} = {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, AssignStmt):
            return f"{pad}{stmt.name} = {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, MemberAssignStmt):
            return f"{pad}{self._emit_js_expr(stmt.target)}.{stmt.name} = {self._emit_js_expr(stmt.value)};"
        if isinstance(stmt, IndexAssignStmt):
            return f"{pad}{self._emit_js_expr(stmt.target)}[{self._emit_js_expr(stmt.index)}] = {self._emit_js_expr(stmt.value)};"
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
        if isinstance(stmt, ClassDecl):
            methods_js = []
            for m in stmt.methods:
                m_name = "constructor" if m.name == "init" else m.name
                m_params = ", ".join(m.params)
                m_body = "\n".join(self._emit_js_stmt(s, indent + 4) for s in m.body)
                methods_js.append(f"{pad}  {m_name}({m_params}) {{\n{m_body}\n{pad}  }}")
            inner = "\n".join(methods_js)
            return f"{pad}class {stmt.name} {{\n{inner}\n{pad}}}"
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
        if isinstance(stmt, TimerStmt):
            js_fn = "setTimeout" if stmt.kind == "timeout" else "setInterval"
            delay = self._emit_js_expr(stmt.delay_ms)
            body = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.body)
            return f"{pad}{js_fn}(() => {{\n{body}\n{pad}  _axomRender();\n{pad}}}, {delay});"
        if isinstance(stmt, TryCatchStmt):
            try_s = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.try_body)
            catch_s = "\n".join(self._emit_js_stmt(s, indent + 2) for s in stmt.catch_body)
            return f"{pad}try {{\n{try_s}\n{pad}}} catch ({stmt.error_var}) {{\n{catch_s}\n{pad}}}"
        if isinstance(stmt, ShortcutStmt):
            combo_js = self._emit_js_expr(stmt.combo)
            body = "\n".join(self._emit_js_stmt(s, indent + 4) for s in stmt.body)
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
            url_js = self._emit_js_expr(stmt.url)
            if stmt.method == "POST":
                body_js = self._emit_js_expr(stmt.body_expr) if stmt.body_expr is not None else "{}"
                fetch_call = (
                    f"await fetch({url_js}, {{ method: 'POST', "
                    f"headers: {{ 'Content-Type': 'application/json' }}, "
                    f"body: JSON.stringify({body_js}) }})"
                )
            else:
                fetch_call = f"await fetch({url_js})"
            cb_s = "\n".join(self._emit_js_stmt(s, indent + 4) for s in stmt.callback_body)
            return (
                f"{pad}(async () => {{\n"
                f"{pad}  try {{\n"
                f"{pad}    const _res = {fetch_call};\n"
                f"{pad}    const {stmt.result_var} = await _res.json();\n"
                f"{cb_s}\n"
                f"{pad}    _axomRender();\n"
                f"{pad}  }} catch (_fetchErr) {{ console.error(_fetchErr); }}\n"
                f"{pad}}})();"
            )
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
        if isinstance(expr, MapLiteral):
            pairs = ", ".join(
                f"{self._emit_js_expr(k)}: {self._emit_js_expr(v)}"
                for k, v in expr.entries
            )
            return f"({{{pairs}}})"
        if isinstance(expr, IndexExpr):
            return f"{self._emit_js_expr(expr.target)}[{self._emit_js_expr(expr.index)}]"
        if isinstance(expr, MemberExpr):
            return f"{self._emit_js_expr(expr.target)}.{expr.name}"
        if isinstance(expr, MethodCallExpr):
            t = self._emit_js_expr(expr.target)
            args = [self._emit_js_expr(a) for a in expr.args]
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
            args = ", ".join(self._emit_js_expr(a) for a in expr.args)
            return f"new {expr.class_name}({args})"
        if isinstance(expr, UnaryOp):
            op = "!" if expr.op == "not" else expr.op
            return f"({op}{self._emit_js_expr(expr.operand)})"
        if isinstance(expr, BinaryOp):
            op_map = {"and": "&&", "or": "||", "==": "===", "!=": "!=="}
            op = op_map.get(expr.op, expr.op)
            return f"({self._emit_js_expr(expr.left)} {op} {self._emit_js_expr(expr.right)})"
        if isinstance(expr, CallExpr):
            args = [self._emit_js_expr(a) for a in expr.args]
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
        raise TranspileError(f"Unsupported JS expression: {type(expr).__name__}")
