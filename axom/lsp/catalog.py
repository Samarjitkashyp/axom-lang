"""Comprehensive English language catalog for the AXOM LANG LSP server.

Provides structured metadata for keywords, static types, stdlib modules,
HTTP helpers, built-in functions, list methods, UI/HTML elements, CSS
properties/values/pseudo-states/at-rules/breakpoints, and SEO keys so
international developers get clear English completions and hover docs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from axom.frontend.css import CSS_PROP_MAP


# LSP CompletionItemKind values
KIND_TEXT = 1
KIND_METHOD = 2
KIND_FUNCTION = 3
KIND_VARIABLE = 6
KIND_CLASS = 7
KIND_MODULE = 9
KIND_PROPERTY = 10
KIND_VALUE = 12
KIND_KEYWORD = 14
KIND_COLOR = 16
KIND_CONSTANT = 21
KIND_TYPE_PARAM = 25


@dataclass(frozen=True)
class CatalogEntry:
    label: str
    kind: int
    detail: str
    doc: str
    category: str
    aliases: Tuple[str, ...] = ()
    equivalent: str = ""
    signature: str = ""
    example: str = ""


def _add_pair(
    target: Dict[str, CatalogEntry],
    primary: str,
    alias: Optional[str],
    *,
    kind: int,
    detail: str,
    doc: str,
    category: str,
    equivalent: str = "",
    signature: str = "",
    example: str = "",
) -> None:
    aliases = (alias,) if alias and alias != primary else ()
    target[primary] = CatalogEntry(
        label=primary,
        kind=kind,
        detail=detail,
        doc=doc,
        category=category,
        aliases=aliases,
        equivalent=equivalent,
        signature=signature,
        example=example,
    )
    if alias and alias != primary:
        target[alias] = CatalogEntry(
            label=alias,
            kind=kind,
            detail=detail,
            doc=doc,
            category=category,
            aliases=(primary,),
            equivalent=equivalent,
            signature=signature,
            example=example,
        )


# ---------------------------------------------------------------------------
# 1. Language Keywords (Core, Control Flow, Async, OOP, Backend)
# ---------------------------------------------------------------------------

KEYWORDS: Dict[str, CatalogEntry] = {}

_CORE_KEYWORD_SPECS = [
    ("pakdo", None, "Variable declaration", "Declares a variable with optional static type annotation.", "let / const", "pakdo x: number = 10"),
    ("agar", "if", "Conditional branch", "Executes a block when the condition evaluates to true.", "if", "agar x > 0 { ... }"),
    ("warna", "else", "Fallback branch", "Executes when the preceding `agar` condition is false.", "else", "warna { ... }"),
    ("kaam", None, "Function declaration", "Defines a reusable function with optional parameter and return types.", "function", "kaam add(a: number, b: number): number { bhejo a + b }"),
    ("bhejo", None, "Return statement", "Returns a value from a function or backend HTTP handler.", "return", "bhejo result"),
    ("dikhao", None, "Print output", "Prints values to stdout (CLI) or console/alert (browser).", "console.log / print", 'dikhao "Hello AXOM"'),
    ("lao", None, "Import module/file", "Imports a local AXOM file or standard library module.", "import", "lao math as ganit"),
    ("jabtak", None, "While loop", "Repeats a block while the condition stays true.", "while", "jabtak i < 10 { i = i + 1 }"),
    ("har", None, "For-each loop", "Iterates over each element of a list.", "for..of", "har item mein items { dikhao item }"),
    ("mein", None, "Membership / loop keyword", "Pairs with `har` to iterate over a collection.", "in / of", "har x mein list { ... }"),
    ("afterDelay", "thodiDerBaad", "Delayed execution", "Schedules a block to run once after a delay in milliseconds.", "setTimeout", "afterDelay(1000) { ... }"),
    ("every", "harBar", "Interval execution", "Schedules a block to run repeatedly at an interval.", "setInterval", "every(500) { ... }"),
    ("koshish", None, "Try block", "Wraps code that may throw runtime errors.", "try", "koshish { ... } pakdo_error e { ... }"),
    ("pakdo_error", None, "Catch block", "Handles errors thrown inside a `koshish` block.", "catch", "pakdo_error err { dikhao err }"),
    ("fetchData", "mangaao", "HTTP GET request", "Fetches JSON or text data from a URL asynchronously.", "fetch() GET", 'fetchData("/api/users")'),
    ("postData", "dataBhejo", "HTTP POST request", "Sends a JSON payload to a URL via HTTP POST.", "fetch() POST", 'postData("/api/users", payload)'),
    ("onLoad", "khulnePar", "Page load hook", "Runs when the page finishes loading.", "DOMContentLoaded", "onLoad { ... }"),
    ("mount", None, "Component mount hook", "Runs when a component is mounted into the DOM.", "useEffect(fn, [])", "mount { ... }"),
    ("unmount", "bandHonePar", "Component unmount hook", "Runs when a component is removed from the DOM.", "cleanup function", "unmount { ... }"),
    ("export", "bhejoBahar", "Export symbol", "Exports a function, variable, class, or component from a module.", "export", "bhejoBahar kaam helper() { ... }"),
    ("as", "naamSe", "Import alias", "Assigns a local alias name in an import statement.", "as", "lao math as ganit"),
    ("server", "seva", "Backend HTTP route block", "Declares a backend HTTP route handler (`get`, `post`, `put`, `delete`).", "Express route", 'server "/api/hello" { get(req) { bhejo json({ ok: sahi }) } }'),
    ("dhancha", "class", "Class declaration", "Defines a class blueprint with fields and methods.", "class", "dhancha User { ... }"),
    ("shreni", None, "Class / CSS class keyword", "Hinglish alias for `class` (both OOP class and HTML `class` attribute).", "class", "shreni btnPrimary"),
    ("naya", None, "Instantiate class", "Creates a new instance of a class.", "new", "pakdo u = naya User()"),
    ("yeh", None, "Current instance", "Refers to the current class instance inside methods.", "this", "yeh.name"),
    ("sahi", None, "Boolean true", "Boolean literal representing true.", "true", "pakdo active: tark = sahi"),
    ("galat", None, "Boolean false", "Boolean literal representing false.", "false", "pakdo done: tark = galat"),
    ("khali", None, "Null literal", "Represents the absence of a value.", "null", "pakdo empty = khali"),
    ("and", None, "Logical AND", "Returns true if both operands are truthy.", "&&", "a > 0 and b > 0"),
    ("or", None, "Logical OR", "Returns true if either operand is truthy.", "||", "isAdmin or isOwner"),
    ("not", None, "Logical NOT", "Inverts the truthiness of an operand.", "!", "not isDisabled"),
    # HTTP route method keywords inside server blocks
    ("laao", "get", "HTTP GET handler", "Defines an HTTP GET handler inside a `server` block.", "GET", 'get(req) { bhejo json({ ok: sahi }) }'),
    ("bhejodata", "post", "HTTP POST handler", "Defines an HTTP POST handler inside a `server` block.", "POST", 'post(req) { bhejo json(req.body) }'),
    ("badlo", "put", "HTTP PUT handler", "Defines an HTTP PUT handler inside a `server` block.", "PUT", 'put(req) { bhejo json({ updated: sahi }) }'),
    ("hatao", "delete", "HTTP DELETE handler", "Defines an HTTP DELETE handler inside a `server` block.", "DELETE", 'delete(req) { bhejo json({ deleted: sahi }) }'),
]

for primary, alias, detail, doc, equiv, ex in _CORE_KEYWORD_SPECS:
    _add_pair(
        KEYWORDS,
        primary,
        alias,
        kind=KIND_KEYWORD,
        detail=detail,
        doc=doc,
        category="Keyword",
        equivalent=equiv,
        example=ex,
    )


# ---------------------------------------------------------------------------
# 2. Static Types & Generic Aliases
# ---------------------------------------------------------------------------

TYPES: Dict[str, CatalogEntry] = {}

_TYPE_SPECS = [
    ("number", "ank", "Numeric type", "Canonical numeric type covering integers and floats. Aliases: `ank`, `number`, `int`, `float`.", "number (int | float)"),
    ("int", None, "Integer type alias", "Alias for the canonical `number` type.", "number"),
    ("float", None, "Floating-point type alias", "Alias for the canonical `number` type.", "number"),
    ("text", "shabd", "Text / string type", "Canonical UTF-8 string type. Aliases: `shabd`, `text`, `string`, `str`.", "string"),
    ("string", None, "String type alias", "Alias for the canonical `text` type.", "string"),
    ("str", None, "String type alias", "Alias for the canonical `text` type.", "string"),
    ("boolean", "tark", "Boolean type", "Canonical boolean type (`sahi` / `galat`). Aliases: `tark`, `boolean`, `bool`.", "boolean"),
    ("bool", None, "Boolean type alias", "Alias for the canonical `boolean` type.", "boolean"),
    ("list", "suchi", "List / array type", "Ordered collection type; supports generics like `list<number>` or `suchi<text>`.", "Array<T>"),
    ("map", "naksha", "Map / dictionary type", "Key-value object type; supports generics like `map<text, any>` or `naksha<shabd, ank>`.", "Record<K, V>"),
    ("void", "khaali", "Void return type", "Indicates a function returns no value.", "void"),
    ("any", "kuchbhi", "Dynamic any type", "Disables static type checking for a value.", "any"),
    ("null", "none", "Null type", "Type representing the `khali` / null value.", "null"),
]

for primary, alias, detail, doc, equiv in _TYPE_SPECS:
    _add_pair(
        TYPES,
        primary,
        alias,
        kind=KIND_TYPE_PARAM,
        detail=detail,
        doc=doc,
        category="Type",
        equivalent=equiv,
    )


# ---------------------------------------------------------------------------
# 3. Standard Library Modules & Members
# ---------------------------------------------------------------------------

_MATH_MEMBERS: Dict[str, CatalogEntry] = {
    "PI": CatalogEntry("PI", KIND_CONSTANT, "Math constant", "Ratio of a circle's circumference to its diameter (~3.14159265).", "Stdlib math", equivalent="Math.PI", signature="PI: number"),
    "E": CatalogEntry("E", KIND_CONSTANT, "Euler's number", "Base of the natural logarithm (~2.71828182).", "Stdlib math", equivalent="Math.E", signature="E: number"),
    "sqrt": CatalogEntry("sqrt", KIND_FUNCTION, "Square root", "Returns the non-negative square root of `x`.", "Stdlib math", equivalent="Math.sqrt(x)", signature="sqrt(x: number): number"),
    "pow": CatalogEntry("pow", KIND_FUNCTION, "Exponentiation", "Returns `x` raised to the power of `y`.", "Stdlib math", equivalent="Math.pow(x, y)", signature="pow(x: number, y: number): number"),
    "abs": CatalogEntry("abs", KIND_FUNCTION, "Absolute value", "Returns the absolute value of `x`.", "Stdlib math", equivalent="Math.abs(x)", signature="abs(x: number): number"),
    "min": CatalogEntry("min", KIND_FUNCTION, "Minimum value", "Returns the smallest value among the provided numbers.", "Stdlib math", equivalent="Math.min(...xs)", signature="min(...xs: number): number"),
    "max": CatalogEntry("max", KIND_FUNCTION, "Maximum value", "Returns the largest value among the provided numbers.", "Stdlib math", equivalent="Math.max(...xs)", signature="max(...xs: number): number"),
    "floor": CatalogEntry("floor", KIND_FUNCTION, "Round down", "Rounds `x` down to the nearest integer.", "Stdlib math", equivalent="Math.floor(x)", signature="floor(x: number): number"),
    "ceil": CatalogEntry("ceil", KIND_FUNCTION, "Round up", "Rounds `x` up to the nearest integer.", "Stdlib math", equivalent="Math.ceil(x)", signature="ceil(x: number): number"),
}

_FILE_MEMBERS: Dict[str, CatalogEntry] = {}
_add_pair(_FILE_MEMBERS, "read", "padho", kind=KIND_FUNCTION, detail="Read file contents", doc="Reads and returns UTF-8 text from path `p` (sandboxed when `fs_root` is set).", category="Stdlib file", equivalent="fs.readFileSync(p, 'utf8')", signature="read(p: text): text")
_add_pair(_FILE_MEMBERS, "write", "likho", kind=KIND_FUNCTION, detail="Write file contents", doc="Writes UTF-8 text `data` to path `p` (sandboxed when `fs_root` is set).", category="Stdlib file", equivalent="fs.writeFileSync(p, data)", signature="write(p: text, data: text): void")
_add_pair(_FILE_MEMBERS, "exists", "haiKya", kind=KIND_FUNCTION, detail="Check file existence", doc="Returns true if path `p` exists inside the allowed root.", category="Stdlib file", equivalent="fs.existsSync(p)", signature="exists(p: text): boolean")
_add_pair(_FILE_MEMBERS, "delete", "hatao", kind=KIND_FUNCTION, detail="Delete file", doc="Deletes the file at path `p` inside the allowed root.", category="Stdlib file", equivalent="fs.unlinkSync(p)", signature="delete(p: text): void")

_DATE_MEMBERS: Dict[str, CatalogEntry] = {}
_add_pair(_DATE_MEMBERS, "now", "abhi", kind=KIND_FUNCTION, detail="Current UTC ISO date", doc="Returns the current UTC date and time as an ISO-8601 string.", category="Stdlib date", equivalent="new Date().toISOString()", signature="now(): text")
_DATE_MEMBERS["timestamp"] = CatalogEntry("timestamp", KIND_FUNCTION, "Unix timestamp (ms)", "Returns the current epoch time in milliseconds.", "Stdlib date", equivalent="Date.now()", signature="timestamp(): number")
_DATE_MEMBERS["formatDate"] = CatalogEntry("formatDate", KIND_FUNCTION, "Format UTC timestamp", "Formats an epoch millisecond value as `YYYY-MM-DD HH:MM:SS` (UTC).", "Stdlib date", equivalent="Intl / Date formatting", signature="formatDate(ms: number): text")

_CRYPTO_MEMBERS: Dict[str, CatalogEntry] = {
    "sha256": CatalogEntry("sha256", KIND_FUNCTION, "SHA-256 hash", "Computes the hexadecimal SHA-256 digest of `txt`.", "Stdlib crypto", equivalent="crypto.createHash('sha256')", signature="sha256(txt: text): text"),
    "uuid": CatalogEntry("uuid", KIND_FUNCTION, "Random UUID v4", "Generates a random UUID v4 string.", "Stdlib crypto", equivalent="crypto.randomUUID()", signature="uuid(): text"),
    "base64Encode": CatalogEntry("base64Encode", KIND_FUNCTION, "Base64 encode", "Encodes UTF-8 text into a Base64 string.", "Stdlib crypto", equivalent="btoa(txt)", signature="base64Encode(txt: text): text"),
    "base64Decode": CatalogEntry("base64Decode", KIND_FUNCTION, "Base64 decode", "Decodes a Base64 string back into UTF-8 text.", "Stdlib crypto", equivalent="atob(txt)", signature="base64Decode(txt: text): text"),
}

_ENV_MEMBERS: Dict[str, CatalogEntry] = {
    "get": CatalogEntry("get", KIND_FUNCTION, "Read environment variable", "Reads environment variable `key`, returning `default` if unset.", "Stdlib env", equivalent="process.env[key]", signature="get(key: text, default?: any): any"),
}

STDLIB_MODULES: Dict[str, Dict[str, CatalogEntry]] = {
    "math": _MATH_MEMBERS,
    "ganit": _MATH_MEMBERS,
    "file": _FILE_MEMBERS,
    "fayal": _FILE_MEMBERS,
    "date": _DATE_MEMBERS,
    "samay": _DATE_MEMBERS,
    "crypto": _CRYPTO_MEMBERS,
    "gupt": _CRYPTO_MEMBERS,
    "env": _ENV_MEMBERS,
    "mahaul": _ENV_MEMBERS,
}

STDLIB_MODULE_DOCS: Dict[str, CatalogEntry] = {}
_add_pair(STDLIB_MODULE_DOCS, "math", "ganit", kind=KIND_MODULE, detail="Standard math module", doc="Math utilities: `PI`, `E`, `sqrt`, `pow`, `abs`, `min`, `max`, `floor`, `ceil`.", category="Stdlib Module", equivalent="Math", example="ganit.sqrt(16)")
_add_pair(STDLIB_MODULE_DOCS, "file", "fayal", kind=KIND_MODULE, detail="Standard file module", doc="Sandboxed filesystem helpers: `read`/`padho`, `write`/`likho`, `exists`/`haiKya`, `delete`/`hatao`.", category="Stdlib Module", equivalent="fs", example='fayal.padho("notes.txt")')
_add_pair(STDLIB_MODULE_DOCS, "date", "samay", kind=KIND_MODULE, detail="Standard date/time module", doc="Date and time helpers: `now`/`abhi`, `timestamp`, `formatDate`.", category="Stdlib Module", equivalent="Date", example="samay.abhi()")
_add_pair(STDLIB_MODULE_DOCS, "crypto", "gupt", kind=KIND_MODULE, detail="Standard crypto module", doc="Cryptography and encoding helpers: `sha256`, `uuid`, `base64Encode`, `base64Decode`.", category="Stdlib Module", equivalent="crypto", example='gupt.sha256("secret")')
_add_pair(STDLIB_MODULE_DOCS, "env", "mahaul", kind=KIND_MODULE, detail="Standard environment module", doc="Environment variable access: `get(key, default?)`.", category="Stdlib Module", equivalent="process.env", example='mahaul.get("PORT", "8080")')


# ---------------------------------------------------------------------------
# 4. Top-level HTTP Helpers
# ---------------------------------------------------------------------------

HTTP_HELPERS: Dict[str, CatalogEntry] = {
    "json": CatalogEntry(
        "json",
        KIND_FUNCTION,
        "HTTP JSON response",
        "Builds a JSON HTTP response object for `server` / `seva` route handlers.",
        "HTTP Helper",
        equivalent="res.status(status).json(val)",
        signature="json(val?: any, status?: number, headers?: map): response",
    ),
}
_add_pair(HTTP_HELPERS, "response", "jawaab", kind=KIND_FUNCTION, detail="HTTP text response", doc="Builds a plain-text HTTP response object for `server` / `seva` route handlers.", category="HTTP Helper", equivalent="res.status(status).send(val)", signature="response(val?: any, status?: number, headers?: map): response")
_add_pair(HTTP_HELPERS, "serverStart", "sevaChalaao", kind=KIND_FUNCTION, detail="Start HTTP server", doc="Starts the built-in AXOM HTTP server on the given port.", category="HTTP Helper", equivalent="app.listen(port)", signature="serverStart(port?: number, bg?: boolean, cors?: boolean): void")


# ---------------------------------------------------------------------------
# 5. Built-in Functions & Aliases + khojo
# ---------------------------------------------------------------------------

BUILTINS: Dict[str, CatalogEntry] = {}

_BUILTIN_SPECS = [
    ("length", "lambai", "Length of string/list/map", "Returns the number of characters in a string or items in a list/map.", "x.length", "length(x: any): number"),
    ("upper", "bada", "Uppercase string", "Converts a string to uppercase.", "str.toUpperCase()", "upper(s: text): text"),
    ("lower", "chhota", "Lowercase string", "Converts a string to lowercase.", "str.toLowerCase()", "lower(s: text): text"),
    ("trim", "kaato", "Trim whitespace", "Removes leading and trailing whitespace from a string.", "str.trim()", "trim(s: text): text"),
    ("split", "todDo", "Split string", "Splits a string into a list by the given separator.", "str.split(sep)", "split(s: text, sep: text): list<text>"),
    ("replace", "badlo", "Replace substring", "Replaces occurrences of `old` with `new` in a string.", "str.replaceAll(old, new)", "replace(s: text, old: text, new: text): text"),
    ("contains", "kyaHai", "Contains check", "Checks whether a string or list contains `item`.", "x.includes(item)", "contains(container: any, item: any): boolean"),
    ("khojo", None, "Search list", "Filters a list by a search query string.", "list.filter(...)", "khojo(list: list<any>, query: text): list<any>"),
    ("toNumber", "numberBanao", "Convert to number", "Parses or converts a value into a number.", "Number(x)", "toNumber(x: any): number"),
    ("toText", "textBanao", "Convert to text", "Converts any value into its string representation.", "String(x)", "toText(x: any): text"),
    ("jsonParse", "jsonKholo", "Parse JSON string", "Parses a JSON string into AXOM values.", "JSON.parse(s)", "jsonParse(s: text): any"),
    ("jsonStringify", "jsonBanao", "Serialize to JSON", "Serializes an AXOM value into a JSON string.", "JSON.stringify(obj)", "jsonStringify(obj: any): text"),
    ("saveData", "yaadRakho", "Persist key-value", "Stores a value by key in storage (localStorage / in-memory).", "localStorage.setItem(k, v)", "saveData(key: text, value: any): void"),
    ("loadData", "yaadLao", "Load key-value", "Loads a stored value by key, returning `fallback` if missing.", "localStorage.getItem(k)", "loadData(key: text, fallback?: any): any"),
    ("deleteData", "bhoolJao", "Delete key-value", "Removes a stored entry by key.", "localStorage.removeItem(k)", "deleteData(key: text): void"),
    ("random", "ankChuno", "Random number", "Returns a random number (optionally within `[min, max]`).", "Math.random()", "random(min?: number, max?: number): number"),
    ("round", "goloKaro", "Round number", "Rounds a number to the nearest integer.", "Math.round(x)", "round(x: number): number"),
    ("navigate", "leJao", "Navigate to URL/route", "Navigates the browser to another route or URL (browser runtime alias).", "window.location / router.push", "navigate(path: text): void"),
    ("scrollToTop", "uparJao", "Scroll to top", "Scrolls the browser viewport back to the top (browser runtime alias).", "window.scrollTo(0, 0)", "scrollToTop(): void"),
    ("copyText", "nakalKaro", "Copy text to clipboard", "Copies text to the system clipboard (browser runtime alias).", "navigator.clipboard.writeText", "copyText(text: text): void"),
]

for primary, alias, detail, doc, equiv, sig in _BUILTIN_SPECS:
    _add_pair(
        BUILTINS,
        primary,
        alias,
        kind=KIND_FUNCTION,
        detail=detail,
        doc=doc,
        category="Built-in Function",
        equivalent=equiv,
        signature=sig,
    )


# ---------------------------------------------------------------------------
# 6. List Method Aliases
# ---------------------------------------------------------------------------

LIST_METHODS: Dict[str, CatalogEntry] = {}

_LIST_METHOD_SPECS = [
    ("add", "daalo", "Append item", "Appends `x` to the end of the list and returns the new length.", "Array.prototype.push(x)", "list.add(x: any): number"),
    ("remove", "hatao", "Remove by index", "Removes and returns the element at `index`.", "Array.prototype.splice(i, 1)", "list.remove(index: number): any"),
    ("clear", "saaf", "Clear list", "Removes all items from the list in place.", "list.length = 0", "list.clear(): void"),
    ("includes", "shamil", "Contains item", "Returns true if `x` is present in the list.", "Array.prototype.includes(x)", "list.includes(x: any): boolean"),
    ("join", "jodoText", "Join into string", "Joins all list elements using `sep` (default `,`).", "Array.prototype.join(sep)", "list.join(sep?: text): text"),
    ("reverse", "ulta", "Reverse list", "Reverses the list in place and returns it.", "Array.prototype.reverse()", "list.reverse(): list<any>"),
    ("sort", "sajaao", "Sort list", "Sorts the list in place and returns it.", "Array.prototype.sort()", "list.sort(): list<any>"),
]

for primary, alias, detail, doc, equiv, sig in _LIST_METHOD_SPECS:
    _add_pair(
        LIST_METHODS,
        primary,
        alias,
        kind=KIND_METHOD,
        detail=detail,
        doc=doc,
        category="List Method",
        equivalent=equiv,
        signature=sig,
    )


# ---------------------------------------------------------------------------
# 7. HTML / UI Elements, Semantic Containers, Widgets, Forms, Events, Attrs
# ---------------------------------------------------------------------------

UI_ELEMENTS: Dict[str, CatalogEntry] = {}

_UI_SPECS = [
    # Page / Component / Head / Style
    ("page", "panna", "Web page block", "Declares a full web page with optional title, SEO, styles, and body.", "HTML document / route view"),
    ("route", "rasta", "Route mapping", "Maps a URL path to a page or component.", "Route definition"),
    ("component", "hissa", "UI component", "Defines a reusable UI component accepting props and slots.", "Component function"),
    ("title", "sheershak", "Page title", "Sets the document `<title>` inside a page.", "<title>"),
    ("body", "vishay", "Page body", "Container for the visible UI elements of a page.", "<body>"),
    ("style", "roop", "Style block", "Defines CSS rules scoped to the enclosing page or element.", "<style> / CSS block"),
    ("use", "lagao", "Apply style/component", "Applies a named style preset or mounts a component.", "class / component usage"),
    ("slot", "andar", "Component slot", "Placeholder where nested child elements are rendered.", "<slot> / props.children"),
    ("stithi", None, "Reactive state", "Declares reactive component state that triggers UI updates.", "useState()"),
    ("tokens", "rangKhazana", "Design tokens", "Defines reusable color, spacing, or font design tokens.", ":root CSS variables"),
    ("googleFont", "sundarLikhai", "Google Font import", "Loads a Google Font family for the generated page.", "<link rel='stylesheet' href='fonts.googleapis.com'>"),
    ("animate", "chal", "Keyframe animation", "Defines a named CSS `@keyframes` animation (`from`/`shuru`, `to`/`ant`).", "@keyframes"),
    ("meta", "jaankari", "Meta tag", "Adds an HTML `<meta>` tag to the document head.", "<meta>"),
    ("favicon", "chhotaChinh", "Favicon", "Sets the browser tab icon.", '<link rel="icon">'),
    ("seo", "khojPehchaan", "SEO configuration", "Configures OpenGraph, Twitter Cards, canonical URL, robots, and JSON-LD.", "SEO meta tags + JSON-LD"),
    ("raksha", None, "Route guard", "Guards a route with a condition before rendering.", "Route guard / middleware"),
    ("jsLao", None, "JavaScript import", "Imports an external JavaScript module for frontend use.", "<script type='module'>"),
    ("shortcut", None, "Keyboard shortcut", "Binds a keyboard combination handler.", "keydown listener"),
    # Core UI elements
    ("heading", "badaLikho", "Heading element", "Renders an HTML heading (`<h1>`–`<h6>`, controlled by `level`).", "<h1>–<h6>"),
    ("paragraph", "likho", "Paragraph element", "Renders a text paragraph.", "<p>"),
    ("button", "dabao", "Button element", "Renders an interactive clickable button.", "<button>"),
    ("input", "likhneKa", "Input field", "Renders a single-line text or typed input control.", "<input>"),
    ("image", "tasveer", "Image element", "Renders an image element with `src` and `alt`.", "<img>"),
    ("link", "kadi", "Hyperlink element", "Renders a navigation link.", "<a>"),
    ("box", "dabba", "Container box", "Renders a generic container element.", "<div>"),
    # Semantic containers
    ("header", "sir", "Header container", "Semantic page or section header.", "<header>"),
    ("footer", "pair", "Footer container", "Semantic page or section footer.", "<footer>"),
    ("nav", "rastaBar", "Navigation container", "Semantic navigation bar container.", "<nav>"),
    ("main", "mukhya", "Main content", "Semantic main document content region.", "<main>"),
    ("section", "bhaag", "Section container", "Semantic thematic content section.", "<section>"),
    ("article", "lekh", "Article container", "Semantic self-contained article.", "<article>"),
    ("aside", "bagal", "Sidebar / aside", "Semantic complementary sidebar content.", "<aside>"),
    ("blockquote", "uddharan", "Block quotation", "Semantic quoted text block.", "<blockquote>"),
    ("details", "chhupaKholo", "Disclosure widget", "Collapsible details/disclosure container.", "<details>"),
    ("summary", "sankshipt", "Disclosure summary", "Clickable summary heading inside a `details` block.", "<summary>"),
    ("figure", "chitraBox", "Figure container", "Semantic wrapper for media and caption.", "<figure>"),
    ("figcaption", "chitraNaam", "Figure caption", "Caption belonging to a `figure` container.", "<figcaption>"),
    # Inline & void tags
    ("bold", "mota", "Bold text", "Strong/bold inline emphasis.", "<strong>"),
    ("italic", "tirchha", "Italic text", "Emphasized/italic inline text.", "<em>"),
    ("code", None, "Inline code", "Inline monospaced code snippet.", "<code>"),
    ("divider", "rekha", "Horizontal rule", "Visual divider line.", "<hr>"),
    ("lineBreak", "nayiLine", "Line break", "Inserts a line break.", "<br>"),
    # Lists & Tables
    ("list", "suchi", "List container", "Renders an unordered or ordered (`ordered`) list.", "<ul> / <ol>"),
    ("item", "bindu", "List item", "Renders an item inside a `list`.", "<li>"),
    ("table", "taalika", "Table element", "Renders an HTML data table.", "<table>"),
    ("row", "pankti", "Table row", "Renders a table row.", "<tr>"),
    ("headerCell", "sirKhana", "Table header cell", "Renders a table header cell.", "<th>"),
    ("cell", "khana", "Table cell", "Renders a standard table data cell.", "<td>"),
    # Media & graphics
    ("video", "chalchitraBox", "Video player", "Embeds a video player.", "<video>"),
    ("audio", "awaaz", "Audio player", "Embeds an audio player.", "<audio>"),
    ("iframe", "baahariKhidki", "Embedded frame", "Embeds an external page inside an iframe.", "<iframe>"),
    ("canvas", None, "Canvas element", "HTML5 2D/WebGL drawing surface.", "<canvas>"),
    ("svg", None, "Inline SVG", "Renders inline vector graphics.", "<svg>"),
    # Forms
    ("form", "kagaz", "Form element", "Renders an HTML form container with submit handling.", "<form>"),
    ("label", "chhap", "Form label", "Renders a label associated with a form control.", "<label>"),
    ("textarea", "badaLikhneKa", "Multiline text input", "Renders a multi-line text input area.", "<textarea>"),
    ("select", "chuno", "Dropdown select", "Renders a select dropdown menu.", "<select>"),
    ("checkbox", "tikLagao", "Checkbox input", "Renders a boolean checkbox input.", '<input type="checkbox">'),
    ("radio", "golaChuno", "Radio input", "Renders a radio selection input.", '<input type="radio">'),
    # Layout, Overlay & Interactive Widgets
    ("grid", "jaal", "CSS Grid layout", "Responsive multi-column CSS Grid container.", '<div class="axom-grid">'),
    ("modal", "khidki", "Modal dialog", "Accessible dialog/modal overlay.", "<dialog>"),
    ("progress", "pragati", "Progress bar", "Visual progress indicator.", "<progress>"),
    ("intezarBox", None, "Skeleton loader", "Animated shimmer placeholder while content loads.", "Skeleton UI"),
    ("tabBox", "khanchaBox", "Tab container", "Interactive tabbed content container.", "Tabs widget"),
    ("tab", "khancha", "Tab panel", "Single tab item inside a `tabBox`.", "Tab panel"),
    ("tasveerSlider", None, "Image slider", "Carousel/slider widget for images.", "Carousel widget"),
    ("billa", None, "Badge widget", "Compact status or counter badge.", "Badge span"),
    ("chehra", None, "Avatar widget", "User avatar image or initials badge.", "Avatar widget"),
    ("sawaalJawaab", None, "Accordion container", "Collapsible FAQ/accordion container.", "Accordion widget"),
    ("sawaal", None, "Accordion item", "Individual expandable question/answer item.", "<details> item"),
    ("menuBox", "soochiMenu", "Dropdown menu", "Interactive dropdown/popover menu widget.", "Menu widget"),
    ("codeBox", "likhaiBox", "Code block", "Formatted code block with copy button.", "<pre><code>"),
    ("tooltip", "madad", "Tooltip text", "Hover tooltip mapped to the element's `title` attribute.", 'title="..."'),
    ("qrBanao", None, "QR code generator", "Generates an inline SVG QR code.", "QR <svg>"),
    ("gintiChalaao", None, "Animated counter", "Animates a numeric count up to a target value.", "Counter widget"),
    ("photoKheencho", None, "Camera capture", "Widget that captures photos from the device camera.", "MediaDevices input"),
    ("dastkhatBox", None, "Signature pad", "Interactive canvas for drawing signatures.", "Signature <canvas>"),
    ("fileDaalo", None, "File drop zone", "Drag-and-drop file upload zone.", "Dropzone input"),
    ("ulatiGinti", None, "Countdown timer", "Live countdown timer widget.", "Countdown widget"),
    ("sitareDo", None, "Star rating", "Interactive 1–5 star rating widget.", "Rating widget"),
    # Events
    ("onClick", "dabanePar", "Click event", "Event handler triggered on click.", "onclick"),
    ("onSubmit", "bhejnePar", "Submit event", "Event handler triggered on form submission.", "onsubmit"),
    ("onChange", "badalnePar", "Change event", "Event handler triggered when an input value changes.", "onchange"),
    ("onKeyPress", "likhnePar", "Key press event", "Event handler triggered on key input.", "onkeydown / onkeypress"),
    # Attributes
    ("id", "pehchan", "Element ID", "Unique DOM element identifier.", "id"),
    ("target", "kahanKhule", "Link target", "Specifies where to open a link (e.g., `_blank`).", "target"),
    ("level", None, "Heading level", "Heading level from 1 (`<h1>`) to 6 (`<h6>`).", "<h1>–<h6>"),
]

for primary, alias, detail, doc, equiv in _UI_SPECS:
    _add_pair(
        UI_ELEMENTS,
        primary,
        alias,
        kind=KIND_CLASS if equiv.startswith("<") or "widget" in equiv.lower() else KIND_PROPERTY,
        detail=detail,
        doc=doc,
        category="UI / HTML",
        equivalent=equiv,
    )


# ---------------------------------------------------------------------------
# 8. CSS Properties (from CSS_PROP_MAP), Values, Pseudo-States/Elements,
#    At-Rules & Breakpoints
# ---------------------------------------------------------------------------

_CSS_DESC: Dict[str, str] = {
    "background": "Shorthand property for all background properties.",
    "background-color": "Sets the background color of an element.",
    "background-image": "Sets one or more background images or gradients.",
    "background-size": "Specifies the size of background images.",
    "background-position": "Sets the starting position of a background image.",
    "background-repeat": "Defines how background images are repeated.",
    "color": "Sets the foreground text color.",
    "opacity": "Sets the transparency level from 0 (transparent) to 1 (opaque).",
    "font-family": "Specifies a prioritized list of font family names.",
    "font-size": "Sets the size of the font.",
    "font-weight": "Sets the weight (boldness) of the font.",
    "font-style": "Sets whether a font is normal, italic, or oblique.",
    "line-height": "Sets the height of a line box.",
    "letter-spacing": "Controls the horizontal spacing between characters.",
    "text-align": "Sets the horizontal alignment of inline content.",
    "text-transform": "Controls capitalization of text.",
    "text-decoration": "Sets decorative lines on text (e.g. underline).",
    "white-space": "Controls how whitespace inside an element is handled.",
    "padding": "Sets inner spacing on all four sides.",
    "padding-top": "Sets inner spacing on the top side.",
    "padding-right": "Sets inner spacing on the right side.",
    "padding-bottom": "Sets inner spacing on the bottom side.",
    "padding-left": "Sets inner spacing on the left side.",
    "margin": "Sets outer spacing on all four sides.",
    "margin-top": "Sets outer spacing on the top side.",
    "margin-right": "Sets outer spacing on the right side.",
    "margin-bottom": "Sets outer spacing on the bottom side.",
    "margin-left": "Sets outer spacing on the left side.",
    "border-radius": "Rounds the outer border corners of an element.",
    "border": "Shorthand for border width, style, and color.",
    "border-top": "Sets the top border shorthand.",
    "border-right": "Sets the right border shorthand.",
    "border-bottom": "Sets the bottom border shorthand.",
    "border-left": "Sets the left border shorthand.",
    "border-color": "Sets the color of an element's border.",
    "border-width": "Sets the width of an element's border.",
    "border-style": "Sets the line style of an element's border.",
    "outline": "Shorthand for an outline drawn outside the border.",
    "box-shadow": "Adds shadow effects around an element's frame.",
    "width": "Sets the width of an element.",
    "min-width": "Sets the minimum width of an element.",
    "max-width": "Sets the maximum width of an element.",
    "height": "Sets the height of an element.",
    "min-height": "Sets the minimum height of an element.",
    "max-height": "Sets the maximum height of an element.",
    "box-sizing": "Defines how width and height are calculated (`border-box` / `content-box`).",
    "overflow": "Controls what happens when content overflows an element's box.",
    "overflow-x": "Controls horizontal overflow behavior.",
    "overflow-y": "Controls vertical overflow behavior.",
    "display": "Sets the display type (`flex`, `grid`, `block`, `inline-block`, `none`).",
    "gap": "Sets the spacing between grid or flex items.",
    "row-gap": "Sets the spacing between grid or flex rows.",
    "column-gap": "Sets the spacing between grid or flex columns.",
    "flex": "Shorthand for `flex-grow`, `flex-shrink`, and `flex-basis`.",
    "flex-direction": "Defines the main axis direction for flex items.",
    "flex-wrap": "Controls whether flex items wrap onto multiple lines.",
    "justify-content": "Aligns flex/grid items along the main axis.",
    "align-items": "Aligns flex/grid items along the cross axis.",
    "align-self": "Overrides `align-items` for an individual flex/grid item.",
    "place-items": "Shorthand for `align-items` and `justify-items`.",
    "grid-column": "Specifies a grid item's size and location within columns.",
    "grid-row": "Specifies a grid item's size and location within rows.",
    "position": "Sets the positioning scheme (`static`, `relative`, `absolute`, `fixed`, `sticky`).",
    "top": "Sets the top offset for a positioned element.",
    "right": "Sets the right offset for a positioned element.",
    "bottom": "Sets the bottom offset for a positioned element.",
    "left": "Sets the left offset for a positioned element.",
    "z-index": "Sets the stacking order of a positioned element.",
    "cursor": "Sets the mouse cursor displayed on hover.",
    "user-select": "Controls whether the user can select text.",
    "pointer-events": "Controls whether an element responds to pointer events.",
    "transition": "Defines smooth transitions between property states.",
    "transform": "Applies 2D/3D geometric transforms (`translate`, `rotate`, `scale`).",
    "animation": "Shorthand for applying `@keyframes` animations.",
}

# Group keys in CSS_PROP_MAP by canonical CSS property to link Hinglish ↔ English aliases
_CSS_GROUPS: Dict[str, List[str]] = {}
for axom_prop, css_prop in CSS_PROP_MAP.items():
    _CSS_GROUPS.setdefault(css_prop, []).append(axom_prop)

CSS_PROPERTIES: Dict[str, CatalogEntry] = {}
for axom_prop, css_prop in CSS_PROP_MAP.items():
    siblings = tuple(p for p in _CSS_GROUPS[css_prop] if p != axom_prop)
    CSS_PROPERTIES[axom_prop] = CatalogEntry(
        label=axom_prop,
        kind=KIND_PROPERTY,
        detail=f"CSS `{css_prop}`",
        doc=_CSS_DESC.get(css_prop, f"Maps to CSS property `{css_prop}`."),
        category="CSS Property",
        aliases=siblings,
        equivalent=f"CSS: `{css_prop}`",
        example=f'{axom_prop}: "..."',
    )

CSS_VALUES: Dict[str, CatalogEntry] = {
    val: CatalogEntry(val, KIND_VALUE, "CSS value", f"Common CSS value `{val}`.", "CSS Value", equivalent=val)
    for val in (
        "flex", "grid", "block", "inline", "inline-block", "none",
        "row", "column", "wrap", "nowrap",
        "center", "space-between", "space-around", "space-evenly", "flex-start", "flex-end",
        "relative", "absolute", "fixed", "sticky",
        "pointer", "default", "not-allowed",
        "hidden", "auto", "scroll",
        "border-box", "content-box",
        "solid", "dashed", "dotted",
        "bold", "italic", "normal", "uppercase", "lowercase", "underline",
        "cover", "contain", "no-repeat", "transparent",
    )
}

CSS_PSEUDO_STATES: Dict[str, CatalogEntry] = {}
_add_pair(CSS_PSEUDO_STATES, "hover", "uparAanePar", kind=KIND_KEYWORD, detail="CSS `:hover`", doc="Applies styles while the pointer hovers over the element.", category="CSS Pseudo-State", equivalent=":hover")
_add_pair(CSS_PSEUDO_STATES, "focus", "dhyanPar", kind=KIND_KEYWORD, detail="CSS `:focus`", doc="Applies styles while the element has keyboard/input focus.", category="CSS Pseudo-State", equivalent=":focus")
_add_pair(CSS_PSEUDO_STATES, "active", "dabteWaqt", kind=KIND_KEYWORD, detail="CSS `:active`", doc="Applies styles while the element is being clicked/activated.", category="CSS Pseudo-State", equivalent=":active")
_add_pair(CSS_PSEUDO_STATES, "disabled", "bandPar", kind=KIND_KEYWORD, detail="CSS `:disabled`", doc="Applies styles when a form control is disabled.", category="CSS Pseudo-State", equivalent=":disabled")
_add_pair(CSS_PSEUDO_STATES, "dark", "raat", kind=KIND_KEYWORD, detail="Dark mode state", doc="Applies styles when dark mode (`body.axom-dark`) is enabled.", category="CSS Pseudo-State", equivalent="body.axom-dark")
_add_pair(CSS_PSEUDO_STATES, "firstChild", "pehla", kind=KIND_KEYWORD, detail="CSS `:first-child`", doc="Targets the first child element of its parent.", category="CSS Pseudo-State", equivalent=":first-child")
_add_pair(CSS_PSEUDO_STATES, "lastChild", "aakhri", kind=KIND_KEYWORD, detail="CSS `:last-child`", doc="Targets the last child element of its parent.", category="CSS Pseudo-State", equivalent=":last-child")
CSS_PSEUDO_STATES["nthChild"] = CatalogEntry("nthChild", KIND_FUNCTION, "CSS `:nth-child()`", "Targets child elements matching the given formula or index.", "CSS Pseudo-State", equivalent=":nth-child(n)")

CSS_PSEUDO_ELEMENTS: Dict[str, CatalogEntry] = {}
_add_pair(CSS_PSEUDO_ELEMENTS, "before", "pehle", kind=KIND_KEYWORD, detail="CSS `::before`", doc="Styles the generated `::before` pseudo-element.", category="CSS Pseudo-Element", equivalent="::before")
_add_pair(CSS_PSEUDO_ELEMENTS, "after", "baad", kind=KIND_KEYWORD, detail="CSS `::after`", doc="Styles the generated `::after` pseudo-element.", category="CSS Pseudo-Element", equivalent="::after")
_add_pair(CSS_PSEUDO_ELEMENTS, "placeholder", "halkaText", kind=KIND_KEYWORD, detail="CSS `::placeholder`", doc="Styles placeholder text inside input controls.", category="CSS Pseudo-Element", equivalent="::placeholder")

CSS_AT_RULES: Dict[str, CatalogEntry] = {
    "media": CatalogEntry("media", KIND_FUNCTION, "CSS `@media`", "Wraps styles in a CSS `@media` query block.", "CSS At-Rule", equivalent="@media"),
    "container": CatalogEntry("container", KIND_FUNCTION, "CSS `@container`", "Wraps styles in a CSS container query.", "CSS At-Rule", equivalent="@container"),
    "supports": CatalogEntry("supports", KIND_FUNCTION, "CSS `@supports`", "Applies styles only if the browser supports a CSS feature.", "CSS At-Rule", equivalent="@supports"),
    "layer": CatalogEntry("layer", KIND_FUNCTION, "CSS `@layer`", "Declares a CSS cascade layer.", "CSS At-Rule", equivalent="@layer"),
}

CSS_BREAKPOINTS: Dict[str, CatalogEntry] = {}
_add_pair(CSS_BREAKPOINTS, "mobile", "chhotaScreen", kind=KIND_KEYWORD, detail="Mobile breakpoint", doc="Responsive style block targeting mobile viewports (base CSS grid breakpoint: `max-width: 768px`).", category="Responsive Breakpoint", equivalent="@media (max-width: 768px)")
_add_pair(CSS_BREAKPOINTS, "tablet", "beechScreen", kind=KIND_KEYWORD, detail="Tablet breakpoint", doc="Responsive style block targeting tablet viewports.", category="Responsive Breakpoint", equivalent="@media (tablet)")
_add_pair(CSS_BREAKPOINTS, "desktop", "badaScreen", kind=KIND_KEYWORD, detail="Desktop breakpoint", doc="Responsive style block targeting desktop viewports.", category="Responsive Breakpoint", equivalent="@media (desktop)")


# ---------------------------------------------------------------------------
# 9. SEO Keys (`khojPehchaan` / `seo`)
# ---------------------------------------------------------------------------

SEO_KEYS: Dict[str, CatalogEntry] = {}

_SEO_SPECS = [
    ("lang", "bhasha", "Document language", 'Sets `<html lang="...">`. Default: `"en"`.', '<html lang="...">'),
    ("description", "vivaran", "Meta description", "Sets `meta[name=description]`, `og:description`, `twitter:description`, and JSON-LD `description`.", 'meta[name="description"]'),
    ("keywords", "shabd", "Meta keywords", "Sets `meta[name=keywords]`.", 'meta[name="keywords"]'),
    ("image", "tasveer", "Social share image", "Sets `og:image`, `twitter:image`, upgrades `twitter:card` to `summary_large_image`, and sets JSON-LD `image`.", "og:image / twitter:image"),
    ("url", "pata", "Canonical URL", "Sets `link[rel=canonical]`, `og:url`, JSON-LD `url`, and base URL for `sitemap.xml` / `robots.txt`.", 'link[rel="canonical"]'),
    ("author", "lekhak", "Page author", "Sets `meta[name=author]` and JSON-LD `author` (`@type: Person`).", 'meta[name="author"]'),
    ("type", "prakar", "OpenGraph type", 'Sets `og:type`. Default: `"website"`.', "og:type"),
    ("index", "dikhao", "Search indexing", "Controls `meta[name=robots]` (`index, follow` / `noindex, nofollow`) and `robots.txt`. Default: `sahi`.", 'meta[name="robots"]'),
    ("schema", None, "JSON-LD schema type", 'Sets schema.org `@type` inside JSON-LD structured data. Default: `"WebSite"`.', "application/ld+json"),
]

for primary, alias, detail, doc, equiv in _SEO_SPECS:
    _add_pair(
        SEO_KEYS,
        primary,
        alias,
        kind=KIND_PROPERTY,
        detail=detail,
        doc=doc,
        category="SEO",
        equivalent=equiv,
    )


# ---------------------------------------------------------------------------
# Merged lookup & formatting helpers
# ---------------------------------------------------------------------------

def _build_all_entries() -> Dict[str, CatalogEntry]:
    merged: Dict[str, CatalogEntry] = {}
    # Ordered from lower to higher priority so core language/stdlib/CSS docs win on overlap.
    for mapping in (
        CSS_VALUES,
        SEO_KEYS,
        CSS_BREAKPOINTS,
        CSS_AT_RULES,
        CSS_PSEUDO_ELEMENTS,
        CSS_PSEUDO_STATES,
        UI_ELEMENTS,
        LIST_METHODS,
        BUILTINS,
        HTTP_HELPERS,
        CSS_PROPERTIES,
        TYPES,
        STDLIB_MODULE_DOCS,
        KEYWORDS,
    ):
        for key, entry in mapping.items():
            merged[key] = entry
    return merged


ALL_ENTRIES: Dict[str, CatalogEntry] = _build_all_entries()


def get_entry(symbol: str) -> Optional[CatalogEntry]:
    """Return the primary catalog entry for a symbol, if known."""
    return ALL_ENTRIES.get(symbol)


def get_hover_markdown(entry: CatalogEntry) -> str:
    """Format a catalog entry as concise, international English Markdown."""
    lines: List[str] = [f"**{entry.label}** — *{entry.category}*"]
    if entry.signature:
        lines.append(f"\n```axom\n{entry.signature}\n```")
    lines.append(f"\n{entry.doc}")
    if entry.aliases:
        alias_str = ", ".join(f"`{a}`" for a in entry.aliases)
        lines.append(f"\n**Aliases:** {alias_str}")
    if entry.equivalent:
        lines.append(f"\n**Equivalent:** `{entry.equivalent}`")
    if entry.example:
        lines.append(f"\n**Example:** `{entry.example}`")
    return "\n".join(lines)


def entries_to_completion_items(entries: Iterable[CatalogEntry]) -> List[Dict[str, Any]]:
    """Convert catalog entries into LSP CompletionItem dicts without duplicates."""
    seen: set[str] = set()
    items: List[Dict[str, Any]] = []
    for entry in entries:
        if entry.label in seen:
            continue
        seen.add(entry.label)
        items.append(
            {
                "label": entry.label,
                "kind": entry.kind,
                "detail": entry.detail,
                "documentation": {
                    "kind": "markdown",
                    "value": get_hover_markdown(entry),
                },
            }
        )
    return items
