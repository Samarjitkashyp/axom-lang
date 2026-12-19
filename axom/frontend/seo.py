"""SEO metadata, OpenGraph, Twitter Card, JSON-LD, sitemap.xml, and robots.txt generation."""

import html
import json
from typing import Any, Dict, List, Tuple


def build_seo_head_and_files(
    head_page: Any, page_title: str, routes: List[Any]
) -> Tuple[List[str], str, str, str]:
    """Return (head_lines, html_lang, sitemap_xml, robots_txt)."""
    seo = getattr(head_page, "seo", {}) or {}
    html_lang = html.escape(str(seo.get("bhasha") or seo.get("lang") or "en"))
    head_lines: List[str] = []
    sitemap_xml = ""
    robots_txt = ""
    if not seo:
        return head_lines, html_lang, sitemap_xml, robots_txt

    seo_desc = seo.get("vivaran") or seo.get("description")
    seo_kw = seo.get("shabd") or seo.get("keywords")
    seo_img = seo.get("tasveer") or seo.get("image")
    seo_url = seo.get("pata") or seo.get("url")
    seo_author = seo.get("lekhak") or seo.get("author")
    seo_type = seo.get("prakar") or seo.get("type") or "website"
    seo_index = seo.get("dikhao", seo.get("index", True))
    seo_schema = seo.get("schema")

    if seo_desc:
        head_lines.append(f'  <meta name="description" content="{html.escape(str(seo_desc))}" />')
    if seo_kw:
        head_lines.append(f'  <meta name="keywords" content="{html.escape(str(seo_kw))}" />')
    if seo_author:
        head_lines.append(f'  <meta name="author" content="{html.escape(str(seo_author))}" />')
    robots_val = "index, follow" if seo_index else "noindex, nofollow"
    head_lines.append(f'  <meta name="robots" content="{robots_val}" />')
    if seo_url:
        head_lines.append(f'  <link rel="canonical" href="{html.escape(str(seo_url))}" />')

    # OpenGraph
    head_lines.append(f'  <meta property="og:title" content="{page_title}" />')
    head_lines.append(f'  <meta property="og:type" content="{html.escape(str(seo_type))}" />')
    if seo_desc:
        head_lines.append(f'  <meta property="og:description" content="{html.escape(str(seo_desc))}" />')
    if seo_img:
        head_lines.append(f'  <meta property="og:image" content="{html.escape(str(seo_img))}" />')
    if seo_url:
        head_lines.append(f'  <meta property="og:url" content="{html.escape(str(seo_url))}" />')

    # Twitter / X Card
    tw_card = "summary_large_image" if seo_img else "summary"
    head_lines.append(f'  <meta name="twitter:card" content="{tw_card}" />')
    head_lines.append(f'  <meta name="twitter:title" content="{page_title}" />')
    if seo_desc:
        head_lines.append(f'  <meta name="twitter:description" content="{html.escape(str(seo_desc))}" />')
    if seo_img:
        head_lines.append(f'  <meta name="twitter:image" content="{html.escape(str(seo_img))}" />')

    # JSON-LD Structured Data
    ld_data: Dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": str(seo_schema or "WebSite"),
        "name": head_page.title or head_page.name,
    }
    if seo_desc:
        ld_data["description"] = str(seo_desc)
    if seo_url:
        ld_data["url"] = str(seo_url)
    if seo_img:
        ld_data["image"] = str(seo_img)
    if seo_author:
        ld_data["author"] = {"@type": "Person", "name": str(seo_author)}
    head_lines.append(f'  <script type="application/ld+json">{json.dumps(ld_data, ensure_ascii=False)}</script>')

    # Auto sitemap.xml & robots.txt
    base_url = str(seo_url or "https://example.com").rstrip("/")
    route_paths = [r.path for r in routes] if routes else ["/"]
    url_entries = "\n".join(
        f"  <url><loc>{html.escape(base_url + (p if p.startswith('/') else '/' + p))}</loc></url>"
        for p in route_paths
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    robots_rule = "Allow: /" if seo_index else "Disallow: /"
    robots_txt = f"User-agent: *\n{robots_rule}\nSitemap: {base_url}/sitemap.xml\n"
    return head_lines, html_lang, sitemap_xml, robots_txt
