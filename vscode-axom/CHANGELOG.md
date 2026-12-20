# Changelog

All notable changes to the **AXOM LANG** VS Code extension are documented in this file.

## [1.3.0] - 2026-12-20

### Added
- **Extension Icon**: Added a crisp 128x128 dark-slate and blue brand icon (`images/icon.png`).
- **CLI Commands & Menus**: Added `axom.run`, `axom.build`, `axom.dev`, `axom.check`, `axom.format`, and `axom.restartLsp` commands with editor title and context menu entries for `.ax` files.
- **Output Channel & Status Bar**: Added the `"AXOM LANG"` Output Channel and a right-aligned `AXOM` status bar item showing live LSP status (click to restart).
- **Graceful LSP Handling**: Extension cleanly logs an informative message and keeps syntax highlighting, snippets, and CLI commands active when `vscode-languageclient` is not installed.
- **Expanded TextMate Grammar**: Complete coverage for:
  - All core, lifecycle, module, and backend keywords (`server`/`seva`, `export`/`bhejoBahar`, `as`/`naamSe`, `mount`, `unmount`/`bandHonePar`, etc.)
  - Static types and English/Hinglish aliases (`ank`, `shabd`, `tark`, `suchi`, `naksha`, `khaali`, `kuchbhi`, `number`, `text`, `boolean`, `list`, `map`, `void`, `any`)
  - Standard library modules (`math`/`ganit`, `file`/`fayal`, `date`/`samay`, `crypto`/`gupt`, `env`/`mahaul`)
  - Built-in functions, `BUILTIN_ALIASES`, and list `METHOD_ALIASES`
  - All UI/HTML elements, semantic containers, interactive widgets, and event handlers
  - English & Hinglish CSS properties, pseudo-states, pseudo-elements, at-rules, and hex color literals
- **27 Rich Snippets**: Expanded snippets with clear English descriptions covering pages, components, lifecycles, backend routes, styles, design tokens, SEO, typed functions/variables, control flow, forms, tables, lists, modals, tabs, accordions, QR codes, countdowns, and API fetches.
- **English Marketplace Documentation**: Rewrote `README.md` and added `CHANGELOG.md` in clear, polished English.

### Changed
- Bumped extension version from `1.1.0` to `1.3.0`.
- Updated `package.json` metadata, categories, keywords, scripts, and optional dependency declaration for `vscode-languageclient`.

## [1.1.0]

### Added
- Initial experimental Language Server hookup (`axom.lsp.enabled`, `axom.lsp.pythonPath`).
- Basic TextMate grammar and 7 starter snippets.
