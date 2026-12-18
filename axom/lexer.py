"""Lexer for AXOM LANG v0.1 (Hinglish Roman syntax)."""

from dataclasses import dataclass
from typing import List


class LexerError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(f"[Line {line}, Col {column}] Lexer Error: {message}")
        self.line = line
        self.column = column


@dataclass
class Token:
    kind: str
    value: object
    line: int
    column: int


KEYWORDS = {
    # Core Hinglish keywords
    "pakdo": "PAKDO",
    "agar": "AGAR",
    "warna": "WARNA",
    "kaam": "KAAM",
    "bhejo": "BHEJO",
    "dikhao": "DIKHAO",
    "lao": "LAO",
    "jabtak": "JABTAK",
    "har": "HAR",
    "mein": "MEIN",
    "afterDelay": "AFTER_DELAY",
    "thodiDerBaad": "AFTER_DELAY",
    "every": "EVERY",
    "harBar": "EVERY",
    "koshish": "KOSHISH",
    "pakdo_error": "PAKDO_ERROR",
    "fetchData": "FETCH_DATA",
    "mangaao": "FETCH_DATA",
    "postData": "POST_DATA",
    "dataBhejo": "POST_DATA",
    "onLoad": "ON_LOAD",
    "khulnePar": "ON_LOAD",
    "dhancha": "CLASS",
    "naya": "NAYA",
    "yeh": "YEH",
    "sahi": "SAHI",
    "galat": "GALAT",
    "khali": "KHALI",
    "and": "AND",
    "or": "OR",
    "not": "NOT",
    # Web UI keywords
    "page": "PAGE",
    "route": "ROUTE",
    "component": "COMPONENT",
    "title": "TITLE",
    "style": "STYLE",
    "body": "BODY",
    "heading": "HEADING",
    "paragraph": "PARAGRAPH",
    "button": "BUTTON",
    "input": "INPUT",
    "image": "IMAGE",
    "link": "LINK",
    "box": "BOX",
    "onClick": "ON_CLICK",
    # Semantic containers
    "header": "HEADER",
    "footer": "FOOTER",
    "nav": "NAV",
    "main": "MAIN",
    "section": "SECTION",
    "article": "ARTICLE",
    "aside": "ASIDE",
    "blockquote": "BLOCKQUOTE",
    "details": "DETAILS",
    "summary": "SUMMARY",
    "figure": "FIGURE",
    "figcaption": "FIGCAPTION",
    "canvas": "CANVAS",
    "svg": "SVG",
    "use": "USE",
    "lagao": "USE",
    "roop": "STYLE",
    "hover": "HOVER",
    "uparAanePar": "HOVER",
    "animate": "ANIMATE",
    "chal": "ANIMATE",
    "tokens": "TOKENS",
    "rangKhazana": "TOKENS",
    "googleFont": "GOOGLE_FONT",
    "mobile": "MOBILE",
    "chhotaScreen": "MOBILE",
    "grid": "GRID",
    "jaal": "GRID",
    "modal": "MODAL",
    "progress": "PROGRESS",
    "tooltip": "TOOLTIP",
    # Inline & void tags
    "bold": "BOLD",
    "italic": "ITALIC",
    "code": "CODE",
    "divider": "DIVIDER",
    "lineBreak": "LINE_BREAK",
    # Attribute keywords
    "id": "ID",
    "class": "CLASS",
    "target": "TARGET",
    "level": "LEVEL",
    # Lists, tables, and media
    "list": "LIST",
    "item": "ITEM",
    "table": "TABLE",
    "row": "ROW",
    "headerCell": "HEADER_CELL",
    "cell": "CELL",
    "video": "VIDEO",
    "audio": "AUDIO",
    "iframe": "IFRAME",
    # Interactive forms (Phase 3)
    "form": "FORM",
    "onSubmit": "ON_SUBMIT",
    "bhejnePar": "ON_SUBMIT",
    "label": "LABEL",
    "textarea": "TEXTAREA",
    "select": "SELECT",
    "checkbox": "CHECKBOX",
    "radio": "RADIO",
    # Phase 4 keywords
    "meta": "META",
    "favicon": "FAVICON",
    "onChange": "ON_CHANGE",
    "badalnePar": "ON_CHANGE",
    "onKeyPress": "ON_KEY_PRESS",
    "likhnePar": "ON_KEY_PRESS",
    "dabanePar": "ON_CLICK",
}

TWO_CHAR_OPS = {
    "==": "EQ_EQ",
    "!=": "BANG_EQ",
    ">=": "GT_EQ",
    "<=": "LT_EQ",
    "=>": "FAT_ARROW",
}

ONE_CHAR_TOKENS = {
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    "[": "LBRACKET",
    "]": "RBRACKET",
    ",": "COMMA",
    ":": "COLON",
    ".": "DOT",
    ";": "SEMICOLON",
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "%": "PERCENT",
    "=": "EQUAL",
    ">": "GT",
    "<": "LT",
    "!": "BANG",
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.length = len(source)

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        return self.source[idx] if idx < self.length else "\0"

    def _advance(self) -> str:
        ch = self._peek()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []

        while self.pos < self.length:
            ch = self._peek()

            # Skip whitespace
            if ch in " \t\r\n":
                self._advance()
                continue

            # Single-line comment //
            if ch == "/" and self._peek(1) == "/":
                while self.pos < self.length and self._peek() != "\n":
                    self._advance()
                continue

            # Multi-line comment /* ... */
            if ch == "/" and self._peek(1) == "*":
                start_line, start_col = self.line, self.column
                self._advance()
                self._advance()
                closed = False
                while self.pos < self.length:
                    if self._peek() == "*" and self._peek(1) == "/":
                        self._advance()
                        self._advance()
                        closed = True
                        break
                    self._advance()
                if not closed:
                    raise LexerError("Unclosed block comment '/*'", start_line, start_col)
                continue

            start_line, start_col = self.line, self.column

            # String literal
            if ch in ('"', "'"):
                tokens.append(self._read_string(ch, start_line, start_col))
                continue

            # Number literal
            if ch.isdigit():
                tokens.append(self._read_number(start_line, start_col))
                continue

            # Identifier or keyword
            if ch.isalpha() or ch == "_":
                tokens.append(self._read_identifier(start_line, start_col))
                continue

            # Two-character operators
            two = ch + self._peek(1)
            if two in TWO_CHAR_OPS:
                self._advance()
                self._advance()
                tokens.append(Token(TWO_CHAR_OPS[two], two, start_line, start_col))
                continue

            # One-character tokens
            if ch in ONE_CHAR_TOKENS:
                self._advance()
                tokens.append(Token(ONE_CHAR_TOKENS[ch], ch, start_line, start_col))
                continue

            raise LexerError(f"Unexpected character '{ch}'", start_line, start_col)

        tokens.append(Token("EOF", None, self.line, self.column))
        return tokens

    def _read_string(self, quote: str, line: int, col: int) -> Token:
        self._advance()  # opening quote
        chars = []
        escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}

        while self.pos < self.length:
            ch = self._advance()
            if ch == quote:
                return Token("STRING", "".join(chars), line, col)
            if ch == "\\":
                if self.pos >= self.length:
                    break
                nxt = self._advance()
                chars.append(escapes.get(nxt, nxt))
            elif ch == "\n":
                raise LexerError("Unterminated string literal", line, col)
            else:
                chars.append(ch)

        raise LexerError("Unterminated string literal", line, col)

    def _read_number(self, line: int, col: int) -> Token:
        start = self.pos
        is_float = False
        while self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            self._advance()
            while self._peek().isdigit():
                self._advance()
        raw = self.source[start:self.pos]
        value = float(raw) if is_float else int(raw)
        return Token("NUMBER", value, line, col)

    def _read_identifier(self, line: int, col: int) -> Token:
        start = self.pos
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[start:self.pos]
        kind = KEYWORDS.get(text, "IDENT")
        return Token(kind, text, line, col)
