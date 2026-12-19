"""Recursive descent parser for AXOM LANG v0.1."""

from typing import Any, Dict, List, Optional, Tuple
from axom.lexer import Token
from axom.ast_nodes import (
    AccordionItemNode,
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
    LaoStmt,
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
    TabNode,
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

TEXT_STYLE_TAGS = {
    "BOLD": "strong",
    "ITALIC": "em",
    "CODE": "code",
    "SUMMARY": "summary",
    "FIGCAPTION": "figcaption",
}

VOID_TAGS = {
    "DIVIDER": "hr",
    "LINE_BREAK": "br",
}

SEMANTIC_CONTAINER_KINDS = (
    "HEADER",
    "FOOTER",
    "NAV",
    "MAIN",
    "SECTION",
    "ARTICLE",
    "ASIDE",
    "BLOCKQUOTE",
    "DETAILS",
    "FIGURE",
)


class ParseError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"[Line {token.line}, Col {token.column}] Syntax Error: {message}")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self._last_use_styles: List[str] = []
        self._last_hover_styles: List[Tuple[str, Any]] = []
        self._last_focus_styles: List[Tuple[str, Any]] = []
        self._last_active_styles: List[Tuple[str, Any]] = []
        self._last_disabled_styles: List[Tuple[str, Any]] = []
        self._last_dark_styles: List[Tuple[str, Any]] = []
        self._last_tablet_styles: List[Tuple[str, Any]] = []
        self._last_desktop_styles: List[Tuple[str, Any]] = []
        self._last_mobile_styles: List[Tuple[str, Any]] = []
        self._last_extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = []
        self._last_validation: Tuple[bool, Optional[int], Optional[str]] = (False, None, None)
        self._last_show_eye: bool = False
        self._last_auto_save: bool = False

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _current(self) -> Token:
        return self._peek(0)

    def _advance(self) -> Token:
        tok = self._current()
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def _check(self, kind: str) -> bool:
        return self._current().kind == kind

    def _match(self, *kinds: str) -> Optional[Token]:
        if self._current().kind in kinds:
            return self._advance()
        return None

    def _expect(self, kind: str, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        raise ParseError(message, self._current())

    def _expect_param_name(self) -> Token:
        if self._current().kind in ("IDENT", "LABEL"):
            return self._advance()
        raise ParseError("Expected parameter name", self._current())

    def _consume_optional_semicolon(self) -> None:
        self._match("SEMICOLON")

    def parse(self) -> Program:
        statements: List[Any] = []
        while not self._check("EOF"):
            statements.append(self._parse_statement())
        return Program(statements=statements)

    # --- Statements ---

    def _parse_statement(self) -> Any:
        tok = self._current()

        if tok.kind == "PAGE":
            return self._parse_page()
        if tok.kind == "STYLE":
            return self._parse_style_decl()
        if tok.kind == "ANIMATE":
            return self._parse_animate_decl()
        if tok.kind == "TOKENS":
            return self._parse_tokens_decl()
        if tok.kind == "GOOGLE_FONT":
            return self._parse_google_font_decl()
        if tok.kind == "JS_IMPORT":
            self._advance()
            p_tok = self._expect("STRING", "Expected JS file path string after 'jsLao'")
            self._consume_optional_semicolon()
            return JsImportDecl(path=str(p_tok.value), line=tok.line)
        if tok.kind == "SHORTCUT":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'shortcut'")
            combo_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after shortcut combo")
            body = self._parse_block()
            return ShortcutStmt(combo=combo_expr, body=body, line=tok.line)
        if tok.kind == "ROUTE":
            return self._parse_route()
        if tok.kind == "COMPONENT":
            return self._parse_component()
        if tok.kind == "PAKDO":
            return self._parse_var_decl()
        if tok.kind == "KAAM":
            return self._parse_func_decl()
        if tok.kind == "CLASS":
            return self._parse_class_decl()
        if tok.kind == "AGAR":
            return self._parse_if_stmt()
        if tok.kind == "JABTAK":
            return self._parse_while_stmt()
        if tok.kind == "HAR":
            return self._parse_for_in_stmt()
        if tok.kind in ("AFTER_DELAY", "EVERY"):
            return self._parse_timer_stmt()
        if tok.kind == "KOSHISH":
            return self._parse_try_catch()
        if tok.kind in ("FETCH_DATA", "POST_DATA"):
            return self._parse_fetch_stmt()
        if tok.kind == "DIKHAO":
            return self._parse_print_stmt()
        if tok.kind == "BHEJO":
            return self._parse_return_stmt()
        if tok.kind == "LAO":
            return self._parse_lao_stmt()
        if tok.kind == "EXPORT":
            return self._parse_export_stmt()
        if tok.kind == "SERVER":
            return self._parse_server_route()

        # Assignment: ident = expr
        if tok.kind == "IDENT" and self._peek(1).kind == "EQUAL":
            name_tok = self._advance()
            self._advance()  # '='
            value = self._parse_expression()
            self._consume_optional_semicolon()
            return AssignStmt(name=str(name_tok.value), value=value, line=name_tok.line)

        expr = self._parse_expression()
        if isinstance(expr, MemberExpr) and self._match("EQUAL"):
            val = self._parse_expression()
            self._consume_optional_semicolon()
            return MemberAssignStmt(target=expr.target, name=expr.name, value=val, line=expr.line)
        if isinstance(expr, IndexExpr) and self._match("EQUAL"):
            val = self._parse_expression()
            self._consume_optional_semicolon()
            return IndexAssignStmt(target=expr.target, index=expr.index, value=val, line=expr.line)
        self._consume_optional_semicolon()
        return ExprStmt(expr=expr, line=tok.line)

    def _parse_block(self) -> List[Any]:
        self._expect("LBRACE", "Expected '{' to start block")
        stmts: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            stmts.append(self._parse_statement())
        self._expect("RBRACE", "Expected '}' to close block")
        return stmts

    def _parse_type_annotation(self) -> str:
        tok = self._current()
        if tok.kind in ("EOF", "RBRACE", "LBRACE", "RPAREN", "LPAREN", "COMMA", "EQUAL", "SEMICOLON", "COLON"):
            raise ParseError("Expected type name after ':'", tok)
        base = str(self._advance().value)
        if self._match("LT"):
            args: List[str] = []
            while True:
                args.append(self._parse_type_annotation())
                if not self._match("COMMA"):
                    break
            self._expect("GT", "Expected '>' to close generic type")
            return f"{base}<{','.join(args)}>"
        return base

    def _parse_var_decl(self) -> VarDecl:
        kw = self._advance()  # pakdo
        name_tok = self._expect("IDENT", "Expected variable name after 'pakdo'")
        type_ann: Optional[str] = None
        if self._match("COLON"):
            type_ann = self._parse_type_annotation()
        self._expect("EQUAL", "Expected '=' in variable declaration")
        value = self._parse_expression()
        self._consume_optional_semicolon()
        return VarDecl(name=str(name_tok.value), value=value, line=kw.line, type_ann=type_ann)

    def _parse_func_decl(self) -> FuncDecl:
        kw = self._advance()  # kaam
        name_tok = self._expect("IDENT", "Expected function name after 'kaam'")
        self._expect("LPAREN", "Expected '(' after function name")
        params: List[str] = []
        param_types: Dict[str, Optional[str]] = {}
        if not self._check("RPAREN"):
            while True:
                p = self._expect_param_name()
                p_name = str(p.value)
                params.append(p_name)
                if self._match("COLON"):
                    param_types[p_name] = self._parse_type_annotation()
                if not self._match("COMMA"):
                    break
        self._expect("RPAREN", "Expected ')' after parameters")
        return_type: Optional[str] = None
        if self._match("COLON"):
            return_type = self._parse_type_annotation()
        body = self._parse_block()
        return FuncDecl(
            name=str(name_tok.value),
            params=params,
            body=body,
            line=kw.line,
            param_types=param_types,
            return_type=return_type,
        )

    def _parse_class_decl(self) -> ClassDecl:
        kw = self._advance()  # class
        name_tok = self._expect("IDENT", "Expected class name after 'class'")
        self._expect("LBRACE", "Expected '{' after class name")
        methods: List[FuncDecl] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._check("KAAM"):
                methods.append(self._parse_func_decl())
            else:
                raise ParseError("Expected 'kaam' method declaration inside class", self._current())
        self._expect("RBRACE", "Expected '}' to close class")
        return ClassDecl(name=str(name_tok.value), methods=methods, line=kw.line)

    def _parse_if_stmt(self) -> IfStmt:
        kw = self._advance()  # agar
        condition = self._parse_expression()
        then_body = self._parse_block()
        else_body = None
        if self._match("WARNA"):
            if self._check("AGAR"):
                else_body = [self._parse_if_stmt()]
            else:
                else_body = self._parse_block()
        return IfStmt(condition=condition, then_body=then_body, else_body=else_body, line=kw.line)

    def _parse_while_stmt(self) -> WhileStmt:
        kw = self._advance()  # jabtak
        condition = self._parse_expression()
        body = self._parse_block()
        return WhileStmt(condition=condition, body=body, line=kw.line)

    def _parse_for_in_stmt(self) -> ForInStmt:
        kw = self._advance()  # har
        var_tok = self._expect("IDENT", "Expected loop variable name after 'har'")
        self._expect("MEIN", "Expected 'mein' after loop variable")
        iterable = self._parse_expression()
        body = self._parse_block()
        return ForInStmt(var_name=str(var_tok.value), iterable=iterable, body=body, line=kw.line)

    def _parse_timer_stmt(self) -> TimerStmt:
        kw = self._advance()  # afterDelay or every
        kind = "timeout" if kw.kind == "AFTER_DELAY" else "interval"
        self._expect("LPAREN", f"Expected '(' after '{kw.value}'")
        delay_ms = self._parse_expression()
        self._expect("RPAREN", f"Expected ')' after {kw.value} delay")
        body = self._parse_block()
        return TimerStmt(kind=kind, delay_ms=delay_ms, body=body, line=kw.line)

    def _parse_try_catch(self) -> TryCatchStmt:
        kw = self._advance()  # koshish
        try_body = self._parse_block()
        self._expect("PAKDO_ERROR", "Expected 'pakdo_error' after 'koshish' block")
        err_tok = self._expect("IDENT", "Expected error variable name after 'pakdo_error'")
        catch_body = self._parse_block()
        return TryCatchStmt(
            try_body=try_body,
            error_var=str(err_tok.value),
            catch_body=catch_body,
            line=kw.line,
        )

    def _parse_fetch_stmt(self) -> FetchStmt:
        kw = self._advance()  # fetchData or postData
        is_post = kw.kind == "POST_DATA"
        self._expect("LPAREN", f"Expected '(' after '{kw.value}'")
        url = self._parse_expression()
        body_expr = None
        if is_post:
            self._expect("COMMA", "Expected ',' after URL in postData(url, data, resultVar)")
            body_expr = self._parse_expression()
        self._expect("COMMA", f"Expected ',' before result variable in {kw.value}(...)")
        res_tok = self._expect("IDENT", f"Expected result variable name in {kw.value}(...)")
        self._expect("RPAREN", f"Expected ')' after {kw.value} arguments")
        callback_body = self._parse_block()
        return FetchStmt(
            method="POST" if is_post else "GET",
            url=url,
            body_expr=body_expr,
            result_var=str(res_tok.value),
            callback_body=callback_body,
            line=kw.line,
        )

    def _parse_print_stmt(self) -> PrintStmt:
        kw = self._advance()  # dikhao
        self._expect("LPAREN", "Expected '(' after 'dikhao'")
        expr = self._parse_expression()
        self._expect("RPAREN", "Expected ')' after dikhao argument")
        self._consume_optional_semicolon()
        return PrintStmt(expr=expr, line=kw.line)

    def _parse_return_stmt(self) -> ReturnStmt:
        kw = self._advance()  # bhejo
        if self._check("RBRACE") or self._check("SEMICOLON") or self._check("EOF"):
            self._consume_optional_semicolon()
            return ReturnStmt(value=None, line=kw.line)
        val = self._parse_expression()
        self._consume_optional_semicolon()
        return ReturnStmt(value=val, line=kw.line)

    def _parse_lao_stmt(self) -> LaoStmt:
        kw = self._advance()  # lao
        is_bare = False
        if self._check("STRING"):
            path_tok = self._advance()
            path_val = str(path_tok.value)
        elif self._check("IDENT"):
            mod_tok = self._advance()
            path_val = str(mod_tok.value)
            is_bare = True
        else:
            raise ParseError("Expected file path string or module name after 'lao'", self._current())
        alias: Optional[str] = None
        if self._match("AS"):
            alias_tok = self._expect("IDENT", "Expected alias name after 'as'")
            alias = str(alias_tok.value)
        elif is_bare:
            alias = path_val.split("/")[-1].replace(".ax", "")
        self._consume_optional_semicolon()
        return LaoStmt(path=path_val, line=kw.line, alias=alias, is_bare=is_bare)

    def _parse_export_stmt(self) -> Any:
        from axom.ast_nodes import ExportStmt
        kw = self._advance()  # export / bhejoBahar
        name_tok = self._expect("IDENT", "Expected symbol name after 'export'")
        self._consume_optional_semicolon()
        return ExportStmt(target_name=str(name_tok.value), line=kw.line)

    def _parse_server_route(self) -> Any:
        from axom.ast_nodes import ServerRouteDecl
        kw = self._advance()  # server / seva
        path_tok = self._expect("STRING", "Expected route path string after 'server'")
        self._expect("LBRACE", "Expected '{' after server route path")
        method_aliases = {
            "get": "GET",
            "laao": "GET",
            "post": "POST",
            "bhejodata": "POST",
            "put": "PUT",
            "badlo": "PUT",
            "delete": "DELETE",
            "hatao": "DELETE",
        }
        handlers: Dict[str, Any] = {}
        while not self._check("RBRACE") and not self._check("EOF"):
            m_tok = self._expect("IDENT", "Expected HTTP method (get/post/put/delete) inside server block")
            http_method = method_aliases.get(str(m_tok.value).lower())
            if not http_method:
                raise ParseError(f"Unsupported HTTP method '{m_tok.value}' in server block", m_tok)
            req_param: Optional[str] = None
            if self._match("LPAREN"):
                if not self._check("RPAREN"):
                    p_tok = self._expect_param_name()
                    req_param = str(p_tok.value)
                self._expect("RPAREN", "Expected ')' after handler parameter")
            body = self._parse_block()
            handlers[http_method] = (req_param, body)
        self._expect("RBRACE", "Expected '}' to close server block")
        return ServerRouteDecl(path=str(path_tok.value), handlers=handlers, line=kw.line)

    # --- Web UI Parsing ---

    def _parse_style_decl(self) -> StyleDecl:
        kw = self._advance()  # style
        name_tok = self._expect("IDENT", "Expected style name after 'style'")
        self._expect("LBRACE", "Expected '{' after style name")
        styles: List[Tuple[str, Any]] = []
        hover_styles: List[Tuple[str, Any]] = []
        focus_styles: List[Tuple[str, Any]] = []
        active_styles: List[Tuple[str, Any]] = []
        disabled_styles: List[Tuple[str, Any]] = []
        dark_styles: List[Tuple[str, Any]] = []
        tablet_styles: List[Tuple[str, Any]] = []
        desktop_styles: List[Tuple[str, Any]] = []
        mobile_styles: List[Tuple[str, Any]] = []
        extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._try_parse_extra_css(extra_css):
                continue
            if self._match("HOVER"):
                hover_styles.extend(self._parse_prop_block("hover"))
            elif self._match("FOCUS") or (self._current().kind == "IDENT" and self._current().value in ("focus", "dhyanPar") and self._peek(1).kind == "LBRACE"):
                if self._current().kind == "IDENT":
                    self._advance()
                focus_styles.extend(self._parse_prop_block("focus"))
            elif self._match("ACTIVE") or (self._current().kind == "IDENT" and self._current().value in ("active", "dabteWaqt") and self._peek(1).kind == "LBRACE"):
                if self._current().kind == "IDENT":
                    self._advance()
                active_styles.extend(self._parse_prop_block("active"))
            elif self._match("DISABLED") or (self._current().kind == "IDENT" and self._current().value in ("disabled", "bandPar") and self._peek(1).kind == "LBRACE"):
                if self._current().kind == "IDENT":
                    self._advance()
                disabled_styles.extend(self._parse_prop_block("disabled"))
            elif self._current().kind == "IDENT" and self._current().value in ("dark", "raat") and self._peek(1).kind == "LBRACE":
                self._advance()
                dark_styles.extend(self._parse_prop_block("dark"))
            elif self._current().kind == "IDENT" and self._current().value in ("tablet", "beechScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                tablet_styles.extend(self._parse_prop_block("tablet"))
            elif self._current().kind == "IDENT" and self._current().value in ("desktop", "badaScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                desktop_styles.extend(self._parse_prop_block("desktop"))
            elif self._match("MOBILE"):
                mobile_styles.extend(self._parse_prop_block("mobile"))
            elif (
                self._current().kind == "IDENT"
                and self._current().value in ("zaroori", "kamSeKam", "galatSandesh", "dikhnePar", "aankhDikhao", "kachaBachao")
                and self._peek(1).kind == "EQUAL"
            ):
                v_tok = self._advance()
                self._advance()  # '='
                v_name = str(v_tok.value)
                if v_name == "zaroori":
                    req_flag = self._parse_bool_flag("zaroori")
                elif v_name == "kamSeKam":
                    n_tok = self._expect("NUMBER", "Expected integer after 'kamSeKam ='")
                    min_len_val = int(n_tok.value)
                elif v_name == "galatSandesh":
                    m_tok = self._expect("STRING", "Expected string after 'galatSandesh ='")
                    err_msg_val = str(m_tok.value)
                elif v_name == "dikhnePar":
                    attrs["data-axom-reveal"] = self._parse_expression()
                elif v_name == "aankhDikhao":
                    show_eye_flag = self._parse_bool_flag("aankhDikhao")
                elif v_name == "kachaBachao":
                    auto_save_flag = self._parse_bool_flag("kachaBachao")
                self._consume_optional_semicolon()
            else:
                key_tok = self._expect("IDENT", "Expected style property name")
                self._expect("EQUAL", "Expected '=' after style property")
                styles.append((str(key_tok.value), self._parse_expression()))
                self._consume_optional_semicolon()
        self._expect("RBRACE", "Expected '}' to close style declaration")
        return StyleDecl(
            name=str(name_tok.value),
            styles=styles,
            hover_styles=hover_styles,
            focus_styles=focus_styles,
            active_styles=active_styles,
            disabled_styles=disabled_styles,
            dark_styles=dark_styles,
            tablet_styles=tablet_styles,
            desktop_styles=desktop_styles,
            mobile_styles=mobile_styles,
            extra_css=extra_css,
            line=kw.line,
        )

    def _try_parse_extra_css(self, extra_css: List[Tuple[str, List[Tuple[str, Any]]]]) -> bool:
        tok = self._current()
        if tok.kind != "IDENT":
            return False
        name = str(tok.value)
        simple_map = {
            "before": "::before",
            "pehle": "::before",
            "after": "::after",
            "baad": "::after",
            "placeholder": "::placeholder",
            "halkaText": "::placeholder",
            "firstChild": ":first-child",
            "pehla": ":first-child",
            "lastChild": ":last-child",
            "aakhri": ":last-child",
        }
        if name in simple_map and self._peek(1).kind == "LBRACE":
            self._advance()
            props = self._parse_prop_block(name)
            extra_css.append((simple_map[name], props))
            return True
        if name == "nthChild" and self._peek(1).kind == "LPAREN":
            self._advance()
            self._advance()  # '('
            arg_tok = self._current()
            if arg_tok.kind in ("STRING", "NUMBER"):
                self._advance()
                arg_val = str(arg_tok.value)
            else:
                raise ParseError("Expected string or number inside nthChild(...)", arg_tok)
            self._expect("RPAREN", "Expected ')' after nthChild argument")
            props = self._parse_prop_block("nthChild")
            extra_css.append((f":nth-child({arg_val})", props))
            return True
        if name == "media" and self._peek(1).kind == "LPAREN":
            self._advance()
            self._advance()  # '('
            q_tok = self._expect("STRING", "Expected media query string inside media(...)")
            self._expect("RPAREN", "Expected ')' after media query")
            props = self._parse_prop_block("media")
            extra_css.append((f"@media {q_tok.value}", props))
            return True
        if name in ("container", "supports", "layer") and self._peek(1).kind == "LPAREN":
            self._advance()
            self._advance()  # '('
            q_tok = self._expect("STRING", f"Expected string argument inside {name}(...)")
            self._expect("RPAREN", f"Expected ')' after {name} argument")
            props = self._parse_prop_block(name)
            extra_css.append((f"@{name} {q_tok.value}", props))
            return True
        if name == "selector" and self._peek(1).kind == "LPAREN":
            self._advance()
            self._advance()  # '('
            s_tok = self._expect("STRING", "Expected selector string inside selector(...)")
            self._expect("RPAREN", "Expected ')' after selector argument")
            props = self._parse_prop_block("selector")
            raw_sel = str(s_tok.value).strip()
            suffix = raw_sel if raw_sel.startswith((":", "[")) else f" {raw_sel}"
            extra_css.append((suffix, props))
            return True
        if name == "attr" and self._peek(1).kind == "LPAREN":
            self._advance()
            self._advance()  # '('
            a_tok = self._expect("STRING", "Expected attribute selector string inside attr(...)")
            self._expect("RPAREN", "Expected ')' after attr argument")
            props = self._parse_prop_block("attr")
            extra_css.append((str(a_tok.value).strip(), props))
            return True
        return False

    def _parse_tokens_decl(self) -> TokensDecl:
        kw = self._advance()  # tokens
        props = self._parse_prop_block("tokens")
        return TokensDecl(tokens=props, line=kw.line)

    def _parse_google_font_decl(self) -> GoogleFontDecl:
        kw = self._advance()  # googleFont
        self._expect("LPAREN", "Expected '(' after 'googleFont'")
        fam_tok = self._expect("STRING", "Expected font family string inside googleFont(...)")
        self._expect("RPAREN", "Expected ')' after font family")
        self._consume_optional_semicolon()
        return GoogleFontDecl(family=str(fam_tok.value), line=kw.line)

    def _parse_animate_decl(self) -> AnimateDecl:
        kw = self._advance()  # animate
        name_tok = self._expect("IDENT", "Expected animation name after 'animate'")
        self._expect("LBRACE", "Expected '{' after animation name")
        steps: List[Tuple[str, List[Tuple[str, Any]]]] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._current().kind in ("IDENT", "STRING"):
                raw_step = str(self._advance().value)
                step_name = {"shuru": "from", "ant": "to"}.get(raw_step, raw_step)
            elif self._current().kind == "NUMBER":
                num_tok = self._advance()
                if self._match("PERCENT"):
                    step_name = f"{num_tok.value}%"
                else:
                    step_name = f"{num_tok.value}%"
            else:
                raise ParseError("Expected keyframe step ('from', 'to', or '50%')", self._current())
            props = self._parse_prop_block(step_name)
            steps.append((step_name, props))
        self._expect("RBRACE", "Expected '}' to close animate declaration")
        return AnimateDecl(name=str(name_tok.value), steps=steps, line=kw.line)

    def _parse_prop_block(self, name: str) -> List[Tuple[str, Any]]:
        self._expect("LBRACE", f"Expected '{{' after '{name}'")
        props: List[Tuple[str, Any]] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            key_tok = self._expect("IDENT", f"Expected property name inside '{name}'")
            self._expect("EQUAL", f"Expected '=' after property inside '{name}'")
            props.append((str(key_tok.value), self._parse_expression()))
            self._consume_optional_semicolon()
        self._expect("RBRACE", f"Expected '}}' to close '{name}' block")
        return props

    def _parse_route(self) -> RouteDecl:
        kw = self._advance()  # route
        path_tok = self._expect("STRING", "Expected route path string (e.g. \"/\") after 'route'")
        self._expect("FAT_ARROW", "Expected '=>' after route path")
        page_tok = self._expect("IDENT", "Expected page name after '=>'")
        guard_expr: Optional[Any] = None
        if self._match("GUARD"):
            guard_expr = self._parse_expression()
        self._consume_optional_semicolon()
        return RouteDecl(path=str(path_tok.value), page_name=str(page_tok.value), guard=guard_expr, line=kw.line)

    def _parse_component(self) -> ComponentDecl:
        kw = self._advance()  # component
        name_tok = self._expect("IDENT", "Expected component name after 'component'")
        params: List[str] = []
        param_defaults: Dict[str, Any] = {}
        if self._match("LPAREN"):
            if not self._check("RPAREN"):
                while True:
                    p = self._expect_param_name()
                    p_name = str(p.value)
                    params.append(p_name)
                    if self._match("EQUAL"):
                        param_defaults[p_name] = self._parse_expression()
                    if not self._match("COMMA"):
                        break
            self._expect("RPAREN", "Expected ')' after component parameters")
        self._expect("LBRACE", "Expected '{' after component header")
        states: List[Tuple[str, Any]] = []
        styles: List[Tuple[str, Any]] = []
        on_mount: List[Any] = []
        on_unmount: List[Any] = []
        body: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._check("STATE"):
                self._advance()
                s_tok = self._expect("IDENT", "Expected state variable name after 'stithi'")
                self._expect("EQUAL", "Expected '=' after state variable")
                init_expr = self._parse_expression()
                self._consume_optional_semicolon()
                states.append((str(s_tok.value), init_expr))
            elif self._check("STYLE"):
                styles.extend(self._parse_style_block())
            elif self._check("ON_LOAD") or self._check("MOUNT"):
                self._advance()
                on_mount.extend(self._parse_block())
            elif self._check("UNMOUNT"):
                self._advance()
                on_unmount.extend(self._parse_block())
            else:
                body.append(self._parse_ui_element())
        self._expect("RBRACE", "Expected '}' to close component")
        return ComponentDecl(
            name=str(name_tok.value),
            params=params,
            param_defaults=param_defaults,
            states=states,
            styles=styles,
            on_mount=on_mount,
            on_unmount=on_unmount,
            body=body,
            line=kw.line,
        )

    def _parse_page(self) -> PageNode:
        kw = self._advance()  # page
        name_tok = self._expect("IDENT", "Expected page name after 'page'")
        self._expect("LBRACE", "Expected '{' after page name")

        page = PageNode(name=str(name_tok.value), line=kw.line)
        while not self._check("RBRACE") and not self._check("EOF"):
            tok = self._current()
            if tok.kind == "TITLE":
                self._advance()
                self._expect("EQUAL", "Expected '=' after 'title'")
                title_tok = self._expect("STRING", "Expected string value for page title")
                page.title = str(title_tok.value)
                self._consume_optional_semicolon()
            elif tok.kind == "META":
                self._advance()
                self._expect("LPAREN", "Expected '(' after 'meta'")
                name_tok = self._expect("STRING", "Expected string meta name as first argument to meta()")
                self._expect("COMMA", "Expected ',' between meta name and content")
                content_tok = self._expect("STRING", "Expected string meta content as second argument to meta()")
                self._expect("RPAREN", "Expected ')' after meta arguments")
                page.meta.append((str(name_tok.value), str(content_tok.value)))
                self._consume_optional_semicolon()
            elif tok.kind == "FAVICON":
                self._advance()
                self._expect("EQUAL", "Expected '=' after 'favicon'")
                fav_tok = self._expect("STRING", "Expected string URL for favicon")
                page.favicon = str(fav_tok.value)
                self._consume_optional_semicolon()
            elif tok.kind == "SEO":
                self._advance()
                self._expect("LBRACE", "Expected '{' after 'khojPehchaan'")
                while not self._check("RBRACE") and not self._check("EOF"):
                    k_tok = self._current()
                    if not k_tok.value or not str(k_tok.value).isidentifier():
                        raise ParseError("Expected SEO property name", k_tok)
                    self._advance()
                    self._expect("EQUAL", "Expected '=' after SEO property")
                    k_name = str(k_tok.value)
                    if self._check("SAHI") or self._check("GALAT"):
                        b_tok = self._advance()
                        page.seo[k_name] = b_tok.kind == "SAHI"
                    else:
                        v_tok = self._expect("STRING", f"Expected string or sahi/galat for SEO '{k_name}'")
                        page.seo[k_name] = str(v_tok.value)
                    self._consume_optional_semicolon()
                self._expect("RBRACE", "Expected '}' to close khojPehchaan block")
            elif tok.kind == "STYLE":
                page.styles.extend(self._parse_style_block())
            elif tok.kind == "ON_LOAD":
                self._advance()
                page.on_load = self._parse_block()
            elif tok.kind == "BODY":
                self._advance()
                self._expect("LBRACE", "Expected '{' after 'body'")
                while not self._check("RBRACE") and not self._check("EOF"):
                    page.body.append(self._parse_ui_element())
                self._expect("RBRACE", "Expected '}' to close body")
            else:
                raise ParseError(f"Unexpected token '{tok.value}' inside page block", tok)

        self._expect("RBRACE", "Expected '}' to close page block")
        return page

    def _parse_style_block(self) -> List[Tuple[str, Any]]:
        self._advance()  # style
        self._expect("LBRACE", "Expected '{' after 'style'")
        styles: List[Tuple[str, Any]] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            key_tok = self._expect("IDENT", "Expected style property name")
            self._expect("EQUAL", "Expected '=' after style property")
            val = self._parse_expression()
            styles.append((str(key_tok.value), val))
            self._consume_optional_semicolon()
        self._expect("RBRACE", "Expected '}' to close style block")
        return styles

    def _parse_ui_element(self) -> Any:
        tok = self._current()

        if tok.kind == "HEADING":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'heading'")
            text = self._parse_expression()
            level = 1
            if self._match("COMMA"):
                lvl_tok = self._expect("NUMBER", "Expected heading level (1-6) after ','")
                if not isinstance(lvl_tok.value, int) or not (1 <= lvl_tok.value <= 6):
                    raise ParseError("Heading level must be an integer between 1 and 6", lvl_tok)
                level = lvl_tok.value
            self._expect("RPAREN", "Expected ')' after heading arguments")
            styles: List[Tuple[str, Any]] = []
            attrs: Dict[str, Any] = {}
            if self._check("LBRACE"):
                styles, attrs, extra_level, _, _, _, _ = self._parse_inline_ui_styles(allow_level=True)
                if extra_level is not None:
                    level = extra_level
            return HeadingNode(
                text=text,
                level=level,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "PARAGRAPH":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'paragraph'")
            text = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after paragraph text")
            styles, attrs = self._parse_optional_styles()
            return ParagraphNode(
                text=text,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind in TEXT_STYLE_TAGS:
            self._advance()
            self._expect("LPAREN", f"Expected '(' after '{tok.value}'")
            text = self._parse_expression()
            self._expect("RPAREN", f"Expected ')' after {tok.value} text")
            styles, attrs = self._parse_optional_styles()
            return TextStyleNode(
                tag=TEXT_STYLE_TAGS[tok.kind],
                text=text,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind in VOID_TAGS:
            self._advance()
            self._expect("LPAREN", f"Expected '(' after '{tok.value}'")
            self._expect("RPAREN", f"Expected ')' after '{tok.value}('")
            styles, attrs = self._parse_optional_styles()
            return VoidTagNode(
                tag=VOID_TAGS[tok.kind],
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "BOX" or tok.kind in SEMANTIC_CONTAINER_KINDS:
            self._advance()
            children, styles, attrs, _, _ = self._parse_ui_container_block(str(tok.value))
            if tok.kind == "BOX":
                return BoxNode(
                    children=children,
                    styles=styles,
                    hover_styles=self._last_hover_styles,
                    mobile_styles=self._last_mobile_styles,
                    use_styles=self._last_use_styles,
                    attrs=attrs,
                    line=tok.line,
                )
            return SemanticBoxNode(
                tag=tok.kind.lower(),
                children=children,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "GRID":
            self._advance()
            columns: Any = 2
            gap: Any = "16px"
            if self._match("LPAREN"):
                if not self._check("RPAREN"):
                    columns = self._parse_expression()
                    if self._match("COMMA"):
                        gap = self._parse_expression()
                self._expect("RPAREN", "Expected ')' after grid arguments")
            children, styles, attrs, _, _ = self._parse_ui_container_block("grid")
            return GridNode(
                columns=columns,
                gap=gap,
                children=children,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "MODAL":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'modal'")
            is_open = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after modal condition")
            children, styles, attrs, _, _ = self._parse_ui_container_block("modal")
            return ModalNode(
                is_open=is_open,
                children=children,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "PROGRESS":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'progress'")
            val = self._parse_expression()
            max_val: Any = 100
            if self._match("COMMA"):
                max_val = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after progress arguments")
            styles, attrs = self._parse_optional_styles()
            return ProgressNode(value=val, max_val=max_val, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "SKELETON":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'intezarBox'")
            width: Any = "100%"
            height: Any = "80px"
            if not self._check("RPAREN"):
                width = self._parse_expression()
                if self._match("COMMA"):
                    height = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after intezarBox arguments")
            styles, attrs = self._parse_optional_styles()
            return SkeletonNode(width=width, height=height, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "TAB_BOX":
            self._advance()
            self._expect("LBRACE", "Expected '{' after 'tabBox'")
            tabs: List[TabNode] = []
            styles: List[Tuple[str, Any]] = []
            attrs: Dict[str, Any] = {}
            while not self._check("RBRACE") and not self._check("EOF"):
                if self._check("TAB"):
                    t_kw = self._advance()
                    self._expect("LPAREN", "Expected '(' after 'tab'")
                    t_title = self._parse_expression()
                    self._expect("RPAREN", "Expected ')' after tab title")
                    t_children = self._parse_ui_block("tab")
                    tabs.append(TabNode(title=t_title, children=t_children, line=t_kw.line))
                elif self._check("STYLE"):
                    styles.extend(self._parse_style_block())
                elif self._current().kind in ("ID", "CLASS"):
                    attr_tok = self._advance()
                    self._expect("EQUAL", f"Expected '=' after '{attr_tok.value}'")
                    attrs[attr_tok.kind.lower()] = self._parse_expression()
                    self._consume_optional_semicolon()
                else:
                    raise ParseError("Expected 'tab(...)' inside 'tabBox'", self._current())
            self._expect("RBRACE", "Expected '}' to close 'tabBox'")
            return TabBoxNode(tabs=tabs, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "SLIDER":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'tasveerSlider'")
            imgs = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after tasveerSlider images")
            styles, attrs = self._parse_optional_styles()
            return SliderNode(images=imgs, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "BADGE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'billa'")
            txt = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after billa text")
            styles, attrs = self._parse_optional_styles()
            return BadgeNode(text=txt, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "AVATAR":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'chehra'")
            src = self._parse_expression()
            size: Any = "48px"
            if self._match("COMMA"):
                size = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after chehra arguments")
            styles, attrs = self._parse_optional_styles()
            return AvatarNode(src=src, size=size, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "ACCORDION":
            self._advance()
            self._expect("LBRACE", "Expected '{' after 'sawaalJawaab'")
            items: List[AccordionItemNode] = []
            styles: List[Tuple[str, Any]] = []
            attrs: Dict[str, Any] = {}
            while not self._check("RBRACE") and not self._check("EOF"):
                if self._check("ACCORDION_ITEM"):
                    q_kw = self._advance()
                    self._expect("LPAREN", "Expected '(' after 'sawaal'")
                    q_expr = self._parse_expression()
                    self._expect("RPAREN", "Expected ')' after sawaal question")
                    q_children = self._parse_ui_block("sawaal")
                    items.append(AccordionItemNode(question=q_expr, children=q_children, line=q_kw.line))
                elif self._check("STYLE"):
                    styles.extend(self._parse_style_block())
                elif self._current().kind in ("ID", "CLASS"):
                    attr_tok = self._advance()
                    self._expect("EQUAL", f"Expected '=' after '{attr_tok.value}'")
                    attrs[attr_tok.kind.lower()] = self._parse_expression()
                    self._consume_optional_semicolon()
                else:
                    raise ParseError("Expected 'sawaal(...)' inside 'sawaalJawaab'", self._current())
            self._expect("RBRACE", "Expected '}' to close 'sawaalJawaab'")
            return AccordionNode(items=items, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "MENU_BOX":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'menuBox'")
            label = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after menuBox label")
            children, styles, attrs, _, _ = self._parse_ui_container_block("menuBox")
            return MenuBoxNode(label=label, children=children, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "CODE_BOX":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'codeBox'")
            code_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after codeBox content")
            styles, attrs = self._parse_optional_styles()
            return CodeBoxNode(code=code_expr, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "QR_CODE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'qrBanao'")
            data_expr = self._parse_expression()
            size_expr: Any = "160px"
            if self._match("COMMA"):
                size_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after qrBanao arguments")
            styles, attrs = self._parse_optional_styles()
            return QrNode(data=data_expr, size=size_expr, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "ANIM_COUNTER":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'gintiChalaao'")
            target_expr = self._parse_expression()
            duration_expr: Any = "1.5s"
            if self._match("COMMA"):
                duration_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after gintiChalaao arguments")
            styles, attrs = self._parse_optional_styles()
            return CounterNode(target=target_expr, duration=duration_expr, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "CAMERA_CAPTURE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'photoKheencho'")
            var_tok = self._expect("IDENT", "Expected variable name inside photoKheencho(...)")
            self._expect("RPAREN", "Expected ')' after photoKheencho variable")
            styles, attrs = self._parse_optional_styles()
            return CameraNode(bind_var=str(var_tok.value), styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "SIGNATURE_PAD":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'dastkhatBox'")
            var_tok = self._expect("IDENT", "Expected variable name inside dastkhatBox(...)")
            self._expect("RPAREN", "Expected ')' after dastkhatBox variable")
            styles, attrs = self._parse_optional_styles()
            return SignatureNode(bind_var=str(var_tok.value), styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "DROP_ZONE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'fileDaalo'")
            var_tok = self._expect("IDENT", "Expected variable name inside fileDaalo(...)")
            label_expr: Any = "File yahan chhodo ya click karo"
            if self._match("COMMA"):
                label_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after fileDaalo arguments")
            styles, attrs = self._parse_optional_styles()
            return DropZoneNode(bind_var=str(var_tok.value), label=label_expr, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "COUNTDOWN":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'ulatiGinti'")
            until_expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after ulatiGinti target")
            styles, attrs = self._parse_optional_styles()
            return CountdownNode(until=until_expr, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "STAR_RATING":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'sitareDo'")
            var_tok = self._expect("IDENT", "Expected variable name inside sitareDo(...)")
            max_stars = 5
            if self._match("COMMA"):
                n_tok = self._expect("NUMBER", "Expected number of stars in sitareDo(...)")
                max_stars = int(n_tok.value)
            self._expect("RPAREN", "Expected ')' after sitareDo arguments")
            styles, attrs = self._parse_optional_styles()
            return StarRatingNode(bind_var=str(var_tok.value), max_stars=max_stars, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "FORM":
            self._advance()
            children, styles, attrs, _, on_submit = self._parse_ui_container_block("form", allow_on_submit=True)
            return FormNode(children=children, on_submit=on_submit, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "LIST":
            self._advance()
            ordered = False
            if self._match("LPAREN"):
                if not self._check("RPAREN"):
                    mode_tok = self._expect("STRING", "Expected 'ordered' or 'unordered' in list(...)")
                    if mode_tok.value == "ordered":
                        ordered = True
                    elif mode_tok.value == "unordered":
                        ordered = False
                    else:
                        raise ParseError("Expected 'ordered' or 'unordered' in list(...)", mode_tok)
                self._expect("RPAREN", "Expected ')' after list argument")
            children, styles, attrs, block_ordered, _ = self._parse_ui_container_block("list", allow_ordered=True)
            if block_ordered is not None:
                ordered = block_ordered
            return ListNode(ordered=ordered, children=children, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "ITEM":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'item'")
            text = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after item text")
            styles, attrs = self._parse_optional_styles()
            return ListItemNode(text=text, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "TABLE":
            self._advance()
            children, styles, attrs, _, _ = self._parse_ui_container_block("table")
            return TableNode(children=children, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "ROW":
            self._advance()
            children, styles, attrs, _, _ = self._parse_ui_container_block("row")
            return TableRowNode(children=children, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind in ("HEADER_CELL", "CELL"):
            is_header = tok.kind == "HEADER_CELL"
            self._advance()
            self._expect("LPAREN", f"Expected '(' after '{tok.value}'")
            text = self._parse_expression()
            self._expect("RPAREN", f"Expected ')' after {tok.value} text")
            styles, attrs = self._parse_optional_styles()
            return TableCellNode(text=text, is_header=is_header, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind in ("VIDEO", "AUDIO", "IFRAME"):
            tag = tok.kind.lower()
            self._advance()
            self._expect("LPAREN", f"Expected '(' after '{tag}'")
            src = self._parse_expression()
            title = None
            if tok.kind == "IFRAME" and self._match("COMMA"):
                title = self._parse_expression()
            self._expect("RPAREN", f"Expected ')' after {tag} arguments")
            styles, attrs, _, controls, _, _, _ = (
                self._parse_inline_ui_styles(allow_controls=True)
                if self._check("LBRACE")
                else ([], {}, None, True, None, [], [])
            )
            return MediaNode(
                tag=tag,
                src=src,
                title=title,
                controls=controls,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "CANVAS":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'canvas'")
            width = None
            height = None
            if not self._check("RPAREN"):
                width = self._parse_expression()
                if self._match("COMMA"):
                    height = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after canvas arguments")
            styles, attrs = self._parse_optional_styles()
            return CanvasNode(width=width, height=height, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "SVG":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'svg'")
            content = self._parse_expression()
            width = None
            height = None
            if self._match("COMMA"):
                width = self._parse_expression()
                if self._match("COMMA"):
                    height = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after svg arguments")
            styles, attrs = self._parse_optional_styles()
            view_box = attrs.pop("viewBox", None)
            return SvgNode(
                content=content,
                width=width,
                height=height,
                view_box=view_box,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "BUTTON":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'button'")
            label = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after button label")
            on_click: List[Any] = []
            styles: List[Tuple[str, Any]] = []
            attrs: Dict[str, Any] = {}
            use_styles: List[str] = []
            hover_styles: List[Tuple[str, Any]] = []
            focus_styles: List[Tuple[str, Any]] = []
            active_styles: List[Tuple[str, Any]] = []
            disabled_styles: List[Tuple[str, Any]] = []
            dark_styles: List[Tuple[str, Any]] = []
            tablet_styles: List[Tuple[str, Any]] = []
            desktop_styles: List[Tuple[str, Any]] = []
            mobile_styles: List[Tuple[str, Any]] = []
            extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = []
            if self._check("LBRACE"):
                self._advance()
                while not self._check("RBRACE") and not self._check("EOF"):
                    if self._try_parse_extra_css(extra_css):
                        continue
                    if self._check("STYLE"):
                        styles.extend(self._parse_style_block())
                    elif self._match("USE"):
                        use_tok = self._expect("IDENT", "Expected style name after 'use'")
                        use_styles.append(str(use_tok.value))
                        self._consume_optional_semicolon()
                    elif self._match("HOVER"):
                        hover_styles.extend(self._parse_prop_block("hover"))
                    elif self._current().kind == "IDENT" and self._current().value in ("focus", "dhyanPar") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        focus_styles.extend(self._parse_prop_block("focus"))
                    elif self._current().kind == "IDENT" and self._current().value in ("active", "dabteWaqt") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        active_styles.extend(self._parse_prop_block("active"))
                    elif self._current().kind == "IDENT" and self._current().value in ("disabled", "bandPar") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        disabled_styles.extend(self._parse_prop_block("disabled"))
                    elif self._current().kind == "IDENT" and self._current().value in ("dark", "raat") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        dark_styles.extend(self._parse_prop_block("dark"))
                    elif self._current().kind == "IDENT" and self._current().value in ("tablet", "beechScreen") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        tablet_styles.extend(self._parse_prop_block("tablet"))
                    elif self._current().kind == "IDENT" and self._current().value in ("desktop", "badaScreen") and self._peek(1).kind == "LBRACE":
                        self._advance()
                        desktop_styles.extend(self._parse_prop_block("desktop"))
                    elif self._match("MOBILE"):
                        mobile_styles.extend(self._parse_prop_block("mobile"))
                    elif self._match("TOOLTIP"):
                        self._expect("EQUAL", "Expected '=' after 'tooltip'")
                        attrs["title"] = self._parse_expression()
                        self._consume_optional_semicolon()
                    elif self._check("ON_CLICK"):
                        self._advance()
                        on_click = self._parse_block()
                    elif self._current().kind in ("ID", "CLASS"):
                        attr_tok = self._advance()
                        self._expect("EQUAL", f"Expected '=' after '{attr_tok.value}'")
                        attrs[attr_tok.kind.lower()] = self._parse_expression()
                        self._consume_optional_semicolon()
                    elif self._current().kind == "IDENT" and self._peek(1).kind == "EQUAL":
                        key_tok = self._advance()
                        self._advance()  # '='
                        key_name = str(key_tok.value)
                        val = self._parse_expression()
                        if key_name.startswith(("aria_", "data_")):
                            attrs[key_name.replace("_", "-")] = val
                        else:
                            styles.append((key_name, val))
                        self._consume_optional_semicolon()
                    else:
                        raise ParseError(
                            f"Unexpected '{self._current().value}' inside button block",
                            self._current(),
                        )
                self._expect("RBRACE", "Expected '}' to close button block")
            return ButtonNode(
                label=label,
                on_click=on_click,
                styles=styles,
                hover_styles=hover_styles,
                focus_styles=focus_styles,
                active_styles=active_styles,
                disabled_styles=disabled_styles,
                dark_styles=dark_styles,
                tablet_styles=tablet_styles,
                desktop_styles=desktop_styles,
                mobile_styles=mobile_styles,
                extra_css=extra_css,
                use_styles=use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "INPUT":
            self._advance()
            bind_var, placeholder = self._parse_bound_placeholder("input", tok)
            has_block = self._check("LBRACE")
            styles, attrs, _, _, input_type, on_change, on_key_press = (
                self._parse_inline_ui_styles(
                    allow_type=True,
                    allow_on_change=True,
                    allow_on_key_press=True,
                )
                if has_block
                else ([], {}, None, True, None, [], [])
            )
            req_v, min_v, err_v = self._last_validation if has_block else (False, None, None)
            return InputNode(
                placeholder=placeholder,
                bind_var=bind_var,
                input_type=input_type or "text",
                on_change=on_change,
                on_key_press=on_key_press,
                required=req_v,
                min_len=min_v,
                error_msg=err_v,
                show_eye=self._last_show_eye if has_block else False,
                auto_save=self._last_auto_save if has_block else False,
                styles=styles,
                hover_styles=self._last_hover_styles if has_block else [],
                focus_styles=self._last_focus_styles if has_block else [],
                active_styles=self._last_active_styles if has_block else [],
                disabled_styles=self._last_disabled_styles if has_block else [],
                mobile_styles=self._last_mobile_styles if has_block else [],
                extra_css=self._last_extra_css if has_block else [],
                use_styles=self._last_use_styles if has_block else [],
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "LABEL":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'label'")
            text = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after label text")
            styles, attrs = self._parse_optional_styles()
            return LabelNode(text=text, styles=styles, attrs=attrs, line=tok.line)

        if tok.kind == "TEXTAREA":
            self._advance()
            bind_var, placeholder = self._parse_bound_placeholder("textarea", tok)
            has_block = self._check("LBRACE")
            styles, attrs, _, _, _, on_change, on_key_press = (
                self._parse_inline_ui_styles(
                    allow_on_change=True,
                    allow_on_key_press=True,
                )
                if has_block
                else ([], {}, None, True, None, [], [])
            )
            req_v, min_v, err_v = self._last_validation if has_block else (False, None, None)
            return TextareaNode(
                placeholder=placeholder,
                bind_var=bind_var,
                on_change=on_change,
                on_key_press=on_key_press,
                required=req_v,
                min_len=min_v,
                error_msg=err_v,
                show_eye=self._last_show_eye if has_block else False,
                auto_save=self._last_auto_save if has_block else False,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "SELECT":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'select'")
            var_tok = self._expect("IDENT", "First argument to select(var, options) must be a variable name")
            self._expect("COMMA", "Expected ',' between select variable and options")
            options = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after select arguments")
            styles, attrs, _, _, _, on_change, _ = (
                self._parse_inline_ui_styles(allow_on_change=True)
                if self._check("LBRACE")
                else ([], {}, None, True, None, [], [])
            )
            return SelectNode(
                bind_var=str(var_tok.value),
                options=options,
                on_change=on_change,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "CHECKBOX":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'checkbox'")
            var_tok = self._expect("IDENT", "First argument to checkbox(var, label) must be a variable name")
            self._expect("COMMA", "Expected ',' between checkbox variable and label")
            label = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after checkbox arguments")
            styles, attrs, _, _, _, on_change, _ = (
                self._parse_inline_ui_styles(allow_on_change=True)
                if self._check("LBRACE")
                else ([], {}, None, True, None, [], [])
            )
            return CheckboxNode(
                bind_var=str(var_tok.value),
                label=label,
                on_change=on_change,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "RADIO":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'radio'")
            var_tok = self._expect("IDENT", "First argument to radio(var, value, label) must be a variable name")
            self._expect("COMMA", "Expected ',' after radio variable")
            value = self._parse_expression()
            self._expect("COMMA", "Expected ',' between radio value and label")
            label = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after radio arguments")
            styles, attrs = self._parse_optional_styles()
            return RadioNode(
                bind_var=str(var_tok.value),
                value=value,
                label=label,
                styles=styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "IMAGE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'image'")
            src = self._parse_expression()
            alt = None
            if self._match("COMMA"):
                alt = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after image arguments")
            styles, attrs = self._parse_optional_styles()
            return ImageNode(
                src=src,
                alt=alt,
                styles=styles,
                hover_styles=self._last_hover_styles,
                focus_styles=self._last_focus_styles,
                active_styles=self._last_active_styles,
                disabled_styles=self._last_disabled_styles,
                dark_styles=self._last_dark_styles,
                tablet_styles=self._last_tablet_styles,
                desktop_styles=self._last_desktop_styles,
                mobile_styles=self._last_mobile_styles,
                extra_css=self._last_extra_css,
                use_styles=self._last_use_styles,
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "LINK":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'link'")
            label = self._parse_expression()
            self._expect("COMMA", "Expected ',' between link label and URL")
            href = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after link arguments")
            has_block = self._check("LBRACE")
            styles, attrs, _, _, _, _, _ = (
                self._parse_inline_ui_styles(allow_target=True)
                if has_block
                else ([], {}, None, True, None, [], [])
            )
            return LinkNode(
                label=label,
                href=href,
                styles=styles,
                hover_styles=self._last_hover_styles if has_block else [],
                focus_styles=self._last_focus_styles if has_block else [],
                active_styles=self._last_active_styles if has_block else [],
                disabled_styles=self._last_disabled_styles if has_block else [],
                dark_styles=self._last_dark_styles if has_block else [],
                tablet_styles=self._last_tablet_styles if has_block else [],
                desktop_styles=self._last_desktop_styles if has_block else [],
                mobile_styles=self._last_mobile_styles if has_block else [],
                extra_css=self._last_extra_css if has_block else [],
                use_styles=self._last_use_styles if has_block else [],
                attrs=attrs,
                line=tok.line,
            )

        if tok.kind == "AGAR":
            return self._parse_ui_if()

        if tok.kind == "HAR":
            self._advance()
            var_tok = self._expect("IDENT", "Expected loop variable name after 'har'")
            self._expect("MEIN", "Expected 'mein' after loop variable")
            iterable = self._parse_expression()
            self._expect("LBRACE", "Expected '{' to start UI loop block")
            loop_body: List[Any] = []
            while not self._check("RBRACE") and not self._check("EOF"):
                loop_body.append(self._parse_ui_element())
            self._expect("RBRACE", "Expected '}' to close UI loop block")
            return UIForInNode(var_name=str(var_tok.value), iterable=iterable, body=loop_body, line=tok.line)

        if tok.kind == "SLOT":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'andar'")
            self._expect("RPAREN", "Expected ')' after 'andar('")
            return SlotNode(line=tok.line)

        if tok.kind == "IDENT":
            name_tok = self._advance()
            self._expect("LPAREN", f"Expected '(' after component '{name_tok.value}'")
            args: List[Any] = []
            if not self._check("RPAREN"):
                while True:
                    args.append(self._parse_expression())
                    if not self._match("COMMA"):
                        break
            self._expect("RPAREN", "Expected ')' after component arguments")
            children: List[Any] = []
            if self._match("LBRACE"):
                while not self._check("RBRACE") and not self._check("EOF"):
                    children.append(self._parse_ui_element())
                self._expect("RBRACE", "Expected '}' to close component children block")
            return ComponentCallNode(name=str(name_tok.value), args=args, children=children, line=name_tok.line)

        raise ParseError(f"Expected UI element (heading, paragraph, box, button, input, image, link), got '{tok.value}'", tok)

    def _parse_bool_flag(self, flag_name: str) -> bool:
        if self._match("SAHI"):
            return True
        if self._match("GALAT"):
            return False
        raise ParseError(f"Expected 'sahi' or 'galat' after '{flag_name} ='", self._current())

    def _parse_bound_placeholder(self, elem_name: str, tok: Token) -> Tuple[Optional[str], Any]:
        self._expect("LPAREN", f"Expected '(' after '{elem_name}'")
        first = self._parse_expression()
        bind_var: Optional[str] = None
        placeholder: Any = first
        if self._match("COMMA"):
            if not isinstance(first, Identifier):
                raise ParseError(f"First argument to {elem_name}(var, placeholder) must be a variable name", tok)
            bind_var = first.name
            placeholder = self._parse_expression()
        self._expect("RPAREN", f"Expected ')' after {elem_name} arguments")
        return bind_var, placeholder

    def _parse_ui_block(self, context: str) -> List[Any]:
        self._expect("LBRACE", f"Expected '{{' to start {context}")
        elements: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            elements.append(self._parse_ui_element())
        self._expect("RBRACE", f"Expected '}}' to close {context}")
        return elements

    def _parse_ui_if(self) -> UIIfNode:
        kw = self._advance()  # agar
        condition = self._parse_expression()
        then_body = self._parse_ui_block("UI conditional block")
        else_body: Optional[List[Any]] = None
        if self._match("WARNA"):
            if self._check("AGAR"):
                else_body = [self._parse_ui_if()]
            else:
                else_body = self._parse_ui_block("UI else block")
        return UIIfNode(condition=condition, then_body=then_body, else_body=else_body, line=kw.line)

    def _parse_optional_styles(self) -> Tuple[List[Tuple[str, Any]], Dict[str, Any]]:
        if not self._check("LBRACE"):
            self._last_use_styles = []
            self._last_hover_styles = []
            self._last_focus_styles = []
            self._last_active_styles = []
            self._last_disabled_styles = []
            self._last_dark_styles = []
            self._last_tablet_styles = []
            self._last_desktop_styles = []
            self._last_mobile_styles = []
            self._last_extra_css = []
            return [], {}
        styles, attrs, _, _, _, _, _ = self._parse_inline_ui_styles()
        return styles, attrs

    def _parse_ui_container_block(
        self, tag_name: str, allow_ordered: bool = False, allow_on_submit: bool = False
    ) -> Tuple[List[Any], List[Tuple[str, Any]], Dict[str, Any], Optional[bool], List[Any]]:
        self._expect("LBRACE", f"Expected '{{' after '{tag_name}'")
        children: List[Any] = []
        styles: List[Tuple[str, Any]] = []
        attrs: Dict[str, Any] = {}
        use_styles: List[str] = []
        hover_styles: List[Tuple[str, Any]] = []
        focus_styles: List[Tuple[str, Any]] = []
        active_styles: List[Tuple[str, Any]] = []
        disabled_styles: List[Tuple[str, Any]] = []
        dark_styles: List[Tuple[str, Any]] = []
        tablet_styles: List[Tuple[str, Any]] = []
        desktop_styles: List[Tuple[str, Any]] = []
        mobile_styles: List[Tuple[str, Any]] = []
        extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = []
        ordered: Optional[bool] = None
        on_submit: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._try_parse_extra_css(extra_css):
                continue
            if self._check("STYLE"):
                styles.extend(self._parse_style_block())
            elif self._match("USE"):
                use_tok = self._expect("IDENT", "Expected style name after 'use'")
                use_styles.append(str(use_tok.value))
                self._consume_optional_semicolon()
            elif self._match("HOVER"):
                hover_styles.extend(self._parse_prop_block("hover"))
            elif self._current().kind == "IDENT" and self._current().value in ("focus", "dhyanPar") and self._peek(1).kind == "LBRACE":
                self._advance()
                focus_styles.extend(self._parse_prop_block("focus"))
            elif self._current().kind == "IDENT" and self._current().value in ("active", "dabteWaqt") and self._peek(1).kind == "LBRACE":
                self._advance()
                active_styles.extend(self._parse_prop_block("active"))
            elif self._current().kind == "IDENT" and self._current().value in ("disabled", "bandPar") and self._peek(1).kind == "LBRACE":
                self._advance()
                disabled_styles.extend(self._parse_prop_block("disabled"))
            elif self._current().kind == "IDENT" and self._current().value in ("dark", "raat") and self._peek(1).kind == "LBRACE":
                self._advance()
                dark_styles.extend(self._parse_prop_block("dark"))
            elif self._current().kind == "IDENT" and self._current().value in ("tablet", "beechScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                tablet_styles.extend(self._parse_prop_block("tablet"))
            elif self._current().kind == "IDENT" and self._current().value in ("desktop", "badaScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                desktop_styles.extend(self._parse_prop_block("desktop"))
            elif self._match("MOBILE"):
                mobile_styles.extend(self._parse_prop_block("mobile"))
            elif self._match("TOOLTIP"):
                self._expect("EQUAL", "Expected '=' after 'tooltip'")
                attrs["title"] = self._parse_expression()
                self._consume_optional_semicolon()
            elif allow_on_submit and self._check("ON_SUBMIT"):
                self._advance()
                on_submit = self._parse_block()
            elif self._current().kind in ("ID", "CLASS"):
                attr_tok = self._advance()
                self._expect("EQUAL", f"Expected '=' after '{attr_tok.value}'")
                attrs[attr_tok.kind.lower()] = self._parse_expression()
                self._consume_optional_semicolon()
            elif (
                allow_ordered
                and self._current().kind == "IDENT"
                and self._current().value == "ordered"
                and self._peek(1).kind == "EQUAL"
            ):
                self._advance()  # 'ordered'
                self._advance()  # '='
                ordered = self._parse_bool_flag("ordered")
                self._consume_optional_semicolon()
            elif self._current().kind == "IDENT" and self._peek(1).kind == "EQUAL":
                key_tok = self._advance()
                self._advance()  # '='
                key_name = str(key_tok.value)
                val = self._parse_expression()
                if key_name == "dikhnePar":
                    attrs["data-axom-reveal"] = val
                elif key_name.startswith(("aria_", "data_")):
                    attrs[key_name.replace("_", "-")] = val
                else:
                    styles.append((key_name, val))
                self._consume_optional_semicolon()
            else:
                children.append(self._parse_ui_element())
        self._expect("RBRACE", f"Expected '}}' to close {tag_name}")
        self._last_use_styles = use_styles
        self._last_hover_styles = hover_styles
        self._last_focus_styles = focus_styles
        self._last_active_styles = active_styles
        self._last_disabled_styles = disabled_styles
        self._last_dark_styles = dark_styles
        self._last_tablet_styles = tablet_styles
        self._last_desktop_styles = desktop_styles
        self._last_mobile_styles = mobile_styles
        self._last_extra_css = extra_css
        return children, styles, attrs, ordered, on_submit

    def _parse_inline_ui_styles(
        self,
        allow_level: bool = False,
        allow_target: bool = False,
        allow_controls: bool = False,
        allow_type: bool = False,
        allow_on_change: bool = False,
        allow_on_key_press: bool = False,
    ) -> Tuple[List[Tuple[str, Any]], Dict[str, Any], Optional[int], bool, Optional[str], List[Any], List[Any]]:
        self._advance()  # '{'
        styles: List[Tuple[str, Any]] = []
        attrs: Dict[str, Any] = {}
        use_styles: List[str] = []
        hover_styles: List[Tuple[str, Any]] = []
        focus_styles: List[Tuple[str, Any]] = []
        active_styles: List[Tuple[str, Any]] = []
        disabled_styles: List[Tuple[str, Any]] = []
        dark_styles: List[Tuple[str, Any]] = []
        tablet_styles: List[Tuple[str, Any]] = []
        desktop_styles: List[Tuple[str, Any]] = []
        mobile_styles: List[Tuple[str, Any]] = []
        extra_css: List[Tuple[str, List[Tuple[str, Any]]]] = []
        level: Optional[int] = None
        controls: bool = True
        input_type: Optional[str] = None
        on_change: List[Any] = []
        on_key_press: List[Any] = []
        req_flag: bool = False
        min_len_val: Optional[int] = None
        err_msg_val: Optional[str] = None
        show_eye_flag: bool = False
        auto_save_flag: bool = False
        allowed_attrs = ("ID", "CLASS", "TARGET") if allow_target else ("ID", "CLASS")
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._try_parse_extra_css(extra_css):
                continue
            if self._check("STYLE"):
                styles.extend(self._parse_style_block())
            elif self._match("USE"):
                use_tok = self._expect("IDENT", "Expected style name after 'use'")
                use_styles.append(str(use_tok.value))
                self._consume_optional_semicolon()
            elif self._match("HOVER"):
                hover_styles.extend(self._parse_prop_block("hover"))
            elif self._current().kind == "IDENT" and self._current().value in ("focus", "dhyanPar") and self._peek(1).kind == "LBRACE":
                self._advance()
                focus_styles.extend(self._parse_prop_block("focus"))
            elif self._current().kind == "IDENT" and self._current().value in ("active", "dabteWaqt") and self._peek(1).kind == "LBRACE":
                self._advance()
                active_styles.extend(self._parse_prop_block("active"))
            elif self._current().kind == "IDENT" and self._current().value in ("disabled", "bandPar") and self._peek(1).kind == "LBRACE":
                self._advance()
                disabled_styles.extend(self._parse_prop_block("disabled"))
            elif self._current().kind == "IDENT" and self._current().value in ("dark", "raat") and self._peek(1).kind == "LBRACE":
                self._advance()
                dark_styles.extend(self._parse_prop_block("dark"))
            elif self._current().kind == "IDENT" and self._current().value in ("tablet", "beechScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                tablet_styles.extend(self._parse_prop_block("tablet"))
            elif self._current().kind == "IDENT" and self._current().value in ("desktop", "badaScreen") and self._peek(1).kind == "LBRACE":
                self._advance()
                desktop_styles.extend(self._parse_prop_block("desktop"))
            elif self._match("MOBILE"):
                mobile_styles.extend(self._parse_prop_block("mobile"))
            elif self._match("TOOLTIP"):
                self._expect("EQUAL", "Expected '=' after 'tooltip'")
                attrs["title"] = self._parse_expression()
                self._consume_optional_semicolon()
            elif allow_on_change and self._check("ON_CHANGE"):
                self._advance()
                on_change = self._parse_block()
            elif allow_on_key_press and self._check("ON_KEY_PRESS"):
                self._advance()
                on_key_press = self._parse_block()
            elif self._current().kind in allowed_attrs:
                attr_tok = self._advance()
                self._expect("EQUAL", f"Expected '=' after '{attr_tok.value}'")
                attrs[attr_tok.kind.lower()] = self._parse_expression()
                self._consume_optional_semicolon()
            elif allow_level and self._check("LEVEL"):
                self._advance()
                self._expect("EQUAL", "Expected '=' after 'level'")
                lvl_tok = self._expect("NUMBER", "Expected heading level (1-6) after 'level ='")
                if not isinstance(lvl_tok.value, int) or not (1 <= lvl_tok.value <= 6):
                    raise ParseError("Heading level must be an integer between 1 and 6", lvl_tok)
                level = lvl_tok.value
                self._consume_optional_semicolon()
            elif (
                allow_controls
                and self._current().kind == "IDENT"
                and self._current().value == "controls"
                and self._peek(1).kind == "EQUAL"
            ):
                self._advance()  # 'controls'
                self._advance()  # '='
                controls = self._parse_bool_flag("controls")
                self._consume_optional_semicolon()
            elif (
                allow_type
                and self._current().kind == "IDENT"
                and self._current().value == "type"
                and self._peek(1).kind == "EQUAL"
            ):
                self._advance()  # 'type'
                self._advance()  # '='
                type_tok = self._expect("STRING", "Expected string literal after 'type ='")
                input_type = str(type_tok.value)
                self._consume_optional_semicolon()
            elif (
                self._current().kind == "IDENT"
                and self._current().value in ("zaroori", "kamSeKam", "galatSandesh", "dikhnePar", "aankhDikhao", "kachaBachao")
                and self._peek(1).kind == "EQUAL"
            ):
                v_tok = self._advance()
                self._advance()  # '='
                v_name = str(v_tok.value)
                if v_name == "zaroori":
                    req_flag = self._parse_bool_flag("zaroori")
                elif v_name == "kamSeKam":
                    n_tok = self._expect("NUMBER", "Expected integer after 'kamSeKam ='")
                    min_len_val = int(n_tok.value)
                elif v_name == "galatSandesh":
                    m_tok = self._expect("STRING", "Expected string after 'galatSandesh ='")
                    err_msg_val = str(m_tok.value)
                elif v_name == "dikhnePar":
                    attrs["data-axom-reveal"] = self._parse_expression()
                elif v_name == "aankhDikhao":
                    show_eye_flag = self._parse_bool_flag("aankhDikhao")
                elif v_name == "kachaBachao":
                    auto_save_flag = self._parse_bool_flag("kachaBachao")
                self._consume_optional_semicolon()
            else:
                key_tok = self._expect("IDENT", "Expected style property name")
                self._expect("EQUAL", "Expected '=' after style property")
                key_name = str(key_tok.value)
                val = self._parse_expression()
                if key_name.startswith(("aria_", "data_")) or key_name == "viewBox":
                    attrs[key_name.replace("_", "-") if key_name.startswith(("aria_", "data_")) else key_name] = val
                else:
                    styles.append((key_name, val))
                self._consume_optional_semicolon()
        self._expect("RBRACE", "Expected '}' to close style block")
        self._last_use_styles = use_styles
        self._last_hover_styles = hover_styles
        self._last_focus_styles = focus_styles
        self._last_active_styles = active_styles
        self._last_disabled_styles = disabled_styles
        self._last_dark_styles = dark_styles
        self._last_tablet_styles = tablet_styles
        self._last_desktop_styles = desktop_styles
        self._last_mobile_styles = mobile_styles
        self._last_extra_css = extra_css
        self._last_validation = (req_flag, min_len_val, err_msg_val)
        self._last_show_eye = show_eye_flag
        self._last_auto_save = auto_save_flag
        return styles, attrs, level, controls, input_type, on_change, on_key_press

    # --- Expressions (Precedence Climbing) ---

    def _parse_expression(self) -> Any:
        return self._parse_or()

    def _parse_or(self) -> Any:
        expr = self._parse_and()
        while self._match("OR"):
            right = self._parse_and()
            expr = BinaryOp(left=expr, op="or", right=right, line=expr.line)
        return expr

    def _parse_and(self) -> Any:
        expr = self._parse_equality()
        while self._match("AND"):
            right = self._parse_equality()
            expr = BinaryOp(left=expr, op="and", right=right, line=expr.line)
        return expr

    def _parse_equality(self) -> Any:
        expr = self._parse_comparison()
        while tok := self._match("EQ_EQ", "BANG_EQ"):
            right = self._parse_comparison()
            expr = BinaryOp(left=expr, op=str(tok.value), right=right, line=tok.line)
        return expr

    def _parse_comparison(self) -> Any:
        expr = self._parse_term()
        while tok := self._match("GT", "GT_EQ", "LT", "LT_EQ"):
            right = self._parse_term()
            expr = BinaryOp(left=expr, op=str(tok.value), right=right, line=tok.line)
        return expr

    def _parse_term(self) -> Any:
        expr = self._parse_factor()
        while tok := self._match("PLUS", "MINUS"):
            right = self._parse_factor()
            expr = BinaryOp(left=expr, op=str(tok.value), right=right, line=tok.line)
        return expr

    def _parse_factor(self) -> Any:
        expr = self._parse_unary()
        while tok := self._match("STAR", "SLASH", "PERCENT"):
            right = self._parse_unary()
            expr = BinaryOp(left=expr, op=str(tok.value), right=right, line=tok.line)
        return expr

    def _parse_unary(self) -> Any:
        if tok := self._match("MINUS", "NOT", "BANG"):
            operand = self._parse_unary()
            op = "not" if tok.kind in ("NOT", "BANG") else "-"
            return UnaryOp(op=op, operand=operand, line=tok.line)
        return self._parse_postfix()

    def _parse_postfix(self) -> Any:
        expr = self._parse_primary()
        while True:
            if self._match("LBRACKET"):
                idx = self._parse_expression()
                self._expect("RBRACKET", "Expected ']' after index")
                expr = IndexExpr(target=expr, index=idx, line=expr.line)
            elif self._match("DOT"):
                mem_tok = self._current()
                if mem_tok.kind != "EOF" and isinstance(mem_tok.value, str) and (mem_tok.value.replace("_", "").isalnum()):
                    self._advance()
                else:
                    raise ParseError("Expected property or method name after '.'", mem_tok)
                if self._match("LPAREN"):
                    args: List[Any] = []
                    if not self._check("RPAREN"):
                        while True:
                            args.append(self._parse_expression())
                            if not self._match("COMMA"):
                                break
                    self._expect("RPAREN", "Expected ')' after method arguments")
                    expr = MethodCallExpr(target=expr, method=str(mem_tok.value), args=args, line=mem_tok.line)
                else:
                    expr = MemberExpr(target=expr, name=str(mem_tok.value), line=mem_tok.line)
            else:
                break
        return expr

    def _parse_primary(self) -> Any:
        tok = self._current()

        if tok.kind == "NUMBER":
            self._advance()
            return Literal(value=tok.value, line=tok.line)
        if tok.kind == "STRING":
            self._advance()
            return Literal(value=tok.value, line=tok.line)
        if tok.kind == "SAHI":
            self._advance()
            return Literal(value=True, line=tok.line)
        if tok.kind == "GALAT":
            self._advance()
            return Literal(value=False, line=tok.line)
        if tok.kind == "KHALI":
            self._advance()
            return Literal(value=None, line=tok.line)
        if tok.kind == "YEH":
            self._advance()
            return Identifier(name="yeh", line=tok.line)
        if tok.kind == "NAYA":
            self._advance()
            cls_tok = self._expect("IDENT", "Expected class name after 'naya'")
            self._expect("LPAREN", "Expected '(' after class name")
            args: List[Any] = []
            if not self._check("RPAREN"):
                while True:
                    args.append(self._parse_expression())
                    if not self._match("COMMA"):
                        break
            self._expect("RPAREN", "Expected ')' after constructor arguments")
            return NewExpr(class_name=str(cls_tok.value), args=args, line=tok.line)

        if tok.kind == "LABEL" and self._peek(1).kind != "LPAREN":
            self._advance()
            return Identifier(name=str(tok.value), line=tok.line)

        if tok.kind == "IDENT":
            self._advance()
            if self._match("LPAREN"):
                args: List[Any] = []
                if not self._check("RPAREN"):
                    while True:
                        args.append(self._parse_expression())
                        if not self._match("COMMA"):
                            break
                self._expect("RPAREN", "Expected ')' after function arguments")
                return CallExpr(callee=str(tok.value), args=args, line=tok.line)
            return Identifier(name=str(tok.value), line=tok.line)

        if tok.kind == "LPAREN":
            self._advance()
            expr = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after expression")
            return expr

        if tok.kind == "LBRACKET":
            self._advance()
            elements: List[Any] = []
            if not self._check("RBRACKET"):
                while True:
                    elements.append(self._parse_expression())
                    if not self._match("COMMA"):
                        break
            self._expect("RBRACKET", "Expected ']' to close list")
            return ListLiteral(elements=elements, line=tok.line)

        if tok.kind == "LBRACE":
            self._advance()
            entries: List[Tuple[Any, Any]] = []
            if not self._check("RBRACE"):
                while True:
                    key_tok = self._current()
                    if key_tok.kind in ("STRING", "IDENT"):
                        self._advance()
                        key_expr = Literal(value=str(key_tok.value), line=key_tok.line)
                    else:
                        raise ParseError("Expected string or identifier key in map literal", key_tok)
                    self._expect("COLON", "Expected ':' after map key")
                    val_expr = self._parse_expression()
                    entries.append((key_expr, val_expr))
                    if not self._match("COMMA"):
                        break
            self._expect("RBRACE", "Expected '}' to close map literal")
            return MapLiteral(entries=entries, line=tok.line)

        raise ParseError(f"Unexpected token '{tok.value}' in expression", tok)
