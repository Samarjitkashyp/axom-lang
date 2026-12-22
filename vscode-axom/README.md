# AXOM LANG for Visual Studio Code

Full-featured language support for **AXOM LANG (`.ax`)**, the modern bilingual Hinglish & English web programming language.

## Features

- **Comprehensive Syntax Highlighting**: Complete TextMate grammar covering core keywords, bilingual UI/HTML elements and widgets, CSS properties (English & Hinglish), pseudo-states, pseudo-elements, at-rules, static types (`ank`, `shabd`, `tark`, `suchi`, `naksha`, `khaali`, `kuchbhi`, and English aliases), stdlib modules (`math`/`ganit`, `file`/`fayal`, `date`/`samay`, `crypto`/`gupt`, `env`/`mahaul`), built-in aliases, list methods, hex colors, comments, numbers, and strings.
- **Language Server (LSP) Integration**: Seamless integration with `python -m axom lsp` for:
  - Real-time diagnostics and type checking
  - Context-aware autocomplete for keywords, UI widgets, CSS properties, and tokens
  - Hover documentation showing CSS equivalents and Hinglish/English aliases
  - Document formatting and quick feedback
- **27+ Rich Code Snippets**: Productive templates for pages, components, lifecycle hooks, backend HTTP routes, design tokens, SEO configs, forms, tables, modals, tabs, accordions, QR codes, countdowns, typed functions, and more.
- **Integrated CLI Commands**: Run, build, start the dev server, check, format, and restart the Language Server right from the Command Palette or editor title bar.
- **Safe Process Launching**: CLI arguments are passed directly to Python without shell command interpolation. Long-running commands can be stopped with **AXOM: Stop Active Process**.
- **Graceful Fallback**: Even if `vscode-languageclient` is not yet installed, syntax highlighting, snippets, and all CLI commands continue to work smoothly with clear logging in the **AXOM LANG** Output Channel.

## Commands

| Command | Description |
| --- | --- |
| `AXOM: Run File` (`axom.run`) | Run the active `.ax` file using `python -m axom run` |
| `AXOM: Build Project` (`axom.build`) | Build the active file or project with `python -m axom build` |
| `AXOM: Start Dev Server` (`axom.dev`) | Launch the live development server via `python -m axom dev` |
| `AXOM: Check File` (`axom.check`) | Validate syntax and types via `python -m axom check` |
| `AXOM: Format Document` (`axom.format`) | Format the active `.ax` file via `python -m axom format` |
| `AXOM: Restart Language Server` (`axom.restartLsp`) | Restart the AXOM Language Server |
| `AXOM: Stop Active Process` (`axom.stop`) | Stop active AXOM CLI processes such as `dev` or a backend server |

Editor title buttons for **Run**, **Check**, and **Format** appear automatically when editing `.ax` files.

## Settings

| Setting | Default | Description |
| --- | --- | --- |
| `axom.lsp.enabled` | `true` | Enable the AXOM LANG Language Server |
| `axom.lsp.pythonPath` | `"python"` | Python executable used for `python -m axom` CLI and LSP |

## Quick Example

```axom
rangKhazana {
    primary = "#2563eb"
    surface = "#0f172a"
}

roop CardStyle {
    pichhe = "#ffffff"
    andarJagah = "24px"
    golai = "16px"
    chhaya = "0 10px 25px rgba(15, 23, 42, 0.12)"
}

panna Ghar {
    sheershak = "Welcome to AXOM"

    khojPehchaan {
        bhasha = "en"
        vivaran = "Built with AXOM LANG"
    }

    vishay {
        dabba {
            lagao = CardStyle
            badaLikho("Namaste, AXOM!")
            likho("Modern web apps in Hinglish and English.")
            dabao("Click Me") {
                dabanePar {
                    dikhao("Button clicked!")
                }
            }
        }
    }
}
```

## Enabling Full LSP Support

To enable LSP features inside the extension, install the optional client dependency in the extension folder:

```bash
cd vscode-axom
npm install vscode-languageclient
```

## Local Installation & Packaging

### Copy locally (Windows PowerShell)

```powershell
Copy-Item -Recurse -Force "E:\axom_lang\vscode-axom" "$env:USERPROFILE\.vscode\extensions\axom-lang-1.3.2"
```

### Package as `.vsix`

```bash
cd vscode-axom
npx @vscode/vsce package
code --install-extension axom-lang-1.3.2.vsix
```
