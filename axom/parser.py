"""Recursive descent parser for AXOM LANG v0.1."""

from typing import Any, List, Optional, Tuple
from axom.lexer import Token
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


class ParseError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"[Line {token.line}, Col {token.column}] Syntax Error: {message}")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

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
        if tok.kind == "ROUTE":
            return self._parse_route()
        if tok.kind == "COMPONENT":
            return self._parse_component()
        if tok.kind == "PAKDO":
            return self._parse_var_decl()
        if tok.kind == "KAAM":
            return self._parse_func_decl()
        if tok.kind == "AGAR":
            return self._parse_if_stmt()
        if tok.kind == "JABTAK":
            return self._parse_while_stmt()
        if tok.kind == "HAR":
            return self._parse_for_in_stmt()
        if tok.kind == "DIKHAO":
            return self._parse_print_stmt()
        if tok.kind == "BHEJO":
            return self._parse_return_stmt()

        # Assignment: ident = expr
        if tok.kind == "IDENT" and self._peek(1).kind == "EQUAL":
            name_tok = self._advance()
            self._advance()  # '='
            value = self._parse_expression()
            self._consume_optional_semicolon()
            return AssignStmt(name=str(name_tok.value), value=value, line=name_tok.line)

        expr = self._parse_expression()
        self._consume_optional_semicolon()
        return ExprStmt(expr=expr, line=tok.line)

    def _parse_block(self) -> List[Any]:
        self._expect("LBRACE", "Expected '{' to start block")
        stmts: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            stmts.append(self._parse_statement())
        self._expect("RBRACE", "Expected '}' to close block")
        return stmts

    def _parse_var_decl(self) -> VarDecl:
        kw = self._advance()  # pakdo
        name_tok = self._expect("IDENT", "Expected variable name after 'pakdo'")
        self._expect("EQUAL", "Expected '=' in variable declaration")
        value = self._parse_expression()
        self._consume_optional_semicolon()
        return VarDecl(name=str(name_tok.value), value=value, line=kw.line)

    def _parse_func_decl(self) -> FuncDecl:
        kw = self._advance()  # kaam
        name_tok = self._expect("IDENT", "Expected function name after 'kaam'")
        self._expect("LPAREN", "Expected '(' after function name")
        params: List[str] = []
        if not self._check("RPAREN"):
            while True:
                p = self._expect("IDENT", "Expected parameter name")
                params.append(str(p.value))
                if not self._match("COMMA"):
                    break
        self._expect("RPAREN", "Expected ')' after parameters")
        body = self._parse_block()
        return FuncDecl(name=str(name_tok.value), params=params, body=body, line=kw.line)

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

    # --- Web UI Parsing ---

    def _parse_route(self) -> RouteDecl:
        kw = self._advance()  # route
        path_tok = self._expect("STRING", "Expected route path string (e.g. \"/\") after 'route'")
        self._expect("FAT_ARROW", "Expected '=>' after route path")
        page_tok = self._expect("IDENT", "Expected page name after '=>'")
        self._consume_optional_semicolon()
        return RouteDecl(path=str(path_tok.value), page_name=str(page_tok.value), line=kw.line)

    def _parse_component(self) -> ComponentDecl:
        kw = self._advance()  # component
        name_tok = self._expect("IDENT", "Expected component name after 'component'")
        params: List[str] = []
        if self._match("LPAREN"):
            if not self._check("RPAREN"):
                while True:
                    p = self._expect("IDENT", "Expected parameter name")
                    params.append(str(p.value))
                    if not self._match("COMMA"):
                        break
            self._expect("RPAREN", "Expected ')' after component parameters")
        self._expect("LBRACE", "Expected '{' after component header")
        body: List[Any] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            body.append(self._parse_ui_element())
        self._expect("RBRACE", "Expected '}' to close component")
        return ComponentDecl(name=str(name_tok.value), params=params, body=body, line=kw.line)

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
            elif tok.kind == "STYLE":
                page.styles.extend(self._parse_style_block())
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
            self._expect("RPAREN", "Expected ')' after heading text")
            styles: List[Tuple[str, Any]] = []
            if self._check("LBRACE"):
                styles = self._parse_inline_ui_styles()
            return HeadingNode(text=text, styles=styles, line=tok.line)

        if tok.kind == "PARAGRAPH":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'paragraph'")
            text = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after paragraph text")
            styles = []
            if self._check("LBRACE"):
                styles = self._parse_inline_ui_styles()
            return ParagraphNode(text=text, styles=styles, line=tok.line)

        if tok.kind == "BOX":
            self._advance()
            self._expect("LBRACE", "Expected '{' after 'box'")
            children: List[Any] = []
            styles: List[Tuple[str, Any]] = []
            while not self._check("RBRACE") and not self._check("EOF"):
                if self._check("STYLE"):
                    styles.extend(self._parse_style_block())
                else:
                    children.append(self._parse_ui_element())
            self._expect("RBRACE", "Expected '}' to close box")
            return BoxNode(children=children, styles=styles, line=tok.line)

        if tok.kind == "BUTTON":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'button'")
            label = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after button label")
            on_click: List[Any] = []
            styles: List[Tuple[str, Any]] = []
            if self._check("LBRACE"):
                self._advance()
                while not self._check("RBRACE") and not self._check("EOF"):
                    if self._check("STYLE"):
                        styles.extend(self._parse_style_block())
                    elif self._check("ON_CLICK"):
                        self._advance()
                        on_click = self._parse_block()
                    else:
                        raise ParseError(
                            f"Unexpected '{self._current().value}' inside button block",
                            self._current(),
                        )
                self._expect("RBRACE", "Expected '}' to close button block")
            return ButtonNode(label=label, on_click=on_click, styles=styles, line=tok.line)

        if tok.kind == "INPUT":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'input'")
            first = self._parse_expression()
            bind_var: Optional[str] = None
            placeholder: Any = first
            if self._match("COMMA"):
                if not isinstance(first, Identifier):
                    raise ParseError("First argument to input(var, placeholder) must be a variable name", tok)
                bind_var = first.name
                placeholder = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after input arguments")
            styles = self._parse_inline_ui_styles() if self._check("LBRACE") else []
            return InputNode(placeholder=placeholder, bind_var=bind_var, styles=styles, line=tok.line)

        if tok.kind == "IMAGE":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'image'")
            src = self._parse_expression()
            alt = None
            if self._match("COMMA"):
                alt = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after image arguments")
            styles = self._parse_inline_ui_styles() if self._check("LBRACE") else []
            return ImageNode(src=src, alt=alt, styles=styles, line=tok.line)

        if tok.kind == "LINK":
            self._advance()
            self._expect("LPAREN", "Expected '(' after 'link'")
            label = self._parse_expression()
            self._expect("COMMA", "Expected ',' between link label and URL")
            href = self._parse_expression()
            self._expect("RPAREN", "Expected ')' after link arguments")
            styles = self._parse_inline_ui_styles() if self._check("LBRACE") else []
            return LinkNode(label=label, href=href, styles=styles, line=tok.line)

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
            return ComponentCallNode(name=str(name_tok.value), args=args, line=name_tok.line)

        raise ParseError(f"Expected UI element (heading, paragraph, box, button, input, image, link), got '{tok.value}'", tok)

    def _parse_inline_ui_styles(self) -> List[Tuple[str, Any]]:
        self._advance()  # '{'
        styles: List[Tuple[str, Any]] = []
        while not self._check("RBRACE") and not self._check("EOF"):
            if self._check("STYLE"):
                styles.extend(self._parse_style_block())
            else:
                key_tok = self._expect("IDENT", "Expected style property name")
                self._expect("EQUAL", "Expected '=' after style property")
                val = self._parse_expression()
                styles.append((str(key_tok.value), val))
                self._consume_optional_semicolon()
        self._expect("RBRACE", "Expected '}' to close style block")
        return styles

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
        while self._match("LBRACKET"):
            idx = self._parse_expression()
            self._expect("RBRACKET", "Expected ']' after index")
            expr = IndexExpr(target=expr, index=idx, line=expr.line)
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

        raise ParseError(f"Unexpected token '{tok.value}' in expression", tok)
