"""Playwright real-browser E2E test suite for AXOM LANG.

Run after installing Playwright:
    pip install playwright
    playwright install chromium
    python -m unittest tests.e2e.test_browser_e2e -v
"""

from __future__ import annotations

import functools
import http.server
import socketserver
import tempfile
import threading
import unittest
from pathlib import Path

from axom.cli import cmd_build

try:
    from playwright.sync_api import sync_playwright

    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False


APP_SOURCE = """
pakdo count = 0
pakdo naam = "Axom"
pakdo linkTarget = "javascript:alert(42)"

rasta "/" => Home
rasta "/about" => About

panna Home {
    sheershak = "E2E Home"
    vishay {
        badaLikho("E2E App")
        likho("Count: " + count)
        likhneKa(naam, "Naam likhein")
        likho("Hello " + naam)
        dabao("Increase") {
            dabanePar {
                count = count + 1
            }
        }
        kadi("Dynamic URL", linkTarget)
        LifeCycle()
        kadi("Go About", "/about")
    }
}

panna About {
    sheershak = "E2E About"
    vishay {
        badaLikho("About Loaded")
        LifeCycle()
        kadi("Back Home", "/")
    }
}

hissa LifeCycle() {
    mount { dikhao("component-mounted") }
    unmount { dikhao("component-unmounted") }
    likho("Lifecycle component")
}
"""


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return


def _start_static_server(directory: Path):
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


@unittest.skipUnless(
    HAS_PLAYWRIGHT,
    "Playwright installed nahi hai. Install karein: pip install playwright && playwright install chromium",
)
class TestBrowserE2E(unittest.TestCase):
    def test_reactive_click_input_ssr_and_lazy_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_file = root / "app.ax"
            out_dir = root / "dist"
            app_file.write_text(APP_SOURCE, encoding="utf-8")

            rc = cmd_build(
                app_file,
                out_dir,
                minify=True,
                hash_assets=True,
                ssr=True,
                split_routes=True,
            )
            self.assertEqual(rc, 0)

            httpd, port = _start_static_server(out_dir)
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch()
                    page = browser.new_page()
                    console_errors = []
                    lifecycle_logs = []
                    page.on(
                        "console",
                        lambda msg: (
                            console_errors.append(msg.text)
                            if msg.type == "error"
                            else lifecycle_logs.append(msg.text)
                            if "component-" in msg.text
                            else None
                        ),
                    )

                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    self.assertIn("E2E App", page.content())
                    self.assertIn("Count: 0", page.text_content("body") or "")
                    self.assertEqual(page.get_by_role("link", name="Dynamic URL").get_attribute("href"), "#")

                    # Verify SSR hydration had zero mismatches
                    mismatches = page.evaluate(
                        "window.__AXOM_HYDRATION_MISMATCHES__ || []"
                    )
                    self.assertEqual(mismatches, [])

                    # Click button -> reactive count updates in real DOM
                    page.get_by_role("button", name="Increase").click()
                    page.wait_for_timeout(100)
                    self.assertIn("Count: 1", page.text_content("body") or "")

                    # Input typing -> live text binding updates
                    inp = page.locator("input").first
                    inp.fill("Samarjit")
                    page.wait_for_timeout(100)
                    self.assertIn("Hello Samarjit", page.text_content("body") or "")

                    # Lazy route navigation -> loads About chunk dynamically
                    page.get_by_role("link", name="Go About").click()
                    page.wait_for_selector("text=About Loaded", timeout=3000)
                    self.assertIn("About Loaded", page.text_content("body") or "")
                    self.assertIn("Lifecycle component", page.text_content("body") or "")
                    page.get_by_role("link", name="Back Home").click()
                    page.wait_for_selector("text=E2E App", timeout=3000)
                    self.assertEqual(lifecycle_logs.count("component-mounted"), 3)
                    self.assertEqual(lifecycle_logs.count("component-unmounted"), 2)

                    self.assertEqual(console_errors, [])
                    browser.close()
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
