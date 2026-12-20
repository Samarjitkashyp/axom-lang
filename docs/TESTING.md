# AXOM LANG Testing Guide (Unit + Real-Browser E2E)

AXOM LANG me do tarah ke tests hain:

1. **Unit & Integration Tests** (`tests/test_axom.py`, `tests/test_v1_release.py`) — Lexer, parser, interpreter, semantic analyzer, modules, HTTP server, security, optimizer, LSP, aur formatter ko verify karte hain.
2. **Playwright Real-Browser E2E Tests** (`tests/e2e/test_browser_e2e.py`) — Generated HTML/CSS/JS ko **asli Chromium browser** me chalaakar real user interactions test karte hain.

---

## 1. Unit Tests Chalana

```powershell
python -m unittest discover -s tests -v
```

*(Agar Playwright install nahi hai, toh E2E test safely skip ho jaayega aur baaki saare unit tests pass honge.)*

---

## 2. Playwright E2E Tests Setup & Run

Pehle Playwright aur headless Chromium install karo:

```powershell
pip install playwright
playwright install chromium
```

Ab real-browser E2E suite chalao:

```powershell
python -m unittest tests.e2e.test_browser_e2e -v
```

### E2E Test Kya Verify Karta Hai?
| Check | Description |
| :--- | :--- |
| **SSR Hydration** | `window.__AXOM_HYDRATION_MISMATCHES__` empty (`[]`) hona chahiye |
| **Zero Console Errors** | Page load aur interaction ke dauran koi JS error nahi aana chahiye |
| **Reactive Button Click** | `Increase` dabane par real DOM me `Count: 0` → `Count: 1` update hona |
| **Live Input Binding** | Text input me `Samarjit` type karne par `Hello Samarjit` render hona |
| **Lazy Route Chunk Load** | `Go About` click karne par `chunk-axom-page-About.js` load hokar `About Loaded` dikhana |

---

## 3. Production Build + JS Syntax Check

```powershell
python -m axom build examples\seo_demo.ax --minify --hash --ssr --sourcemap --split
node --check dist\app.*.js
```
