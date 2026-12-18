# AXOM LANG v0.16

Hinglish programming language jo terminal scripts aur multi-page interactive websites (HTML + CSS + JS) dono bana sakti hai — zero-import Hinglish project structure (`sajawat/`, `dimag/`, `hisse/`, `panne/`), `lao` file imports, semantic HTML, interactive forms, aur `--single-file` bundling ke saath.

## Commands

```powershell
# Version check
.\axom version

# Naya Hinglish project banao
.\axom naya my-app
cd my-app

# Live-reload dev server chalao (http://127.0.0.1:3000)
.\axom chalao .

# Project ya single .ax file build karo
.\axom banao .
.\axom build examples\home.ax

# Single-file self-contained HTML bundle build karo (sirf index.html)
.\axom banao . --single-file

# Terminal script chalao
.\axom run examples\hello.ax
```

## Hinglish Project Structure (Zero-Import)

`axom naya <name>` ek structured project banata hai jisme kisi `import` ya `route` boilerplate ki zaroorat nahi:

- `axom.json` — Project metadata
- `sajawat/` — Design tokens, styles, aur animations (`theme.ax`)
- `dimag/` — Variables, state, functions, aur classes (`app.ax`)
- `hisse/` — Reusable UI components (`navbar.ax`)
- `panne/` — Pages aur auto-routing (`home.ax` / `ghar.ax` -> `/`, `about.ax` -> `/about`)

## Multi-file `lao` Imports

Single-file scripts ya custom modules mein doosri `.ax` file include karne ke liye `lao` use karein:

```axom
lao "helper.ax"
```

## VS Code Syntax Highlighting

`vscode-axom/` folder mein `.ax` files ke liye syntax highlighting extension hai. Install karne ke liye [vscode-axom/README.md](vscode-axom/README.md) dekhein.

## Tests Run Karna

```powershell
python -m unittest discover -s tests -v
```
