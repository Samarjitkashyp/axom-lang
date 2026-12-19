"""Modular frontend compiler helpers for AXOM LANG."""

from axom.frontend.css import BASE_CSS, CSS_PROP_MAP, build_css_rule, to_css_prop
from axom.frontend.js_codegen import emit_js_expr, emit_js_stmt
from axom.frontend.optimizer import (
    build_sourcemap,
    content_hash,
    lint_accessibility_and_seo,
    minify_css,
    minify_html,
    minify_js,
    minify_js_with_map,
    minify_js_with_maps,
    purge_unused_css,
)
from axom.frontend.runtime import RUNTIME_JS_HELPERS
from axom.frontend.seo import build_seo_head_and_files

__all__ = [
    "BASE_CSS",
    "CSS_PROP_MAP",
    "RUNTIME_JS_HELPERS",
    "build_css_rule",
    "build_seo_head_and_files",
    "build_sourcemap",
    "content_hash",
    "emit_js_expr",
    "emit_js_stmt",
    "lint_accessibility_and_seo",
    "minify_css",
    "minify_html",
    "minify_js",
    "minify_js_with_map",
    "minify_js_with_maps",
    "purge_unused_css",
    "to_css_prop",
]
