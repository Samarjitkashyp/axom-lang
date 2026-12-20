"""AXOM LANG zero-import project loader, `lao` file resolver, and scaffolder."""

import json
from pathlib import Path
from typing import Any, List, Set, Tuple

from axom.ast_nodes import (
    ClassDecl,
    ExportStmt,
    FuncDecl,
    LaoStmt,
    ModuleDecl,
    PageNode,
    Program,
    RouteDecl,
    VarDecl,
)
from axom.lexer import Lexer
from axom.parser import Parser

PROJECT_LAYERS = ("sajawat", "dimag", "hisse", "panne")


def parse_file(file_path: Path) -> Program:
    """Lex and parse a single .ax file into a Program AST."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    source = path.read_text(encoding="utf-8")
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def _resolve_import_path(stmt: LaoStmt, current_file: Path, root_dir: Path | None) -> Path:
    from axom.security import safe_path_join
    if not getattr(stmt, "is_bare", False):
        import_path = (current_file.parent / stmt.path).resolve()
        if root_dir is not None:
            try:
                rel = import_path.relative_to(root_dir.resolve())
                import_path = safe_path_join(root_dir, rel)
            except ValueError:
                raise ValueError(f"Import path '{stmt.path}' escapes project root '{root_dir}'.")
        if not import_path.exists():
            raise FileNotFoundError(
                f"Imported file not found: {stmt.path} (resolved to {import_path})"
            )
        return import_path

    # Bare module name resolution: math.ax -> dimag/math.ax -> axom_modules/math/index.ax
    base_root = root_dir if root_dir is not None else current_file.parent
    candidates = [
        (current_file.parent / f"{stmt.path}.ax").resolve(),
        (base_root / f"{stmt.path}.ax").resolve(),
        (base_root / "dimag" / f"{stmt.path}.ax").resolve(),
        (base_root / "axom_modules" / stmt.path / "index.ax").resolve(),
        (current_file.parent / "axom_modules" / stmt.path / "index.ax").resolve(),
    ]
    for cand in candidates:
        if root_dir is not None and not cand.is_relative_to(root_dir):
            continue
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Module '{stmt.path}' not found in project or axom_modules/.")


def _load_file_recursive(
    file_path: Path,
    visited: Set[Path],
    watched_files: List[Path],
    root_dir: Path | None = None,
    stack: Set[Path] | None = None,
) -> List[Any]:
    """Parse a file and recursively resolve `lao` file/module imports."""
    resolved = file_path.resolve()
    active_stack = stack if stack is not None else set()
    if resolved in active_stack:
        print(f"[AXOM] Warning: Circular lao import skipped -> {resolved.name}")
        return []
    if resolved in visited:
        return []
    visited.add(resolved)
    active_stack.add(resolved)
    watched_files.append(resolved)

    try:
        program = parse_file(resolved)
        statements: List[Any] = []
        for stmt in program.statements:
            if isinstance(stmt, LaoStmt):
                import_path = _resolve_import_path(stmt, resolved, root_dir)
                if getattr(stmt, "alias", None):
                    # Namespaced module import with isolated scope & explicit exports
                    mod_visited: Set[Path] = set()
                    mod_stmts = _load_file_recursive(
                        import_path,
                        mod_visited,
                        watched_files,
                        root_dir=root_dir,
                        stack=active_stack,
                    )
                    exports = [s.target_name for s in mod_stmts if isinstance(s, ExportStmt)]
                    clean_stmts = [s for s in mod_stmts if not isinstance(s, ExportStmt)]
                    if not exports:
                        exports = [
                            s.name
                            for s in clean_stmts
                            if isinstance(s, (FuncDecl, VarDecl, ClassDecl))
                        ]
                    statements.append(
                        ModuleDecl(
                            alias=stmt.alias,
                            statements=clean_stmts,
                            exports=exports,
                            line=stmt.line,
                        )
                    )
                else:
                    statements.extend(
                        _load_file_recursive(
                            import_path, visited, watched_files, root_dir=root_dir, stack=active_stack
                        )
                    )
            else:
                statements.append(stmt)
        return statements
    finally:
        active_stack.discard(resolved)


def _load_project(project_dir: Path) -> Tuple[Program, List[Path]]:
    """Load an AXOM zero-import project directory in layer order."""
    if not project_dir.exists():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")

    visited: Set[Path] = set()
    watched_files: List[Path] = []
    statements: List[Any] = []
    panne_pages: List[Tuple[str, PageNode]] = []

    for layer in PROJECT_LAYERS:
        layer_dir = project_dir / layer
        if not layer_dir.is_dir():
            continue
        for ax_file in sorted(layer_dir.rglob("*.ax")):
            file_stmts = _load_file_recursive(
                ax_file, visited, watched_files, root_dir=project_dir.resolve()
            )
            statements.extend(file_stmts)
            if layer == "panne":
                stem = ax_file.stem
                for stmt in file_stmts:
                    if isinstance(stmt, PageNode):
                        panne_pages.append((stem, stmt))

    explicit_pages = {
        stmt.page_name for stmt in statements if isinstance(stmt, RouteDecl)
    }
    auto_routes: List[RouteDecl] = []
    for stem, page_node in panne_pages:
        if page_node.name in explicit_pages:
            continue
        route_path = "/" if stem.lower() in ("home", "ghar") else f"/{stem}"
        auto_routes.append(
            RouteDecl(path=route_path, page_name=page_node.name, line=page_node.line)
        )
        explicit_pages.add(page_node.name)

    auto_routes.sort(key=lambda r: (0 if r.path == "/" else 1, r.path))

    if auto_routes and auto_routes[0].path == "/":
        home_route = auto_routes.pop(0)
        first_route_idx = next(
            (i for i, s in enumerate(statements) if isinstance(s, RouteDecl)),
            None,
        )
        if first_route_idx is not None:
            statements.insert(first_route_idx, home_route)
        else:
            statements.append(home_route)

    statements.extend(auto_routes)
    return Program(statements=statements), watched_files


def load_program(target: Path) -> Tuple[Program, List[Path]]:
    """Load an AXOM program from a .ax file, axom.json, or project directory."""
    path = Path(target)
    if not path.exists():
        raise FileNotFoundError(f"Target not found: {path}")

    if path.is_dir():
        return _load_project(path)
    if path.name == "axom.json":
        return _load_project(path.parent)

    visited: Set[Path] = set()
    watched_files: List[Path] = []
    statements = _load_file_recursive(path, visited, watched_files)
    return Program(statements=statements), watched_files


def create_project(project_dir: Path, name: str) -> None:
    """Scaffold a new Hinglish zero-import AXOM project."""
    root = Path(project_dir)
    for layer in PROJECT_LAYERS:
        (root / layer).mkdir(parents=True, exist_ok=True)
    (root / "tasveerein").mkdir(parents=True, exist_ok=True)

    (root / "axom.json").write_text(
        json.dumps({"name": name, "lang": "axom"}, indent=2) + "\n",
        encoding="utf-8",
    )

    (root / "sajawat" / "theme.ax").write_text(
        """// AXOM Sajawat — Design Tokens aur Reusable Styles

rangKhazana {
    primary = "#2563eb"
    surface = "#ffffff"
    ink = "#0f172a"
    muted = "#64748b"
}

roop CardStyle {
    pichhe = "var(--surface)"
    rang = "var(--ink)"
    andarJagah = "24px"
    golai = "14px"
    chhaya = "0 4px 16px rgba(0,0,0,0.08)"
    badlaav = "transform 0.2s ease, box-shadow 0.2s ease"
    uparAanePar {
        chhaya = "0 8px 24px rgba(0,0,0,0.14)"
    }
}
""",
        encoding="utf-8",
    )

    (root / "dimag" / "app.ax").write_text(
        """// AXOM Dimag — State aur Logic

pakdo dost = "Dost"
pakdo count = 0
""",
        encoding="utf-8",
    )

    (root / "hisse" / "navbar.ax").write_text(
        """// AXOM Hisse — Reusable Components

hissa Navbar() {
    rastaBar {
        dikhaawat = "flex"
        faasla = "16px"
        baharJagah = "0 0 24px 0"
        andarJagah = "12px 16px"
        pichhe = "#e2e8f0"
        golai = "8px"
        kadi("Home", "/")
        kadi("About", "/about")
    }
}
""",
        encoding="utf-8",
    )

    (root / "panne" / "home.ax").write_text(
        f"""// AXOM Panne — Home Page (auto-route: "/")

panna Home {{
    sheershak = "{name} - Home"
    style {{
        zyadaChaudai = "720px"
        baharJagah = "40px auto"
        likhai = "system-ui, sans-serif"
    }}
    vishay {{
        Navbar()
        dabba {{
            lagao CardStyle
            badaLikho("Namaste " + dost + "!") {{
                rang = "var(--primary)"
            }}
            likho("Yeh aapka naya AXOM project hai — zero-import pure Hinglish architecture ke saath.")
            likhneKa(dost, "Apna naam likho...")
            likho("Counter: " + count)
            dabao("Badhao (+1)") {{
                dabanePar {{
                    count = count + 1
                }}
            }}
        }}
    }}
}}
""",
        encoding="utf-8",
    )

    (root / "panne" / "about.ax").write_text(
        f"""// AXOM Panne — About Page (auto-route: "/about")

panna About {{
    sheershak = "{name} - About"
    style {{
        zyadaChaudai = "720px"
        baharJagah = "40px auto"
        likhai = "system-ui, sans-serif"
    }}
    vishay {{
        Navbar()
        dabba {{
            lagao CardStyle
            badaLikho("About {name}") {{
                rang = "var(--primary)"
            }}
            likho("AXOM LANG ek Hinglish programming language hai jisme bina kisi import ke saare folders automatic jud jaate hain.")
        }}
    }}
}}
""",
        encoding="utf-8",
    )

    (root / "README.md").write_text(
        f"""# {name}

Yeh ek **AXOM LANG** project hai — Hinglish zero-import architecture ke saath!

## Project Structure

- `sajawat/` — Design tokens, styles aur animations
- `dimag/` — Variables, functions aur classes
- `hisse/` — Reusable UI components
- `panne/` — Pages (har file ka route automatic ban jaata hai, `home.ax` / `ghar.ax` -> `/`)

## Commands

Dev server chalane ke liye:

```powershell
.\\axom chalao
```

Production build banane ke liye:

```powershell
.\\axom banao
```
""",
        encoding="utf-8",
    )
