# AXOM LANG v0.3

Hinglish programming language jo terminal scripts aur multi-page interactive websites (HTML + CSS + JS) dono bana sakti hai.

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

# Live-reload dev server chalao (http://127.0.0.1:3000)
.\axom dev examples\multipage.ax
```

## VS Code Syntax Highlighting

`vscode-axom/` folder mein `.ax` files ke liye syntax highlighting extension hai. Install karne ke liye [vscode-axom/README.md](vscode-axom/README.md) dekhein.

## Tests Run Karna

```powershell
python -m unittest discover -s tests -v
```
