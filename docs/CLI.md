# AXOM LANG v1.2.0 — CLI Reference

Is guide mein `axom/cli.py` se verified **har ek CLI command, Hinglish alias, argument, aur flag** detail mein samjhaya gaya hai.

> **Tip:** Windows/local repo mein aap `python axom.py <command>` ya agar package installed hai to seedha `axom <command>` chala sakte hain.

---

## Quick Overview

| Command | Alias | Arguments | Flags / Options |
|---|---|---|---|
| `run` | — | `target` (required) | — |
| `build` | `banao` | `target` (required) | `--out`, `--single-file`, `--minify`, `--hash`, `--ssr`, `--sourcemap`, `--split` |
| `preview` | `dekho` | — | `--out`, `--port` |
| `dev` | `chalao` | `target` (optional, default: `.`) | `--out`, `--port` |
| `new` | `naya` | `name` (required) | — |
| `check` | `jaanch` | `target` (optional, default: `.`) | — |
| `package` | `samaan` | `action` (`init`/`install`/`remove`/`list`), `pkg` (optional) | `--dir` |
| `format` | `sajaao` | `target` (optional, default: `.`) | `--check` |
| `repl` | — | — | — |
| `lsp` | — | — | — |
| `version` | — | — | — |

---

## 1. `run`

Ek `.ax` script ya project folder ko pehle semantic check karta hai, phir AXOM interpreter ke through terminal mein execute karta hai. Backend `server`/`seva` apps bhi isi se run hote hain.

```powershell
axom run hello.ax
axom run ./mera_project
```

- **Argument:** `target` — `.ax` file ka path ya project directory.
- Semantic error aane par `[Semantic]` prefix ke saath stderr par print hota hai aur exit code `1` milta hai.

---

## 2. `build` (alias: `banao`)

Ek `.ax` file ya project folder ko HTML/CSS/JS production bundle mein compile karta hai. Build pehle alag staging directory mein tayyar hoti hai; replacement fail ho to purana output restore karne ki koshish hoti hai. Static asset folders (`tasveerein`, `images`, `assets`, `public`) automatically copy ho jaate hain.

```powershell
axom build examples\seo_demo.ax
axom banao . --out dist --minify --hash --ssr --sourcemap --split
```

### Build Flags Table

| Flag | Default | Kya Karta Hai (Exact Behavior) |
|---|---|---|
| `--out <dir>` | `dist` | Output directory set karta hai jahan `index.html`, CSS, JS, chunks, sitemap, aur assets likhe jaate hain. |
| `--single-file` | `false` | Saara HTML, CSS (`<style>`), aur JS (`<script>`) ek hi `index.html` file mein bundle kar deta hai. Alag CSS/JS/sourcemap/chunk files nahi banti. |
| `--minify` | `false` | Unused CSS purge karta hai aur production ke liye CSS/JS minify karta hai (line/col maps ke saath). |
| `--hash` | `false` | Cache busting ke liye CSS aur JS filenames mein content hash jodta hai: `style.<hash>.css` aur `app.<hash>.js`. (`--single-file` ke saath apply nahi hota.) |
| `--ssr` | `false` | Initial state snapshot ko `<script type="application/json" id="__AXOM_STATE__">` mein safely escape (`<`, `>`, `&`) karke embed karta hai, `<body>` par `data-axom-hydrated="true"` lagata hai, aur client-side hydration + mismatch detection code add karta hai. |
| `--sourcemap` | `false` | Generated JS bundle ke liye Source Map v3 file (`<js_filename>.map`) banata hai aur bundle ke end mein `//# sourceMappingURL=<js_filename>.map` add karta hai. (`--single-file` ke saath skip hota hai.) |
| `--split` | `false` | Multi-page apps mein har page ke liye lazy-loaded route chunk file (`chunk-<pageId>.js`) generate karta hai aur runtime loader (`_axomLoadChunk`) inject karta hai. |

### Generated Files (Normal Build)

- `<out>/index.html`
- `<out>/style.css` (ya `style.<hash>.css` with `--hash`)
- `<out>/app.js` (ya `app.<hash>.js` with `--hash`)
- `<out>/<js_filename>.map` (sirf `--sourcemap` ke saath, aur `--single-file` off hone par)
- `<out>/chunk-<pageId>.js` (sirf `--split` aur routes hone par)
- `<out>/sitemap.xml` aur `<out>/robots.txt` (jab page mein `khojPehchaan` / `seo` block ho)
- `<out>/tasveerein/`, `images/`, `assets/`, `public/` (agar project mein maujood hon)

---

## 3. `preview` (alias: `dekho`)

Production build folder (`dist/`) ko local threaded HTTP server par serve karta hai. SPA routes ke liye non-existent paths automatically `/index.html` par fallback karte hain.

```powershell
axom preview
axom dekho --out dist --port 4173
```

| Flag | Default | Kya Karta Hai |
|---|---|---|
| `--out <dir>` | `dist` | Serve ki jaane wali build directory. Agar directory nahi mili to error aata hai. |
| `--port <int>` | `4173` | Local HTTP server port (`http://127.0.0.1:<port>`). |

---

## 4. `dev` (alias: `chalao`)

Live-reload development server start karta hai. Har `0.5s` mein project ki saari watched `.ax` files ke mtime check karta hai; change detect hone par automatically rebuild karta hai aur browser `/_axom_version` poll karke reload ho jaata hai.

```powershell
axom dev
axom chalao ./mera_project --out dist --port 3000
```

| Argument / Flag | Default | Kya Karta Hai |
|---|---|---|
| `target` (optional) | `.` | `.ax` file ya project folder jise watch aur build karna hai. |
| `--out <dir>` | `dist` | Temporary/dev build output directory. |
| `--port <int>` | `3000` | Dev server port (`http://127.0.0.1:<port>`). |

---

## 5. `new` (alias: `naya`)

Zero-import Hinglish structure ke saath naya AXOM project banata hai.

```powershell
axom new mera_app
axom naya mera_app
```

- **Argument:** `name` — Naye project ka naam / directory path.
- Banaye jaane wale folders: `sajawat/`, `dimag/`, `hisse/`, `panne/`, `tasveerein/`, saath mein `axom.json` aur `README.md`.

---

## 6. `check` (alias: `jaanch`)

Bina `dist/` likhe file ya project ko validate karta hai:
- Lexer / Parser syntax check
- Semantic analysis errors & warnings (`[Semantic] ...`)
- Agar pages maujood hon to transpilation sanity check + accessibility aur SEO lint warnings (`lint_accessibility_and_seo`)

```powershell
axom check
axom jaanch examples\seo_demo.ax
```

- **Argument:** `target` (optional, default: `.`)
- Semantic errors milne par exit code `1` return hota hai.

---

## 7. `package` (alias: `samaan`)

Local AXOM packages aur `axom_modules/` ko manage karta hai. Registry download abhi supported nahi hai; registry-style package spec dene par command error deta hai.

```powershell
axom package init --dir .
axom samaan install ./my_local_pkg --dir .
axom samaan list --dir .
axom samaan remove my_local_pkg --dir .
```

| Action / Flag | Kya Karta Hai |
|---|---|
| `init` | Project directory mein package manifest (`axom.json`) ready karta hai. |
| `install <pkg>` | Local `.ax` file ya directory ko `axom_modules/<name>` mein install karta hai. Registry package name supported nahi hai. (`pkg` required) |
| `remove <pkg>` | Dependency se package hataata hai. (`pkg` required) |
| `list` | Installed packages ko unke `name`, `spec`, aur poore local package contents ke `integrity` hash ke saath list karta hai. |
| `--dir <path>` | Project directory (default: `.`). |

---

## 8. `format` (alias: `sajaao`)

Ek `.ax` file ya directory ke saare `.ax` files ko consistent style mein format karta hai.

```powershell
axom format app.ax
axom sajaao ./mera_project
axom format . --check
```

| Argument / Flag | Default | Kya Karta Hai |
|---|---|---|
| `target` (optional) | `.` | `.ax` file ya directory path (recursive `*.ax`). |
| `--check` | `false` | Files modify nahi karta; agar kisi file ko formatting chahiye to `Needs formatting -> <path>` print karke exit code `1` return karta hai (CI ke liye useful). |

---

## 9. `repl`

Interactive AXOM LANG terminal REPL start karta hai jahan aap seedhe expressions aur statements test kar sakte hain.

```powershell
axom repl
```

---

## 10. `lsp`

AXOM Language Server start karta hai (stdio JSON-RPC protocol par). Editors jaise VS Code ke autocomplete, diagnostics, aur language tooling ke saath use hota hai.

```powershell
axom lsp
```

---

## 11. `version`

AXOM LANG ka current version print karta hai.

```powershell
axom version
# AXOM LANG v1.2.0
```
