"""CSS property mapping, base styles, and rule generation for AXOM LANG."""

import re
from typing import Any, List, Tuple
from axom.ast_nodes import Literal

CSS_PROP_MAP = {
    # Colors & Backgrounds
    "background": "background",
    "backgroundColor": "background-color",
    "backgroundImage": "background-image",
    "backgroundSize": "background-size",
    "backgroundPosition": "background-position",
    "backgroundRepeat": "background-repeat",
    "color": "color",
    "opacity": "opacity",
    # Typography
    "font": "font-family",
    "fontFamily": "font-family",
    "fontSize": "font-size",
    "fontWeight": "font-weight",
    "fontStyle": "font-style",
    "lineHeight": "line-height",
    "letterSpacing": "letter-spacing",
    "textAlign": "text-align",
    "align": "text-align",
    "textTransform": "text-transform",
    "textDecoration": "text-decoration",
    "whiteSpace": "white-space",
    # Spacing
    "padding": "padding",
    "paddingTop": "padding-top",
    "paddingRight": "padding-right",
    "paddingBottom": "padding-bottom",
    "paddingLeft": "padding-left",
    "margin": "margin",
    "marginTop": "margin-top",
    "marginRight": "margin-right",
    "marginBottom": "margin-bottom",
    "marginLeft": "margin-left",
    # Borders & Shadows
    "radius": "border-radius",
    "borderRadius": "border-radius",
    "border": "border",
    "borderTop": "border-top",
    "borderRight": "border-right",
    "borderBottom": "border-bottom",
    "borderLeft": "border-left",
    "borderColor": "border-color",
    "borderWidth": "border-width",
    "borderStyle": "border-style",
    "outline": "outline",
    "shadow": "box-shadow",
    "boxShadow": "box-shadow",
    # Sizing & Box Model
    "width": "width",
    "minWidth": "min-width",
    "maxWidth": "max-width",
    "height": "height",
    "minHeight": "min-height",
    "maxHeight": "max-height",
    "boxSizing": "box-sizing",
    "overflow": "overflow",
    "overflowX": "overflow-x",
    "overflowY": "overflow-y",
    # Layout (Flexbox & Grid)
    "display": "display",
    "gap": "gap",
    "rowGap": "row-gap",
    "columnGap": "column-gap",
    "flex": "flex",
    "flexDirection": "flex-direction",
    "flexWrap": "flex-wrap",
    "justifyContent": "justify-content",
    "alignItems": "align-items",
    "alignSelf": "align-self",
    "placeItems": "place-items",
    "gridColumn": "grid-column",
    "gridRow": "grid-row",
    # Positioning & Interaction
    "position": "position",
    "top": "top",
    "right": "right",
    "bottom": "bottom",
    "left": "left",
    "zIndex": "z-index",
    "cursor": "cursor",
    "userSelect": "user-select",
    "pointerEvents": "pointer-events",
    "transition": "transition",
    "transform": "transform",
    "animation": "animation",
    # Pure Hinglish CSS properties
    "pichhe": "background",
    "pichheRang": "background-color",
    "pichheChitra": "background-image",
    "rang": "color",
    "chhupna": "opacity",
    "likhai": "font-family",
    "likhaiSize": "font-size",
    "likhaiMota": "font-weight",
    "lineUnchai": "line-height",
    "aksharFaasla": "letter-spacing",
    "seedha": "text-align",
    "andarJagah": "padding",
    "andarUpar": "padding-top",
    "andarNeeche": "padding-bottom",
    "andarBaaye": "padding-left",
    "andarDaaye": "padding-right",
    "baharJagah": "margin",
    "baharUpar": "margin-top",
    "baharNeeche": "margin-bottom",
    "baharBaaye": "margin-left",
    "baharDaaye": "margin-right",
    "golai": "border-radius",
    "kinara": "border",
    "kinaraRang": "border-color",
    "chhaya": "box-shadow",
    "chaudai": "width",
    "zyadaChaudai": "max-width",
    "kamChaudai": "min-width",
    "unchai": "height",
    "kamUnchai": "min-height",
    "zyadaUnchai": "max-height",
    "dikhaawat": "display",
    "faasla": "gap",
    "sajawatDisha": "flex-direction",
    "beechMein": "justify-content",
    "seedhMein": "align-items",
    "jagah": "position",
    "upar": "top",
    "neeche": "bottom",
    "baaye": "left",
    "daaye": "right",
    "parat": "z-index",
    "haath": "cursor",
    "badlaav": "transition",
    "ghoomna": "transform",
    "chalchitra": "animation",
}

BASE_CSS = (
    "* { box-sizing: border-box; margin: 0; padding: 0; }\n"
    "body { font-family: system-ui, -apple-system, sans-serif; line-height: 1.6; padding: 32px; }\n"
    "button { cursor: pointer; font-size: 1rem; padding: 10px 20px; border: none; "
    "border-radius: 8px; background: #2563eb; color: #ffffff; transition: opacity 0.15s ease; }\n"
    "button:hover { opacity: 0.9; }\n"
    "input { font-size: 1rem; padding: 10px 14px; border: 1px solid #cbd5e1; border-radius: 8px; "
    "width: 100%; max-width: 360px; margin-bottom: 12px; display: block; }\n"
    "img { max-width: 100%; height: auto; border-radius: 8px; display: block; margin-bottom: 12px; }\n"
    "a { color: #2563eb; text-decoration: none; font-weight: 500; }\n"
    "a:hover { text-decoration: underline; }\n"
    "h1 { font-size: 2.25rem; margin-bottom: 12px; }\n"
    "p { font-size: 1.05rem; margin-bottom: 16px; }\n"
    "ul, ol { margin: 0 0 16px 24px; }\n"
    "li { margin-bottom: 6px; }\n"
    "table { width: 100%; border-collapse: collapse; margin-bottom: 16px; }\n"
    "th, td { border: 1px solid #cbd5e1; padding: 10px 12px; text-align: left; }\n"
    "th { background: #f1f5f9; font-weight: 600; }\n"
    "video, iframe { max-width: 100%; border-radius: 8px; display: block; margin-bottom: 12px; }\n"
    "audio { width: 100%; max-width: 480px; display: block; margin-bottom: 12px; }\n"
    "iframe { border: 1px solid #cbd5e1; width: 100%; min-height: 360px; }\n"
    "form { margin: 16px 0; }\n"
    "label { display: block; font-weight: 500; margin-bottom: 6px; }\n"
    "textarea, select { font-size: 1rem; padding: 10px 14px; border: 1px solid #cbd5e1; border-radius: 8px; "
    "width: 100%; max-width: 360px; margin-bottom: 12px; display: block; font-family: inherit; }\n"
    "textarea { min-height: 100px; resize: vertical; }\n"
    ".axom-check { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; cursor: pointer; font-weight: 400; }\n"
    ".axom-check input { width: auto; max-width: none; margin-bottom: 0; display: inline-block; }\n"
    ".axom-box { margin: 16px 0; }\n"
    ".axom-grid { display: grid; margin: 16px 0; }\n"
    "@media (max-width: 768px) { .axom-grid { grid-template-columns: 1fr !important; } }\n"
    "dialog.axom-modal { margin: auto; padding: 24px; border: none; border-radius: 12px; max-width: 520px; width: 90%; box-shadow: 0 20px 40px rgba(0,0,0,0.2); }\n"
    "dialog.axom-modal::backdrop { background: rgba(15, 23, 42, 0.55); }\n"
    "progress { width: 100%; max-width: 360px; height: 14px; display: block; margin-bottom: 12px; }\n"
    "body.axom-dark { background: #0f172a; color: #f8fafc; }\n"
    ".axom-err { display: block; color: #dc2626; font-size: 0.85rem; margin-top: -8px; margin-bottom: 10px; min-height: 1.1em; }\n"
    ".axom-skeleton { border-radius: 10px; background: linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%); background-size: 200% 100%; animation: _axomShimmer 1.4s infinite; margin-bottom: 12px; }\n"
    "@keyframes _axomShimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }\n"
    "[data-axom-reveal] { opacity: 0; transform: translateY(16px); transition: opacity 0.6s ease, transform 0.6s ease; }\n"
    "[data-axom-reveal='zoom'] { transform: scale(0.92); }\n"
    "[data-axom-reveal].axom-visible { opacity: 1; transform: none; }\n"
    "#_axom-toast-box { position: fixed; bottom: 24px; right: 24px; display: flex; flex-direction: column; gap: 10px; z-index: 9999; }\n"
    ".axom-toast { padding: 12px 18px; border-radius: 10px; color: #fff; font-weight: 500; box-shadow: 0 8px 24px rgba(0,0,0,0.18); background: #1e293b; }\n"
    ".axom-toast-safal { background: #059669; }\n"
    ".axom-toast-galti { background: #dc2626; }\n"
    ".axom-toast-chetaavni { background: #d97706; }\n"
    ".axom-tabs { margin: 16px 0; }\n"
    ".axom-tab-bar { display: flex; gap: 8px; border-bottom: 2px solid #e2e8f0; margin-bottom: 14px; }\n"
    ".axom-tab-btn { background: transparent; color: #475569; border-radius: 8px 8px 0 0; padding: 8px 16px; }\n"
    ".axom-tab-btn.active { background: #2563eb; color: #ffffff; }\n"
    ".axom-tab-panel { display: none; }\n"
    ".axom-tab-panel.active { display: block; }\n"
    ".axom-slider { position: relative; max-width: 600px; margin: 16px 0; }\n"
    ".axom-slider img { width: 100%; border-radius: 12px; display: block; }\n"
    ".axom-slider-nav { display: flex; justify-content: space-between; margin-top: 8px; }\n"
    ".axom-badge { display: inline-block; padding: 4px 12px; font-size: 0.85rem; font-weight: 600; border-radius: 999px; background: #dbeafe; color: #1d4ed8; margin-right: 6px; }\n"
    ".axom-avatar { border-radius: 50%; object-fit: cover; display: inline-block; }\n"
    ".axom-accordion { margin: 16px 0; display: flex; flex-direction: column; gap: 10px; }\n"
    ".axom-faq { border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px 16px; background: #ffffff; }\n"
    ".axom-faq summary { cursor: pointer; font-weight: 600; list-style: none; }\n"
    ".axom-faq-body { margin-top: 10px; padding-top: 10px; border-top: 1px solid #e2e8f0; }\n"
    ".axom-menu { position: relative; display: inline-block; margin: 8px 0; }\n"
    ".axom-menu-list { display: none; position: absolute; top: 100%; left: 0; min-width: 180px; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px; box-shadow: 0 10px 24px rgba(0,0,0,0.12); z-index: 50; margin-top: 6px; }\n"
    ".axom-menu-list.open { display: flex; flex-direction: column; gap: 8px; }\n"
    ".axom-codebox { position: relative; background: #0f172a; color: #e2e8f0; border-radius: 10px; padding: 16px; margin: 12px 0; font-family: ui-monospace, SFMono-Regular, monospace; overflow-x: auto; }\n"
    ".axom-codebox pre { margin: 0; white-space: pre-wrap; }\n"
    ".axom-copy-btn { position: absolute; top: 10px; right: 10px; font-size: 0.8rem; padding: 4px 10px; background: #334155; }\n"
    ".axom-pass-wrap { position: relative; display: inline-flex; align-items: center; width: 100%; max-width: 360px; margin-bottom: 12px; }\n"
    ".axom-pass-wrap input { margin-bottom: 0; padding-right: 42px; width: 100%; }\n"
    ".axom-eye-btn { position: absolute; right: 8px; top: 50%; transform: translateY(-50%); background: transparent; color: #475569; padding: 4px 6px; font-size: 1rem; border-radius: 6px; }\n"
    ".axom-qr { display: inline-block; padding: 8px; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; margin: 8px 0; }\n"
    ".axom-counter { font-weight: 700; font-variant-numeric: tabular-nums; display: inline-block; }\n"
    "#_axom-offline-banner { position: fixed; top: 0; left: 0; right: 0; background: #dc2626; color: #ffffff; text-align: center; padding: 10px 16px; font-weight: 600; z-index: 9999; display: none; }\n"
    ".axom-camera { display: flex; flex-direction: column; gap: 10px; max-width: 360px; margin: 12px 0; }\n"
    ".axom-camera video, .axom-cam-preview { width: 100%; border-radius: 10px; border: 1px solid #cbd5e1; }\n"
    ".axom-sign-wrap { display: inline-flex; flex-direction: column; gap: 8px; margin: 12px 0; }\n"
    ".axom-sign-canvas { border: 2px dashed #94a3b8; border-radius: 10px; background: #ffffff; touch-action: none; cursor: crosshair; }\n"
    ".axom-dropzone { border: 2px dashed #3b82f6; border-radius: 12px; padding: 24px; text-align: center; background: #eff6ff; cursor: pointer; margin: 12px 0; transition: background 0.15s ease; }\n"
    ".axom-dropzone.dragover { background: #dbeafe; }\n"
    ".axom-countdown { font-weight: 700; font-variant-numeric: tabular-nums; font-size: 1.25rem; display: inline-block; }\n"
    ".axom-stars { display: inline-flex; gap: 4px; margin: 8px 0; }\n"
    ".axom-star { background: transparent; color: #cbd5e1; font-size: 1.6rem; padding: 2px 4px; border-radius: 4px; }\n"
    ".axom-star.active { color: #f59e0b; }\n"
    "#_axom-read-progress { position: fixed; top: 0; left: 0; height: 4px; width: 0%; background: #2563eb; z-index: 9998; transition: width 0.08s linear; }\n"
    "#_axom-top-btn { position: fixed; bottom: 24px; right: 24px; display: none; z-index: 9997; border-radius: 999px; padding: 10px 16px; box-shadow: 0 8px 20px rgba(0,0,0,0.2); }\n"
    "@keyframes axomFall { 0% { transform: translateY(-10vh) rotate(0deg); opacity: 1; } 100% { transform: translateY(105vh) rotate(540deg); opacity: 0; } }\n"
    ".axom-confetti { position: fixed; top: 0; width: 10px; height: 10px; z-index: 9999; pointer-events: none; animation: axomFall 2.4s linear forwards; }"
)


def to_css_prop(key: str) -> str:
    if key in CSS_PROP_MAP:
        return CSS_PROP_MAP[key]
    if key.startswith("--"):
        return key
    return re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", key).lower()


def _sanitize_css_value(val: str) -> str:
    text = str(val).strip()
    quote = None
    escaped = False
    for ch in text:
        if quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            elif ch in "\r\n":
                raise ValueError("CSS string values cannot contain raw newlines.")
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in ";{}":
            raise ValueError(f"CSS value contains a declaration delimiter: {ch!r}")
        elif ch == "\x00":
            raise ValueError("CSS value contains a null byte.")
    if quote is not None:
        raise ValueError("CSS value contains an unterminated quoted string.")
    if re.search(
        r"url\s*\(\s*(['\"]?)\s*(?:(?:javascript|vbscript)\s*:|data\s*:\s*text/html\s*:)",
        text,
        re.IGNORECASE,
    ):
        raise ValueError("CSS value contains an unsafe URL scheme.")
    return text


def build_css_rule(selector: str, styles: List[Tuple[str, Any]]) -> str:
    lines = [f"{selector} {{"]
    for key, val_expr in styles:
        css_prop = to_css_prop(key)
        raw = val_expr.value if isinstance(val_expr, Literal) else str(val_expr)
        val = _sanitize_css_value(str(raw))
        lines.append(f"  {css_prop}: {val};")
    lines.append("}")
    return "\n".join(lines)
