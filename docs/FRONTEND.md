# AXOM LANG v1.2.0 — Frontend & SSR Guide

AXOM LANG mein aap pure Hinglish ya English syntax se complete modern web apps (SPA, CSS tokens, routing, SEO, interactive widgets, keyed lists, aur SSR hydration) bana sakte hain.

---

## 1. Zero-Import Project Structure

Jab aap `axom naya mera_app` chalate hain, to loader files ko is order mein automatically load karta hai (`axom/project.py`):

1. `sajawat/` — Design tokens (`rangKhazana`/`tokens`), styles (`roop`/`style`), animations (`chal`/`animate`)
2. `dimag/` — State variables (`pakdo`), functions (`kaam`), classes (`dhancha`)
3. `hisse/` — Reusable components (`hissa`/`component`)
4. `panne/` — Pages (`panna`/`page`). **Har file ka route automatic ban jaata hai:** `home.ax` / `ghar.ax` → `/`, `about.ax` → `/about`.

---

## 2. Pages (`panna` / `page`)

```axom
panna Home {
    sheershak = "Mera App - Home"
    style {
        zyadaChaudai = "760px"
        baharJagah = "40px auto"
        likhai = "system-ui, sans-serif"
    }
    vishay {
        badaLikho("Namaste Duniya!")
        likho("Yeh AXOM LANG ka interactive page hai.")
    }
}
```

### Common UI Keywords (English / Hinglish)

| English | Hinglish | HTML / Role |
|---|---|---|
| `page` | `panna` | Page definition |
| `title` | `sheershak` | Page `<title>` |
| `body` | `vishay` | Page content container |
| `heading` | `badaLikho` | `<h1>`..`<h6>` (with `level`) |
| `paragraph` | `likho` | `<p>` |
| `button` | `dabao` | `<button>` (event: `onClick`/`dabanePar`) |
| `input` | `likhneKa` | `<input>` (two-way bound) |
| `image` | `tasveer` | `<img>` |
| `link` | `kadi` | `<a>` |
| `box` | `dabba` | `<div>` |
| `header` / `footer` | `sir` / `pair` | Semantic header/footer |
| `nav` / `main` | `rastaBar` / `mukhya` | Navigation / main |
| `section` / `article` / `aside` | `bhaag` / `lekh` / `bagal` | Semantic layout |
| `form` / `label` / `textarea` | `kagaz` / `chhap` / `badaLikhneKa` | Forms |
| `select` / `checkbox` / `radio` | `chuno` / `tikLagao` / `golaChuno` | Form controls |
| `list` / `item` | `suchi` / `bindu` | `<ul>` / `<li>` |
| `table` / `row` / `cell` / `headerCell` | `taalika` / `pankti` / `khana` / `sirKhana` | HTML tables |
| `video` / `audio` / `iframe` | `chalchitraBox` / `awaaz` / `baahariKhidki` | Media & embeds |
| `bold` / `italic` / `divider` / `lineBreak` | `mota` / `tirchha` / `rekha` / `nayiLine` | Inline & void tags |

---

## 3. Components (`hissa` / `component`), Local State (`stithi`), Slots (`andar`) & Lifecycle

```axom
hissa Card(headingText) {
    stithi khula = sahi

    mount {
        // Component mount hone par chalega
    }

    bandHonePar {
        // Unmount / cleanup par chalega (timers/sockets/listeners auto-clean hote hain)
    }

    dabba {
        lagao CardStyle
        badaLikho(headingText)
        agar khula {
            andar
        }
        dabao("Toggle") {
            dabanePar {
                khula = not khula
            }
        }
    }
}
```

- **Local State:** `stithi` — Har component instance ka apna isolated state.
- **Slots:** `andar` / `slot` — Parent se pass kiye gaye child elements render karne ke liye.
- **Lifecycle Hooks:** `onLoad` / `khulnePar`, `mount`, `unmount` / `bandHonePar`. Runtime (`_axomRuntime`) timers, intervals, aur WebSockets ko scope cleanup par automatically band karta hai.

---

## 4. SPA Routing, Route Guards & Scroll Restoration

```axom
rasta "/" -> Home
rasta "/about" -> About
rasta "/user/:id" -> UserProfile
rasta "*" -> NotFound

raksha "/admin" {
    bhejo isLoggedIn
}
```

### Navigation Helpers

| Helper | Purpose |
|---|---|
| `raastaParam("id")` | Dynamic route segment (e.g. `/user/42` → `"42"`) |
| `queryParam("tab")` | URL query string parameter (e.g. `?tab=info` → `"info"`) |
| `jaao("/about")` | Programmatic SPA navigation (`history.pushState`) |

### Scroll Restoration

AXOM router (`_axomNavigate`) har route ke scroll position (`window.scrollX`, `window.scrollY`) ko `_axomScrollPos` mein save karta hai:
- Naye link navigation (`push = true`) par page top (`0, 0`) par scroll hota hai.
- Browser Back/Forward (`popstate`, `push = false`) par purana scroll position restore ho jaata hai.

---

## 5. CSS, Design Tokens (`rangKhazana`) & Reusable Styles (`roop`)

```axom
rangKhazana {
    primary = "#2563eb"
    surface = "#ffffff"
    ink = "#0f172a"
}

roop CardStyle {
    pichhe = "var(--surface)"
    rang = "var(--ink)"
    andarJagah = "24px"
    golai = "14px"
    chhaya = "0 4px 16px rgba(0,0,0,0.08)"
    uparAanePar {
        chhaya = "0 8px 24px rgba(0,0,0,0.14)"
    }
}
```

- `lagao CardStyle` (ya `use CardStyle`) kisi bhi container ya element par style attach karta hai.
- `googleFont` / `sundarLikhai` se Google Fonts load kar sakte hain.
- `mobile` / `chhotaScreen` responsive media queries ke liye hai.
- `animate` / `chal` se CSS `@keyframes` animations banti hain.

---

## 6. SEO (`khojPehchaan` / `seo`)

`panna` block ke andar `khojPehchaan` (ya `seo`) block dene par AXOM automatically:
- `<meta name="description">`, `keywords`, `author`, `robots`, aur `<link rel="canonical">`
- OpenGraph (`og:title`, `og:type`, `og:description`, `og:image`, `og:url`)
- Twitter / X Cards (`twitter:card`, `twitter:title`, `twitter:description`, `twitter:image`)
- JSON-LD structured data (`<script type="application/ld+json">`)
- `sitemap.xml` aur `robots.txt` (build ke time `dist/` mein generated)

```axom
panna Home {
    sheershak = "AXOM Shop"
    khojPehchaan {
        bhasha = "hi"
        vivaran = "Best Hinglish e-commerce demo"
        shabd = "axom, hinglish, web"
        pata = "https://example.com"
        tasveer = "https://example.com/banner.png"
        lekhak = "AXOM Team"
        prakar = "website"
        dikhao = sahi
        schema = "WebSite"
    }
    vishay {
        badaLikho("Welcome to AXOM Shop")
    }
}
```

Supported Hinglish / English SEO keys (`axom/frontend/seo.py`):
`bhasha`/`lang`, `vivaran`/`description`, `shabd`/`keywords`, `tasveer`/`image`, `pata`/`url`, `lekhak`/`author`, `prakar`/`type`, `dikhao`/`index`, `schema`.

---

## 7. Built-in Widgets

`axom/lexer.py` mein built-in UI widgets directly available hain:

| Hinglish Keyword | English / Alias | Description |
|---|---|---|
| `jaal` | `grid` | CSS Grid layout |
| `khidki` | `modal` | Accessible modal dialog (focus-trap ke saath) |
| `pragati` | `progress` | Progress bar |
| `intezarBox` | — | Loading skeleton placeholder |
| `khanchaBox` / `khancha` | `tabBox` / `tab` | Tabbed interface |
| `tasveerSlider` | — | Image slider / carousel |
| `billa` | — | Status badge |
| `chehra` | — | Avatar image/initials |
| `sawaalJawaab` / `sawaal` | — | FAQ Accordion |
| `soochiMenu` | `menuBox` | Dropdown menu |
| `likhaiBox` | `codeBox` | Code display block |
| `madad` | `tooltip` | Hover tooltip |
| `qrBanao` | — | Built-in SVG QR code generator (Version 1–3, max 53 bytes) |
| `gintiChalaao` | — | Animated number counter |
| `photoKheencho` | — | Camera capture widget |
| `dastkhatBox` | — | Signature pad canvas |
| `fileDaalo` | — | Drag-and-drop file zone |
| `ulatiGinti` | — | Countdown timer |
| `sitareDo` | — | Star rating widget |
| `shortcut` | — | Keyboard shortcut listener |

---

## 8. Keyed Lists (`data-axom-key`)

Jab `har item mein list` UI mein render hota hai, to AXOM DOM reconciliation ke liye har child node par `data-axom-key` attribute set karta hai aur existing nodes ko key ke through map (`_prevByKey`) karke reuse karta hai. Isse input focus, animations, aur unnecessary DOM re-creation bach jaata hai.

---

## 9. Initial HTML Preview, State Snapshot & Hydration (`--ssr`)

`axom build <target> --ssr` flag dene par build-time initial state snapshot aur HTML preview banti hai; yeh request-time server rendering nahi hai:

1. Build-time initial state JSON safely escape (`<` → `\u003c`, `>` → `\u003e`, `&` → `\u0026`) karke embed hota hai:
   ```html
   <script type="application/json" id="__AXOM_STATE__">{"count": 0}</script>
   ```
2. `<body>` par `data-axom-hydrated="true"` attribute add hota hai.
3. Client boot par:
   - `window.__AXOM_INITIAL_STATE__` populate hota hai aur variables restore hote hain.
   - SSR DOM text ka snapshot (`_ssrSnap`) liya jaata hai, phir `_axomRender()` chalta hai.
   - Agar kisi element (`#id`) ka text render ke baad SSR snapshot se match nahi karta, to us element ka ID `window.__AXOM_HYDRATION_MISMATCHES__` array mein push hota hai aur console warning print hoti hai:
     `[AXOM Hydration] Mismatch on #<id>`
