# AXOM LANG v1.2.0

**AXOM LANG** ek modern, full-stack **Hinglish (Roman Hindi + English)** programming language hai. Isse aap terminal scripts, interactive web frontends (SPA + route-aware state hydration + routing + SEO + CSS), aur backend HTTP REST APIs ek hi unified syntax mein bana sakte hain.

> Zero-import project architecture (`sajawat/`, `dimag/`, `hisse/`, `panne/`), optional static typing with generics, built-in stdlib (`math`/`ganit`, `file`/`fayal`, `date`/`samay`, `crypto`/`gupt`, `env`/`mahaul`), aur production-ready CLI bundler ke saath!

---

## Features (v1.2.0)

- **Bilingual Hinglish + English Syntax:** `pakdo`, `agar`/`warna`, `kaam`, `bhejo`, `dikhao`, `har ... mein`, `koshish`/`pakdo_error`, aur English/Hinglish UI keywords dono support hote hain.
- **Zero-Import Architecture:** `sajawat/` (tokens & styles), `dimag/` (state & logic), `hisse/` (reusable components), aur `panne/` (pages with auto-routes) automatic load ho jaate hain.
- **Optional Static Types & Generics:** `ank`/`number`, `shabd`/`text`, `tark`/`boolean`, `suchi<T>`/`list<T>`, `naksha<K,V>`/`map<K,V>`, `khaali`/`void`, `kuchbhi`/`any`, `null`.
- **Frontend Powerhouse:** `panna`/`page`, `hissa`/`component`, `stithi`/`state`, `andar`/`slot`, `mount`/`bandHonePar`, SPA routing (`rasta`, `raksha`, `raastaParam`, `queryParam`, `jaao`), keyed lists (`data-axom-key`), scroll restoration, `roop`/`style`, `khojPehchaan`/`seo` (OpenGraph, Twitter Card, JSON-LD, `sitemap.xml`, `robots.txt`), aur SSR hydration + mismatch detection.
- **Production Bundler:** `--single-file`, `--minify` (CSS purge + JS/CSS minify), `--hash` (cache busting), `--ssr` (state snapshot + hydration), `--sourcemap` (Source Map v3), aur `--split` (lazy route chunks).
- **Backend HTTP Server & Stdlib:** `server`/`seva` routes (`get`/`laao`, `post`/`bhejoData`, `put`/`badlo`, `delete`/`hatao`), `json()` response helper, `serverStart`/`sevaChalaao`, aur 5 built-in stdlib modules.
- **Developer Tooling:** Live-reload dev server (`dev`/`chalao`), validator & linter (`check`/`jaanch`), formatter (`format`/`sajaao`), package manager (`package`/`samaan`), interactive `repl`, aur stdio JSON-RPC `lsp`.

---

## Quickstart

### 1. Version check karein

```powershell
python axom.py version
# Output: AXOM LANG v1.2.0
```

### 2. Naya project banayein (`new` / `naya`)

```powershell
python axom.py naya mera_app
cd mera_app
```

Isse yeh zero-import folder structure ban jaata hai:

- `axom.json` — Project metadata (`name`, `lang`)
- `sajawat/theme.ax` — Design tokens (`rangKhazana`) aur reusable styles (`roop`)
- `dimag/app.ax` — State variables aur logic
- `hisse/navbar.ax` — Reusable UI components (`hissa`)
- `panne/home.ax` — Home page (auto-route: `/`)
- `panne/about.ax` — About page (auto-route: `/about`)
- `tasveerein/` — Static assets / images

### 3. Live-reload Dev Server chalayein (`dev` / `chalao`)

```powershell
python axom.py chalao .
```

Default URL: `http://127.0.0.1:3000`. Koi bhi `.ax` file save karne par automatic rebuild aur browser reload hota hai.

### 4. Production Build banayein (`build` / `banao`)

```powershell
python axom.py banao . --out dist --minify --hash --ssr --sourcemap --split
```

### 5. Build ko locally preview karein (`preview` / `dekho`)

```powershell
python axom.py dekho --out dist --port 4173
```

---

## Full CLI Command Table

Har command ka Hinglish alias (jahan available ho) bracket mein diya gaya hai. Detailed flags aur examples ke liye [docs/CLI.md](docs/CLI.md) dekhein.

| Command | Hinglish Alias | Kaam (Description) |
|---|---|---|
| `axom run <target> [--allow-fs <dir>]` | — | `.ax` script ya project folder ko terminal mein run karta hai (optional filesystem sandbox ke saath) |
| `axom build <target> [flags]` | `banao` | HTML/CSS/JS production bundle banata hai (`--out`, `--single-file`, `--minify`, `--hash`, `--ssr`, `--sourcemap`, `--split`) |
| `axom preview [flags]` | `dekho` | Production `dist/` folder ko local HTTP server par serve karta hai (`--out`, `--port`) |
| `axom dev [target] [flags]` | `chalao` | Live-reload dev server chalata hai (`--out`, `--port`) |
| `axom new <name>` | `naya` | Naya zero-import AXOM project scaffold karta hai |
| `axom check [target]` | `jaanch` | Semantic analysis, accessibility, aur SEO checks bina `dist/` likhe chalata hai |
| `axom package <action> [pkg]` | `samaan` | Local package manage karta hai: `init`, `install`, `remove`, `list` (`--dir`); registry download supported nahi |
| `axom format [target] [--check]` | `sajaao` | `.ax` files ko format karta hai ya `--check` se verify karta hai |
| `axom repl` | — | Interactive AXOM LANG terminal REPL start karta hai |
| `axom lsp` | — | AXOM Language Server (stdio JSON-RPC) start karta hai |
| `axom version` | — | Installed AXOM LANG version dikhata hai (`AXOM LANG v1.2.0`) |

---

## Documentation Guide

Poori reference ke liye niche di gayi documentation files padhein:

- **[CLI Reference (docs/CLI.md)](docs/CLI.md)** — Har command, Hinglish alias, flag, aur output file ki poori jaankari.
- **[Language Guide (docs/LANGUAGE.md)](docs/LANGUAGE.md)** — Keywords (Hinglish & English), variables, optional static types + generics, functions, classes, loops, conditions, try/catch, modules/exports/aliases.
- **[Frontend & SSR Guide (docs/FRONTEND.md)](docs/FRONTEND.md)** — `panna`/`page`, `hissa`/`component`, `stithi`/`state`, `andar`/`slot`, `mount`/`bandHonePar`, SPA routing, `roop`/`style`, `khojPehchaan`/`seo`, widgets, keyed lists, scroll restoration, aur SSR hydration mismatch detection.
- **[Backend & Stdlib Guide (docs/BACKEND_STDLIB.md)](docs/BACKEND_STDLIB.md)** — `server`/`seva` HTTP routes, `req` object, `json()`, `serverStart`/`sevaChalaao`, aur saare stdlib modules (`math`/`ganit`, `file`/`fayal`, `date`/`samay`, `crypto`/`gupt`, `env`/`mahaul`).
- **[Testing Guide (docs/TESTING.md)](docs/TESTING.md)** — Unit tests aur Playwright real-browser E2E tests (`tests/e2e/test_browser_e2e.py`) chalane ka complete guide.
- **[VS Code Extension Guide (docs/VSCODE.md)](docs/VSCODE.md)** — `vscode-axom/` LSP settings, `.vsix` packaging, local install, aur Marketplace publish.
- **[PyPI & Release Guide (docs/PUBLISHING.md)](docs/PUBLISHING.md)** — `.whl`/`.tar.gz` build, TestPyPI, official PyPI (`pip install axom-lang`), aur automated GitHub Actions publishing.
