# VS Code Extension Guide (`vscode-axom/`)

`vscode-axom/` folder me AXOM LANG ka official VS Code extension hai jo deta hai:
- `.ax` files ke liye **syntax highlighting**
- **Snippets** & bracket auto-closing
- **Live LSP support** (`python -m axom lsp` se autocomplete, hover docs, document outline, aur live syntax/semantic error squiggles)

---

## 1. Settings (Options Explained)

VS Code Settings (`Ctrl+,` → search `axom.lsp`) me yeh options available hain:

| Setting | Default | Matlab |
| :--- | :--- | :--- |
| `axom.lsp.enabled` | `true` | AXOM Language Server ko on/off karta hai |
| `axom.lsp.pythonPath` | `"python"` | Python executable path jo `python -m axom lsp` chalayega (venv use karte waqt full path dein) |

---

## 2. Package Banana (`.vsix` File)

```powershell
cd vscode-axom
npm install --save-dev vscode-languageclient
npx @vscode/vsce package
```

Isse ek installable file banegi: `axom-lang-1.1.0.vsix`.

---

## 3. Locally VS Code Me Install Karna

```powershell
code --install-extension axom-lang-1.1.0.vsix
```

Phir koi bhi `.ax` file kholo aur live highlighting + autocomplete + hover check karo.

---

## 4. VS Code Marketplace Par Publish Karna

1. Azure DevOps Personal Access Token (PAT) aur Marketplace Publisher banao.
2. Login karo:
   ```powershell
   npx @vscode/vsce login <publisher-name>
   ```
3. Publish karo:
   ```powershell
   npx @vscode/vsce publish
   ```
