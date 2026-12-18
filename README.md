# AXOM LANG v0.4

Hinglish programming language jo terminal scripts aur multi-page interactive websites (HTML + CSS + JS) dono bana sakti hai — semantic HTML, lists/tables/media, interactive forms, conditional UI (`agar`/`warna`), aur `--single-file` bundling ke saath.

## Commands

```powershell
# Version check
.\axom version

# Terminal script chalao
.\axom run examples\hello.ax
.\axom run examples\loops.ax

# Single-page ya Multi-page website build karo
.\axom build examples\home.ax
.\axom build examples\multipage.ax

# Single-file self-contained HTML bundle build karo (sirf index.html)
.\axom build examples\home.ax --single-file

# Live-reload dev server chalao (http://127.0.0.1:3000)
.\axom dev examples\multipage.ax
```

## VS Code Syntax Highlighting

`vscode-axom/` folder mein `.ax` files ke liye syntax highlighting extension hai. Install karne ke liye [vscode-axom/README.md](vscode-axom/README.md) dekhein.

## Tests Run Karna

```powershell
python -m unittest discover -s tests -v
```
