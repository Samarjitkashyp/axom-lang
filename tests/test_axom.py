"""Automated tests for AXOM LANG v0.2."""

import tempfile
import unittest
from pathlib import Path
from axom.ast_nodes import PageNode, UIIfNode
from axom.cli import cmd_build, cmd_new
from axom.interpreter import Interpreter
from axom.lexer import Lexer
from axom.parser import ParseError, Parser
from axom.project import create_project, load_program
from axom.transpiler import WebTranspiler


class TestAxomLang(unittest.TestCase):
    def test_variables_if_and_functions(self):
        code = """
        pakdo x = 10
        pakdo y = 20
        kaam jodo(a, b) {
            bhejo a + b
        }
        pakdo sum = jodo(x, y)
        agar sum == 30 {
            dikhao("Sahi hai: " + sum)
        } warna {
            dikhao("Galat hai")
        }
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["Sahi hai: 30"])

    def test_lists_and_loops(self):
        code = """
        pakdo nums = [10, 20, 30]
        dikhao(nums[1])
        har n mein nums {
            dikhao(n)
        }
        pakdo i = 1
        jabtak i <= 2 {
            dikhao("i=" + i)
            i = i + 1
        }
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["20", "10", "20", "30", "i=1", "i=2"])

    def test_web_transpiler_components_input_and_loop(self):
        code = """
        pakdo naam = "Axom"
        pakdo items = ["One", "Two"]
        component Banner(msg) {
            heading(msg)
        }
        page Home {
            title = "Phase 2"
            body {
                Banner("Welcome " + naam)
                input(naam, "Enter name")
                image("logo.png", "Logo")
                link("Home", "/")
                har it mein items {
                    paragraph(it)
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, dev_mode=True)
        self.assertIn("<title>Phase 2</title>", bundle.html)
        self.assertIn("<input ", bundle.html)
        self.assertIn("<img ", bundle.html)
        self.assertIn("<a ", bundle.html)
        self.assertIn('addEventListener("input"', bundle.js)
        self.assertIn("for (const it of items)", bundle.js)
        self.assertIn("/_axom_version", bundle.js)

    def test_multipage_routing(self):
        code = """
        page Home {
            title = "Home Page"
            body {
                heading("Home")
                link("Go About", "/about")
            }
        }
        page About {
            title = "About Page"
            body {
                heading("About")
            }
        }
        route "/" => Home
        route "/about" => About
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('id="axom-page-Home"', bundle.html)
        self.assertIn('id="axom-page-About"', bundle.html)
        self.assertIn("_axomNavigate", bundle.js)
        self.assertIn('"/about"', bundle.js)
        self.assertEqual(bundle.js.count("const _el_link_2 ="), 1)

    def test_cli_build_writes_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ax_file = tmp_path / "site.ax"
            ax_file.write_text('page Home { body { heading("Hello") } }', encoding="utf-8")
            out_dir = tmp_path / "dist"
            code = cmd_build(ax_file, out_dir)
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "index.html").exists())
            self.assertTrue((out_dir / "style.css").exists())
            self.assertTrue((out_dir / "app.js").exists())

    def test_phase1_semantic_html_and_inline_tags(self):
        code = """
        pakdo brand = "Axom"
        page Home {
            title = "Semantic Page"
            body {
                header {
                    id = "hdr"
                    class = "site-header"
                    heading(brand)
                    nav {
                        class = "top-nav"
                        link("Docs", "https://example.com") {
                            id = "ext-docs"
                            class = "nav-link"
                            target = "_blank"
                        }
                    }
                }
                main {
                    section {
                        heading("Section Title", 2)
                        bold("Strong text")
                        lineBreak()
                        italic("Emphasized text")
                        code("let x = 1")
                        divider() {
                            id = "sep"
                            class = "hr-line"
                        }
                    }
                    article {
                        heading("Article Title") {
                            level = 4
                        }
                        paragraph("Body")
                    }
                    aside {
                        heading("Note", 6)
                    }
                }
                footer {
                    id = "ftr"
                    paragraph("End")
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        for tag in ("header", "nav", "main", "section", "article", "aside", "footer"):
            self.assertIn(f"<{tag} ", bundle.html)
            self.assertIn(f"</{tag}>", bundle.html)
        self.assertIn("<h1 ", bundle.html)
        self.assertIn("<h2 ", bundle.html)
        self.assertIn("<h4 ", bundle.html)
        self.assertIn("<h6 ", bundle.html)
        self.assertIn("<strong ", bundle.html)
        self.assertIn("<em ", bundle.html)
        self.assertIn("<code ", bundle.html)
        self.assertIn("<br ", bundle.html)
        self.assertIn("<hr ", bundle.html)
        self.assertIn('id="hdr"', bundle.html)
        self.assertIn('class="site-header"', bundle.html)
        self.assertIn('id="ext-docs"', bundle.html)
        self.assertIn('class="nav-link"', bundle.html)
        self.assertIn('target="_blank"', bundle.html)
        self.assertIn('id="sep"', bundle.html)
        self.assertIn('class="hr-line"', bundle.html)
        self.assertIn('id="ftr"', bundle.html)

    def test_phase1_heading_level_validation_and_component_substitution(self):
        code = """
        component Card(titleText) {
            section {
                class = "card"
                heading(titleText, 3)
                bold("Label: " + titleText)
            }
        }
        page Home {
            body {
                Card("Hello")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("<section ", bundle.html)
        self.assertIn('class="card"', bundle.html)
        self.assertIn("<h3 ", bundle.html)
        self.assertIn("<strong ", bundle.html)
        self.assertIn("Label: ", bundle.js)

        bad_code = 'page Home { body { heading("Oops", 9) } }'
        with self.assertRaises(ParseError):
            Parser(Lexer(bad_code).tokenize()).parse()

    def test_phase2_lists_tables_media_and_loops(self):
        code = """
        pakdo items = ["Alpha", "Beta"]
        pakdo rows = ["Row1", "Row2"]
        pakdo mediaUrl = "https://example.com/video.mp4"
        page Home {
            title = "Phase 2 HTML"
            body {
                list {
                    id = "ul-list"
                    class = "plain-list"
                    item("Static Item")
                }
                list("ordered") {
                    id = "ol-list"
                    har it mein items {
                        item(it)
                    }
                }
                list {
                    ordered = sahi
                    id = "ol-attr"
                    item("First")
                }
                table {
                    id = "tbl"
                    class = "grid"
                    row {
                        headerCell("Name")
                        headerCell("Kind")
                    }
                    har r mein rows {
                        row {
                            cell(r)
                            cell("Dynamic")
                        }
                    }
                }
                video(mediaUrl) {
                    id = "vid"
                    controls = sahi
                }
                audio("https://example.com/song.mp3") {
                    id = "aud"
                    controls = galat
                }
                iframe("https://example.com/embed", "Preview") {
                    id = "frm"
                    class = "embed"
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)

        self.assertIn("<ul ", bundle.html)
        self.assertIn('id="ul-list"', bundle.html)
        self.assertIn('class="plain-list"', bundle.html)
        self.assertIn("<li ", bundle.html)
        self.assertIn("<ol ", bundle.html)
        self.assertIn('id="ol-list"', bundle.html)
        self.assertIn('id="ol-attr"', bundle.html)

        self.assertIn("<table ", bundle.html)
        self.assertIn('id="tbl"', bundle.html)
        self.assertIn('class="grid"', bundle.html)
        self.assertIn("<tr ", bundle.html)
        self.assertIn("<th ", bundle.html)
        self.assertIn("<tbody ", bundle.html)

        self.assertIn("<video ", bundle.html)
        self.assertIn('id="vid"', bundle.html)
        self.assertIn(" controls", bundle.html)
        self.assertIn("<audio ", bundle.html)
        self.assertIn('id="aud"', bundle.html)
        self.assertIn("<iframe ", bundle.html)
        self.assertIn('id="frm"', bundle.html)
        self.assertIn('class="embed"', bundle.html)

        self.assertIn("for (const it of items)", bundle.js)
        self.assertIn('document.createElement("li")', bundle.js)
        self.assertIn("for (const r of rows)", bundle.js)
        self.assertIn('document.createElement("tr")', bundle.js)
        self.assertIn('document.createElement("td")', bundle.js)

    def test_phase2_component_substitution(self):
        code = """
        component MediaCard(label, srcUrl) {
            list {
                item(label)
            }
            table {
                row {
                    headerCell("Asset")
                    cell(label)
                }
            }
            video(srcUrl)
        }
        page Home {
            body {
                MediaCard("Clip", "https://example.com/clip.mp4")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("<ul ", bundle.html)
        self.assertIn("<li ", bundle.html)
        self.assertIn("<table ", bundle.html)
        self.assertIn("<th ", bundle.html)
        self.assertIn("<td ", bundle.html)
        self.assertIn("<video ", bundle.html)
        self.assertIn("Clip", bundle.js)
        self.assertIn("https://example.com/clip.mp4", bundle.js)

    def test_phase3_interactive_forms(self):
        code = """
        pakdo email = ""
        pakdo secret = ""
        pakdo avatar = ""
        pakdo bio = ""
        pakdo country = "India"
        pakdo countries = ["India", "USA"]
        pakdo agree = galat
        pakdo plan = "free"
        pakdo result = ""
        page Home {
            title = "Phase 3 Forms"
            body {
                form {
                    id = "reg-form"
                    class = "form-box"
                    onSubmit {
                        result = email + ":" + country + ":" + plan
                    }
                    label("Email") {
                        id = "lbl-email"
                    }
                    input(email, "you@example.com") {
                        id = "inp-email"
                        type = "email"
                    }
                    input(secret, "Password") {
                        id = "inp-pass"
                        type = "password"
                    }
                    input(avatar, "Upload") {
                        id = "inp-file"
                        type = "file"
                    }
                    textarea(bio, "Bio") {
                        id = "txt-bio"
                    }
                    select(country, countries) {
                        id = "sel-country"
                    }
                    checkbox(agree, "Accept terms") {
                        id = "chk-agree"
                    }
                    radio(plan, "free", "Free") {
                        id = "rad-free"
                    }
                    radio(plan, "pro", "Pro") {
                        id = "rad-pro"
                    }
                    button("Submit") {
                        id = "btn-submit"
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)

        self.assertIn('<form id="reg-form" class="form-box">', bundle.html)
        self.assertIn('<label id="lbl-email"', bundle.html)
        self.assertIn('id="inp-email" type="email"', bundle.html)
        self.assertIn('id="inp-pass" type="password"', bundle.html)
        self.assertIn('id="inp-file" type="file"', bundle.html)
        self.assertIn('<textarea id="txt-bio"', bundle.html)
        self.assertIn('<select id="sel-country"', bundle.html)
        self.assertIn('class="axom-check"', bundle.html)
        self.assertIn('id="chk-agree" type="checkbox"', bundle.html)
        self.assertIn('id="rad-free" type="radio" name="plan"', bundle.html)
        self.assertIn('id="rad-pro" type="radio" name="plan"', bundle.html)
        self.assertIn('id="btn-submit" type="submit"', bundle.html)

        self.assertIn('addEventListener("submit"', bundle.js)
        self.assertIn("e.preventDefault()", bundle.js)
        self.assertIn('addEventListener("input"', bundle.js)
        self.assertIn('addEventListener("change"', bundle.js)
        self.assertIn("Boolean(agree)", bundle.js)
        self.assertIn('plan === "free"', bundle.js)
        self.assertNotIn("inp-file.value =", bundle.js)

    def test_phase3_form_component_substitution(self):
        code = """
        pakdo userBio = ""
        pakdo userRole = "dev"
        pakdo roles = ["dev", "ops"]
        pakdo ok = sahi
        component FormFields(lblText) {
            form {
                label(lblText)
                textarea(userBio, "Enter bio")
                select(userRole, roles)
                checkbox(ok, "Confirmed")
                radio(userRole, "dev", "Developer")
                button("Save")
            }
        }
        page Home {
            body {
                FormFields("Profile")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("<form ", bundle.html)
        self.assertIn("<label ", bundle.html)
        self.assertIn("<textarea ", bundle.html)
        self.assertIn("<select ", bundle.html)
        self.assertIn('type="checkbox"', bundle.html)
        self.assertIn('type="radio"', bundle.html)
        self.assertIn('type="submit"', bundle.html)
        self.assertIn("Profile", bundle.js)

    def test_phase4_meta_favicon_conditional_ui_and_events(self):
        code = """
        pakdo name = ""
        pakdo bio = ""
        pakdo role = "user"
        pakdo roles = ["user", "admin"]
        pakdo active = sahi
        pakdo log = ""

        component ConditionalNote(msg) {
            agar active {
                paragraph("Active: " + msg)
            } warna {
                paragraph("Inactive")
            }
        }

        page Home {
            title = "Phase 4 Page"
            meta("description", "Phase 4 description")
            meta("keywords", "axom,phase4")
            favicon = "https://example.com/icon.png"
            body {
                ConditionalNote(role)
                agar active {
                    heading("Visible", 2)
                } warna agar role == "admin" {
                    heading("Admin Fallback", 2)
                } warna {
                    paragraph("Hidden")
                }
                input(name, "Name") {
                    id = "p4-input"
                    onChange {
                        log = "input-changed"
                    }
                    onKeyPress {
                        log = "input-keypress"
                    }
                }
                textarea(bio, "Bio") {
                    id = "p4-textarea"
                    onChange {
                        log = "textarea-changed"
                    }
                    onKeyPress {
                        log = "textarea-keypress"
                    }
                }
                select(role, roles) {
                    id = "p4-select"
                    onChange {
                        log = "select-changed"
                    }
                }
                checkbox(active, "Active") {
                    id = "p4-checkbox"
                    onChange {
                        log = "checkbox-changed"
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        page = [s for s in program.statements if isinstance(s, PageNode)][0]
        self.assertEqual(page.meta, [("description", "Phase 4 description"), ("keywords", "axom,phase4")])
        self.assertEqual(page.favicon, "https://example.com/icon.png")
        ui_ifs = [el for el in page.body if isinstance(el, UIIfNode)]
        self.assertEqual(len(ui_ifs), 1)
        self.assertIsNotNone(ui_ifs[0].else_body)
        self.assertIsInstance(ui_ifs[0].else_body[0], UIIfNode)

        bundle = WebTranspiler().transpile(program)
        self.assertIn('<meta name="description" content="Phase 4 description" />', bundle.html)
        self.assertIn('<meta name="keywords" content="axom,phase4" />', bundle.html)
        self.assertIn('<link rel="icon" href="https://example.com/icon.png" />', bundle.html)
        self.assertIn('class="axom-if-then"', bundle.html)
        self.assertIn('class="axom-if-else"', bundle.html)
        self.assertIn('style="display:none;"', bundle.html)
        self.assertIn("style.display =", bundle.js)
        self.assertIn('addEventListener("change", _onChange_', bundle.js)
        self.assertIn('addEventListener("keypress", _onKeyPress_', bundle.js)
        self.assertIn("input-changed", bundle.js)
        self.assertIn("input-keypress", bundle.js)
        self.assertIn("textarea-changed", bundle.js)
        self.assertIn("textarea-keypress", bundle.js)
        self.assertIn("select-changed", bundle.js)
        self.assertIn("checkbox-changed", bundle.js)

    def test_phase4_single_file_build(self):
        code = """
        page Home {
            title = "Single File"
            meta("description", "Bundled")
            favicon = "fav.ico"
            body {
                heading("One HTML")
            }
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ax_file = tmp_path / "single.ax"
            ax_file.write_text(code, encoding="utf-8")
            out_dir = tmp_path / "dist"
            exit_code = cmd_build(ax_file, out_dir, single_file=True)
            self.assertEqual(exit_code, 0)
            index_html = out_dir / "index.html"
            self.assertTrue(index_html.exists())
            self.assertFalse((out_dir / "style.css").exists())
            self.assertFalse((out_dir / "app.js").exists())
            content = index_html.read_text(encoding="utf-8")
            self.assertIn("<style>", content)
            self.assertIn("<script>", content)
            self.assertNotIn('href="style.css"', content)
            self.assertNotIn('src="app.js"', content)
            self.assertIn('<meta name="description" content="Bundled" />', content)
            self.assertIn('<link rel="icon" href="fav.ico" />', content)

    def test_phase5_svg_canvas_semantic_and_aria_data_attrs(self):
        code = """
        page FullHtml {
            title = "Phase 5"
            body {
                blockquote {
                    paragraph("Quote text")
                }
                details {
                    summary("More info")
                    paragraph("Hidden details")
                }
                figure {
                    image("pic.png", "Pic")
                    figcaption("Caption")
                }
                svg("<rect width='50' height='50' />", 100, 100) {
                    viewBox = "0 0 100 100"
                    aria_label = "Square"
                    data_icon = "box"
                }
                canvas(320, 180) {
                    id = "board"
                    data_mode = "2d"
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("<blockquote ", bundle.html)
        self.assertIn("<details ", bundle.html)
        self.assertIn("<summary ", bundle.html)
        self.assertIn("<figure ", bundle.html)
        self.assertIn("<figcaption ", bundle.html)
        self.assertIn('<svg ', bundle.html)
        self.assertIn('width="100"', bundle.html)
        self.assertIn('viewBox="0 0 100 100"', bundle.html)
        self.assertIn('aria-label="Square"', bundle.html)
        self.assertIn('data-icon="box"', bundle.html)
        self.assertIn("<rect width='50' height='50' /></svg>", bundle.html)
        self.assertIn('<canvas id="board" data-mode="2d" width="320" height="180"></canvas>', bundle.html)

    def test_phase6_named_styles_hover_mobile_grid_modal_progress(self):
        code = """
        pakdo pct = 50
        pakdo openDlg = galat

        style Card {
            background = "#ffffff"
            padding = "16px"
            hover {
                background = "#f1f5f9"
            }
            mobile {
                padding = "8px"
            }
        }

        page Modern {
            title = "Modern"
            body {
                grid(3, "20px") {
                    box {
                        use Card
                        progress(pct, 100)
                        button("Open") {
                            tooltip = "Open modal"
                            hover {
                                background = "#1e40af"
                            }
                            onClick {
                                openDlg = sahi
                            }
                        }
                    }
                }
                modal(openDlg) {
                    heading("Popup", 2)
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn(".axom-style-Card {", bundle.css)
        self.assertIn(".axom-style-Card:hover {", bundle.css)
        self.assertIn("@media (max-width: 768px)", bundle.css)
        self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", bundle.css)
        self.assertIn('class="axom-box axom-style-Card"', bundle.html)
        self.assertIn('class="axom-grid"', bundle.html)
        self.assertIn('<progress ', bundle.html)
        self.assertIn('<dialog ', bundle.html)
        self.assertIn('title="Open modal"', bundle.html)
        self.assertIn("showModal()", bundle.js)
        self.assertIn(".value = pct;", bundle.js)

    def test_css_phase1_properties_and_camel_case_fallback(self):
        code = """
        page Styled {
            title = "CSS Phase 1"
            style {
                backgroundColor = "#0f172a"
                minHeight = "100vh"
            }
            body {
                header {
                    display = "flex"
                    justifyContent = "space-between"
                    alignItems = "center"
                    paddingTop = "12px"
                    borderRadius = "10px"
                    zIndex = 10
                    backdropFilter = "blur(8px)"
                }
                heading("Title", 2) {
                    fontWeight = "700"
                    letterSpacing = "0.04em"
                    textTransform = "uppercase"
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("background-color: #0f172a;", bundle.css)
        self.assertIn("min-height: 100vh;", bundle.css)
        self.assertIn("justify-content: space-between;", bundle.css)
        self.assertIn("align-items: center;", bundle.css)
        self.assertIn("padding-top: 12px;", bundle.css)
        self.assertIn("border-radius: 10px;", bundle.css)
        self.assertIn("z-index: 10;", bundle.css)
        self.assertIn("backdrop-filter: blur(8px);", bundle.css)
        self.assertIn("font-weight: 700;", bundle.css)
        self.assertIn("letter-spacing: 0.04em;", bundle.css)
        self.assertIn("text-transform: uppercase;", bundle.css)

    def test_css_phase2_pseudo_states_and_keyframes(self):
        code = """
        pakdo txt = ""

        animate FadeIn {
            from {
                opacity = "0"
                transform = "translateY(8px)"
            }
            to {
                opacity = "1"
                transform = "translateY(0)"
            }
        }

        style FancyBox {
            animation = "FadeIn 0.4s ease"
            focus {
                outline = "none"
            }
            active {
                transform = "scale(0.98)"
            }
            disabled {
                opacity = "0.5"
            }
        }

        page AnimPage {
            title = "CSS Phase 2"
            body {
                box {
                    use FancyBox
                    input(txt, "Focus here") {
                        transition = "all 0.2s ease"
                        focus {
                            borderColor = "#2563eb"
                        }
                    }
                    button("Tap") {
                        active {
                            transform = "scale(0.95)"
                        }
                        disabled {
                            opacity = "0.4"
                        }
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("@keyframes FadeIn {", bundle.css)
        self.assertIn("transform: translateY(8px);", bundle.css)
        self.assertIn(".axom-style-FancyBox:focus {", bundle.css)
        self.assertIn(".axom-style-FancyBox:active {", bundle.css)
        self.assertIn(".axom-style-FancyBox:disabled {", bundle.css)
        self.assertIn("animation: FadeIn 0.4s ease;", bundle.css)
        self.assertIn("border-color: #2563eb;", bundle.css)
        self.assertIn("transition: all 0.2s ease;", bundle.css)
        self.assertIn("transform: scale(0.95);", bundle.css)
        self.assertIn("opacity: 0.4;", bundle.css)

    def test_css_phase3_tokens_dark_mode_breakpoints_and_google_font(self):
        code = """
        googleFont("Inter")

        tokens {
            primary = "#2563eb"
            bg = "#ffffff"
        }

        style Surface {
            background = "var(--bg)"
            dark {
                background = "#0f172a"
            }
            tablet {
                padding = "16px"
            }
            desktop {
                padding = "32px"
            }
        }

        page ThemeDemo {
            title = "Tokens"
            body {
                box {
                    use Surface
                    heading("Hello", 2) {
                        color = "var(--primary)"
                        dark {
                            color = "#93c5fd"
                        }
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("https://fonts.googleapis.com/css2?family=Inter:", bundle.html)
        self.assertIn(":root {", bundle.css)
        self.assertIn("--primary: #2563eb;", bundle.css)
        self.assertIn("--bg: #ffffff;", bundle.css)
        self.assertIn("@media (prefers-color-scheme: dark)", bundle.css)
        self.assertIn("@media (max-width: 1024px)", bundle.css)
        self.assertIn("@media (min-width: 1025px)", bundle.css)
        self.assertIn("color: #93c5fd;", bundle.css)

    def test_css_complete_pseudo_elements_structural_and_custom_media(self):
        code = """
        pakdo q = ""

        style Deco {
            before {
                content = "'• '"
            }
            after {
                content = "' ✓'"
            }
            firstChild {
                fontWeight = "700"
            }
            lastChild {
                marginBottom = "0"
            }
            nthChild("2n") {
                backgroundColor = "#f8fafc"
            }
            media("(max-width: 600px)") {
                padding = "8px"
            }
        }

        page FullCss {
            title = "Full CSS"
            body {
                heading("Decorated", 2) {
                    use Deco
                }
                input(q, "Search...") {
                    placeholder {
                        color = "#94a3b8"
                    }
                    media("(min-width: 1200px)") {
                        maxWidth = "500px"
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn(".axom-style-Deco::before {", bundle.css)
        self.assertIn(".axom-style-Deco::after {", bundle.css)
        self.assertIn(".axom-style-Deco:first-child {", bundle.css)
        self.assertIn(".axom-style-Deco:last-child {", bundle.css)
        self.assertIn(".axom-style-Deco:nth-child(2n) {", bundle.css)
        self.assertIn("@media (max-width: 600px) {", bundle.css)
        self.assertIn("::placeholder {", bundle.css)
        self.assertIn("color: #94a3b8;", bundle.css)
        self.assertIn("@media (min-width: 1200px) {", bundle.css)

    def test_css_100_container_supports_layer_and_combinators(self):
        code = """
        style Adv {
            containerType = "inline-size"
            selector("> p") {
                color = "#1e293b"
            }
            attr("[data-open='true']") {
                display = "block"
            }
            container("(min-width: 400px)") {
                padding = "24px"
            }
            supports("(display: grid)") {
                display = "grid"
            }
            layer("utilities") {
                margin = "10px"
            }
        }

        page AdvPage {
            title = "Adv"
            body {
                box {
                    use Adv
                    data_open = "true"
                    paragraph("Child")
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn(".axom-style-Adv > p {", bundle.css)
        self.assertIn(".axom-style-Adv[data-open='true'] {", bundle.css)
        self.assertIn("@container (min-width: 400px) {", bundle.css)
        self.assertIn("@supports (display: grid) {", bundle.css)
        self.assertIn("@layer utilities {", bundle.css)

    def test_image_and_link_direct_hover_and_use_styles(self):
        code = """
        style ZoomImg {
            transition = "transform 0.3s ease"
            hover {
                transform = "scale(1.08)"
            }
        }
        page Gallery {
            title = "Gallery"
            body {
                link("Visit", "https://example.com") {
                    color = "#059669"
                    target = "_blank"
                    hover {
                        color = "#047857"
                    }
                }
                image("photo.jpg", "Photo") {
                    use ZoomImg
                    width = "300px"
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('class="axom-style-ZoomImg"', bundle.html)
        self.assertIn('target="_blank"', bundle.html)
        self.assertIn(".axom-style-ZoomImg:hover {", bundle.css)
        self.assertIn("transform: scale(1.08);", bundle.css)
        self.assertIn("color: #047857;", bundle.css)

    def test_js_phase1_maps_list_methods_and_helpers_interpreter(self):
        code = """
        pakdo user = {"naam": "Axom", "score": 10}
        user.score = 25
        dikhao(user.naam + ":" + user.score)
        pakdo items = ["a", "b"]
        items.add("c")
        dikhao(items.length)
        items.remove(0)
        dikhao(items[0])
        dikhao(upper(trim("  hello  ")))
        dikhao(length("abcde"))
        dikhao(round(3.6))
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["Axom:25", "3", "b", "HELLO", "5", "4"])

    def test_js_phase1_maps_list_methods_and_helpers_web(self):
        code = """
        pakdo user = {"naam": "Samarjit"}
        pakdo todos = ["One"]
        pakdo draft = ""
        page App {
            title = "JS Phase 1"
            body {
                heading(upper(user.naam))
                paragraph("Count: " + todos.length)
                input(draft, "Add...")
                button("Add") {
                    onClick {
                        todos.add(trim(draft))
                        user.naam = "Updated"
                    }
                }
                button("Clear") {
                    onClick {
                        todos.clear()
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('let user = ({"naam": "Samarjit"});', bundle.js)
        self.assertIn("todos.push(String(draft).trim());", bundle.js)
        self.assertIn('user.naam = "Updated";', bundle.js)
        self.assertIn("(todos.length = 0);", bundle.js)
        self.assertIn("String(user.naam).toUpperCase()", bundle.js)
        self.assertIn("todos.length", bundle.js)

    def test_js_phase2_storage_timers_and_browser_helpers(self):
        code = """
        pakdo user = loadData("u", "Guest")
        pakdo ticks = 0
        every(1000) {
            ticks = ticks + 1
        }
        afterDelay(500) {
            saveData("u", user)
        }
        page Demo {
            title = "JS Phase 2"
            body {
                heading("Ticks: " + ticks)
                button("Copy") {
                    onClick {
                        copyText("hi")
                        scrollToTop()
                        navigate("/next")
                        deleteData("u")
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("localStorage.getItem", bundle.js)
        self.assertIn("localStorage.setItem", bundle.js)
        self.assertIn("localStorage.removeItem", bundle.js)
        self.assertIn("setInterval(() => {", bundle.js)
        self.assertIn("setTimeout(() => {", bundle.js)
        self.assertIn("navigator.clipboard?.writeText", bundle.js)
        self.assertIn("window.scrollTo", bundle.js)
        self.assertIn("_axomNavigate", bundle.js)

    def test_js_phase3_try_catch_interpreter(self):
        code = """
        koshish {
            pakdo x = 10 / 0
            dikhao(x)
        } pakdo_error err {
            dikhao("Caught: " + err)
        }
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(len(outputs), 1)
        self.assertIn("Caught:", outputs[0])
        self.assertIn("Division by zero", outputs[0])

    def test_js_phase3_fetch_and_try_catch_web(self):
        code = """
        pakdo headingTitle = "Initial"
        page ApiPage {
            title = "API"
            body {
                heading(headingTitle)
                button("Load") {
                    onClick {
                        koshish {
                            fetchData("https://example.com/data.json", res) {
                                headingTitle = res.name
                            }
                            postData("https://example.com/save", {"ok": sahi}, out) {
                                headingTitle = out.status
                            }
                        } pakdo_error e {
                            dikhao(e)
                        }
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("try {", bundle.js)
        self.assertIn("} catch (e) {", bundle.js)
        self.assertIn('await fetch("https://example.com/data.json")', bundle.js)
        self.assertIn("method: 'POST'", bundle.js)
        self.assertIn("JSON.stringify(({\"ok\": true}))", bundle.js)
        self.assertIn("try { res = await _res.clone().json(); } catch (_) { res = await _res.text(); }", bundle.js)

    def test_js_complete_classes_oop_and_helpers_interpreter(self):
        code = """
        class Counter {
            kaam init(start) {
                yeh.val = start
            }
            kaam inc(by) {
                yeh.val = yeh.val + by
                bhejo yeh.val
            }
        }
        pakdo c = naya Counter(10)
        dikhao(c.inc(5))
        pakdo parts = split("a,b,c", ",")
        dikhao(parts.includes("b"))
        dikhao(parts.join("-"))
        dikhao(replace("hi axom", "axom", "world"))
        dikhao(toNumber("42") + 8)
        dikhao(toText(123))
        pakdo obj = jsonParse("{\\"x\\": 9}")
        dikhao(obj.x)
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["15", "sahi", "a-b-c", "hi world", "50", "123", "9"])

    def test_js_complete_classes_onload_and_helpers_web(self):
        code = """
        class Person {
            kaam init(naam) {
                yeh.naam = naam
            }
            kaam greet() {
                bhejo "Hi " + yeh.naam
            }
        }
        pakdo p = naya Person("Samarjit")
        pakdo msg = ""
        pakdo tags = split("a,b", ",")
        page Home {
            title = "OOP"
            onLoad {
                msg = p.greet()
            }
            body {
                heading(msg)
                paragraph(tags.join(" | "))
                paragraph(toText(toNumber("7") + 3))
                paragraph(jsonStringify({"ok": sahi}))
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("class Person {", bundle.js)
        self.assertIn("constructor(naam) {", bundle.js)
        self.assertIn("this.naam = naam;", bundle.js)
        self.assertIn('new Person("Samarjit")', bundle.js)
        self.assertIn("// onLoad lifecycle", bundle.js)
        self.assertIn("msg = p.greet();", bundle.js)
        self.assertIn('String("a,b").split(String(","))', bundle.js)
        self.assertIn('tags.join(" | ")', bundle.js)
        self.assertIn("JSON.stringify", bundle.js)

    def test_lao_multifile_import_and_circular_safety(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            helper = root / "helper.ax"
            main = root / "main.ax"
            helper.write_text(
                'lao "main.ax"\nkaam greet(naam) {\n    bhejo "Namaste " + naam\n}\n',
                encoding="utf-8",
            )
            main.write_text(
                'lao "helper.ax"\ndikhao(greet("Axom"))\n',
                encoding="utf-8",
            )
            program, watched = load_program(main)
            self.assertEqual(len(watched), 2)
            outputs = []
            Interpreter(output_fn=outputs.append).run(program)
            self.assertEqual(outputs, ["Namaste Axom"])

    def test_create_project_and_axom_naya_structure(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            proj_a = Path(tmpdir) / "mera_app"
            create_project(proj_a, "mera_app")
            for sub in ("sajawat", "dimag", "hisse", "panne"):
                self.assertTrue((proj_a / sub).is_dir())
            self.assertTrue((proj_a / "axom.json").is_file())
            self.assertIn('"lang": "axom"', (proj_a / "axom.json").read_text(encoding="utf-8"))

            proj_b = Path(tmpdir) / "cli_app"
            rc = cmd_new(proj_b)
            self.assertEqual(rc, 0)
            for sub in ("sajawat", "dimag", "hisse", "panne"):
                self.assertTrue((proj_b / sub).is_dir())
            self.assertTrue((proj_b / "axom.json").is_file())

    def test_zero_import_project_build(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            proj_dir = Path(tmpdir) / "zero_app"
            create_project(proj_dir, "zero_app")
            program, watched = load_program(proj_dir)
            watched_names = {p.name for p in watched}
            self.assertTrue({"theme.ax", "app.ax", "navbar.ax", "home.ax", "about.ax"}.issubset(watched_names))

            bundle = WebTranspiler().transpile(program)
            self.assertIn("--primary", bundle.css)
            self.assertIn("CardStyle", bundle.css)
            self.assertIn("dost", bundle.js)
            self.assertIn("count", bundle.js)
            self.assertIn("axom-page-Home", bundle.html)
            self.assertIn("axom-page-About", bundle.html)
            self.assertIn(">Home</a>", bundle.html)
            self.assertIn(">About</a>", bundle.html)
            self.assertIn('"/"', bundle.js)
            self.assertIn('"/about"', bundle.js)

    def test_pure_hinglish_js_rewrite_interpreter(self):
        code = """
        dhancha Gadi {
            kaam init(naam) {
                yeh.naam = naam
            }
            kaam bolo() {
                bhejo bada(yeh.naam)
            }
        }
        pakdo g = naya Gadi("Thar")
        dikhao(g.bolo())
        pakdo items = todDo("a,b", ",")
        items.daalo("c")
        dikhao(items.shamil("c"))
        dikhao(items.jodoText("-"))
        dikhao(lambai(kaato("  hi  ")))
        yaadRakho("k", "val")
        dikhao(yaadLao("k", "none"))
        bhoolJao("k")
        dikhao(yaadLao("k", "gone"))
        """
        outputs = []
        program = Parser(Lexer(code).tokenize()).parse()
        Interpreter(output_fn=outputs.append).run(program)
        self.assertEqual(outputs, ["THAR", "sahi", "a-b-c", "2", "val", "gone"])

    def test_pure_hinglish_js_rewrite_web(self):
        code = """
        dhancha User {
            kaam init(n) {
                yeh.n = n
            }
        }
        pakdo u = naya User(yaadLao("u", "Dost"))
        pakdo items = ["one"]
        pakdo txt = ""
        harBar(1000) {
            txt = "tick"
        }
        thodiDerBaad(500) {
            yaadRakho("u", u.n)
        }
        page Hinglish {
            title = "Hinglish JS"
            khulnePar {
                mangaao("https://example.com/api", res) {
                    txt = res.msg
                }
            }
            body {
                heading(bada(txt))
                input(txt, "Type...") {
                    badalnePar {
                        txt = kaato(txt)
                    }
                    likhnePar {
                        txt = chhota(txt)
                    }
                }
                button("Add") {
                    dabanePar {
                        items.daalo("two")
                        nakalKaro("copied")
                        uparJao()
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("class User {", bundle.js)
        self.assertIn('new User(', bundle.js)
        self.assertIn("setInterval(() => {", bundle.js)
        self.assertIn("setTimeout(() => {", bundle.js)
        self.assertIn('await fetch("https://example.com/api")', bundle.js)
        self.assertIn("localStorage.getItem", bundle.js)
        self.assertIn("localStorage.setItem", bundle.js)
        self.assertIn("items.push(\"two\");", bundle.js)
        self.assertIn("navigator.clipboard?.writeText", bundle.js)
        self.assertIn("window.scrollTo", bundle.js)
        self.assertIn('addEventListener("change"', bundle.js)
        self.assertIn('addEventListener("keypress"', bundle.js)
        self.assertIn('addEventListener("click"', bundle.js)

    def test_pure_hinglish_css_rewrite(self):
        code = """
        rangKhazana {
            neela = "#2563eb"
        }
        chal Upar {
            shuru {
                chhupna = "0"
            }
            ant {
                chhupna = "1"
            }
        }
        roop Card {
            pichhe = "#ffffff"
            rang = "var(--neela)"
            andarJagah = "20px"
            golai = "12px"
            chhaya = "0 4px 12px rgba(0,0,0,0.1)"
            chalchitra = "Upar 0.4s ease"
            uparAanePar {
                ghoomna = "scale(1.03)"
            }
            raat {
                pichhe = "#0f172a"
            }
            chhotaScreen {
                andarJagah = "12px"
            }
            pehle {
                content = "'★'"
            }
        }
        page DesiCss {
            title = "Desi CSS"
            body {
                jaal(2, "16px") {
                    box {
                        lagao Card
                        heading("Hello", 2) {
                            likhaiMota = "700"
                            seedha = "center"
                        }
                        button("Tap") {
                            dabteWaqt {
                                ghoomna = "scale(0.95)"
                            }
                        }
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn(":root {", bundle.css)
        self.assertIn("--neela: #2563eb;", bundle.css)
        self.assertIn("@keyframes Upar {", bundle.css)
        self.assertIn("from {", bundle.css)
        self.assertIn("to {", bundle.css)
        self.assertIn("opacity: 0;", bundle.css)
        self.assertIn(".axom-style-Card {", bundle.css)
        self.assertIn("background: #ffffff;", bundle.css)
        self.assertIn("color: var(--neela);", bundle.css)
        self.assertIn("padding: 20px;", bundle.css)
        self.assertIn("border-radius: 12px;", bundle.css)
        self.assertIn("box-shadow: 0 4px 12px rgba(0,0,0,0.1);", bundle.css)
        self.assertIn("animation: Upar 0.4s ease;", bundle.css)
        self.assertIn(".axom-style-Card:hover {", bundle.css)
        self.assertIn("transform: scale(1.03);", bundle.css)
        self.assertIn("@media (prefers-color-scheme: dark)", bundle.css)
        self.assertIn("@media (max-width: 768px)", bundle.css)
        self.assertIn(".axom-style-Card::before {", bundle.css)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));", bundle.css)
        self.assertIn("font-weight: 700;", bundle.css)
        self.assertIn("text-align: center;", bundle.css)
        self.assertIn(":active {", bundle.css)

    def test_pure_hinglish_html_rewrite(self):
        code = """
        pakdo naam = "Axom"
        pakdo ok = sahi
        pakdo city = "Guwahati"
        pakdo msg = ""

        hissa Banner(txt) {
            sir {
                badaLikho(txt, 2)
            }
        }

        panna Ghar {
            sheershak = "Desi HTML"
            jaankari("description", "Pure Hinglish")
            vishay {
                Banner("Swagat")
                rastaBar {
                    kadi("Home", "/") {
                        kahanKhule = "_blank"
                    }
                }
                mukhya {
                    bhaag {
                        pehchan = "main-sec"
                        shreni = "hero"
                        likho("Hello")
                        mota("Bold")
                        tirchha("Italic")
                        rekha()
                        nayiLine()
                        suchi {
                            bindu("Ek")
                        }
                        taalika {
                            pankti {
                                sirKhana("Col")
                            }
                            pankti {
                                khana("Val")
                            }
                        }
                        kagaz {
                            chhap("Name")
                            likhneKa(naam, "Enter")
                            badaLikhneKa(msg, "Bio")
                            chuno(city, ["Guwahati", "Delhi"])
                            tikLagao(ok, "Agree")
                            dabao("Save")
                            bhejnePar {
                                msg = "Saved"
                            }
                        }
                        pragati(50, 100)
                    }
                }
                pair {
                    likho("End")
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("<title>Desi HTML</title>", bundle.html)
        self.assertIn('<meta name="description" content="Pure Hinglish" />', bundle.html)
        self.assertIn("<header ", bundle.html)
        self.assertIn("<nav ", bundle.html)
        self.assertIn("<main ", bundle.html)
        self.assertIn('<section id="main-sec" class="hero">', bundle.html)
        self.assertIn("<footer ", bundle.html)
        self.assertIn("<strong ", bundle.html)
        self.assertIn("<em ", bundle.html)
        self.assertIn("<hr ", bundle.html)
        self.assertIn("<br ", bundle.html)
        self.assertIn("<ul ", bundle.html)
        self.assertIn("<li ", bundle.html)
        self.assertIn("<table ", bundle.html)
        self.assertIn("<th ", bundle.html)
        self.assertIn("<td ", bundle.html)
        self.assertIn("<form ", bundle.html)
        self.assertIn("<label ", bundle.html)
        self.assertIn("<textarea ", bundle.html)
        self.assertIn("<select ", bundle.html)
        self.assertIn("<progress ", bundle.html)
        self.assertIn('target="_blank"', bundle.html)

    def test_static_asset_folders_copied_on_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "my_site"
            create_project(proj, "my_site")
            self.assertTrue((proj / "tasveerein").is_dir())
            (proj / "tasveerein" / "pic.png").write_bytes(b"PNGDATA")
            (proj / "images").mkdir()
            (proj / "images" / "logo.png").write_bytes(b"LOGODATA")
            out_dir = root / "dist"
            code = cmd_build(proj, out_dir)
            self.assertEqual(code, 0)
            self.assertEqual((out_dir / "tasveerein" / "pic.png").read_bytes(), b"PNGDATA")
            self.assertEqual((out_dir / "images" / "logo.png").read_bytes(), b"LOGODATA")

    def test_unique_frontend_superpowers(self):
        code = """
        pakdo naam = ""
        pakdo q = ""
        pakdo items = ["Mango", "Apple", "Banana"]

        panna Demo {
            sheershak = "Unique"
            vishay {
                dabba {
                    dikhnePar = "zoom"
                    raat {
                        pichhe = "#1e293b"
                    }
                    dabao("Theme") {
                        dabanePar {
                            themeBadlo()
                            sandeshDikhao("Saved!", "safal")
                            downloadKaro("out.txt", "hello")
                        }
                    }
                }
                intezarBox("100%", "50px")
                kagaz {
                    likhneKa(naam, "Name") {
                        zaroori = sahi
                        kamSeKam = 3
                        galatSandesh = "Min 3 chars"
                    }
                    dabao("Go")
                    bhejnePar {
                        sandeshDikhao("OK", "safal")
                    }
                }
                suchi {
                    har it mein khojo(items, q) {
                        bindu(it)
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('data-axom-reveal="zoom"', bundle.html)
        self.assertIn('class="axom-skeleton"', bundle.html)
        self.assertIn('class="axom-err"', bundle.html)
        self.assertIn("body.axom-dark", bundle.css)
        self.assertIn("@keyframes _axomShimmer", bundle.css)
        self.assertIn("_axomToggleTheme()", bundle.js)
        self.assertIn("_axomToast(", bundle.js)
        self.assertIn("_axomDownload(", bundle.js)
        self.assertIn("_axomSearch(items, q)", bundle.js)
        self.assertIn("_axomValidateForm(", bundle.js)
        self.assertIn("IntersectionObserver", bundle.js)

    def test_widgets_tabs_slider_badge_and_avatar(self):
        code = """
        pakdo imgs = ["a.jpg", "b.jpg"]
        panna App {
            sheershak = "Widgets"
            vishay {
                chehra("me.jpg", "52px")
                billa("New")
                tabBox {
                    tab("First") {
                        likho("One")
                    }
                    tab("Second") {
                        tasveerSlider(imgs)
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('class="axom-avatar"', bundle.html)
        self.assertIn("width: 52px;", bundle.css)
        self.assertIn('class="axom-badge"', bundle.html)
        self.assertIn('class="axom-tabs"', bundle.html)
        self.assertIn('class="axom-tab-btn active"', bundle.html)
        self.assertIn('class="axom-slider"', bundle.html)
        self.assertIn("function _axomSlide(", bundle.js)
        self.assertIn("axom-tab-btn", bundle.js)

    def test_widgets_plus_faq_menu_codebox_and_jaanch(self):
        code = """
        panna Plus {
            sheershak = "Plus"
            vishay {
                menuBox("Actions") {
                    kadi("Home", "/")
                }
                codeBox("pakdo x = 1")
                sawaalJawaab {
                    sawaal("Kya hai?") {
                        likho("AXOM!")
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('class="axom-menu"', bundle.html)
        self.assertIn('class="axom-menu-list"', bundle.html)
        self.assertIn('class="axom-codebox"', bundle.html)
        self.assertIn('class="axom-copy-btn"', bundle.html)
        self.assertIn('class="axom-accordion"', bundle.html)
        self.assertIn('class="axom-faq"', bundle.html)
        self.assertIn("axom-menu-btn", bundle.js)
        self.assertIn("axom-copy-btn", bundle.js)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ok_file = tmp_path / "ok.ax"
            ok_file.write_text(code, encoding="utf-8")
            from axom.cli import cmd_check, main as cli_main
            self.assertEqual(cmd_check(ok_file), 0)

            bad_file = tmp_path / "bad.ax"
            bad_file.write_text("pakdo x =", encoding="utf-8")
            self.assertEqual(cli_main(["jaanch", str(bad_file)]), 1)

    def test_hinglish_aliases_khancha_soochi_likhai_sundar(self):
        code = """
        sundarLikhai("Poppins")
        panna P {
            sheershak = "Pure"
            vishay {
                soochiMenu("Vikalp") {
                    kadi("Ghar", "/")
                }
                likhaiBox("pakdo a = 1")
                khanchaBox {
                    khancha("Ek") {
                        likho("Pehla")
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("family=Poppins:", bundle.html)
        self.assertIn('class="axom-menu"', bundle.html)
        self.assertIn('class="axom-codebox"', bundle.html)
        self.assertIn('class="axom-tabs"', bundle.html)

    def test_unique_v23_voice_qr_counter_eye_share_print_net(self):
        code = """
        pakdo bolText = ""
        pakdo secretPass = ""
        netJaanch()
        panna Home {
            sheershak = "V23"
            vishay {
                likhneKa(secretPass, "Password") {
                    type = "password"
                    aankhDikhao = sahi
                }
                qrBanao("https://axom.dev", "180px")
                gintiChalaao(999, "2s")
                dabao("Bol") {
                    onClick {
                        bolkarBatao("Namaste")
                        awaazLikho(bolText)
                        baanto("AXOM", "Hi", "https://axom.dev")
                        chhapaaiKaro()
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('class="axom-pass-wrap"', bundle.html)
        self.assertIn('class="axom-eye-btn"', bundle.html)
        self.assertIn('class="axom-qr"', bundle.html)
        self.assertIn('class="axom-counter"', bundle.html)
        self.assertIn('data-target="999"', bundle.html)
        self.assertIn('data-duration="2s"', bundle.html)
        self.assertIn("_axomSpeak(", bundle.js)
        self.assertIn("_axomListen(", bundle.js)
        self.assertIn("bolText = _v", bundle.js)
        self.assertIn("_axomShare(", bundle.js)
        self.assertIn("_axomPrint()", bundle.js)
        self.assertIn("_axomNetWatch()", bundle.js)
        self.assertIn("_axomQrSvg(", bundle.js)

    def test_unique_v24_all_12_frontend_features(self):
        code = """
        pakdo pic = ""
        pakdo sign = ""
        pakdo doc = ""
        pakdo stars = 3
        pakdo draft = ""
        pakdo pasted = ""
        pakdo msgs = {"en": "Hello", "hi": "Namaste"}
        padhaiPatrika()
        uparJaao()
        shortcut("Ctrl+K") {
            jashnManao()
        }
        panna Home {
            sheershak = "V24"
            vishay {
                likho(bhasha(msgs))
                likho(padhneKaSamay(draft))
                likho(shabdGino(draft))
                photoKheencho(pic)
                dastkhatBox(sign)
                fileDaalo(doc, "Drop here")
                ulatiGinti("2026-12-31 23:59:59")
                sitareDo(stars, 5)
                likhneKa(draft, "Draft...") {
                    kachaBachao = sahi
                }
                dabao("Lang") {
                    onClick {
                        bhashaBadlo("hi")
                        nakalKaro("CODE100")
                        chipkaao(pasted)
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('class="axom-camera"', bundle.html)
        self.assertIn('class="axom-sign-wrap"', bundle.html)
        self.assertIn('class="axom-dropzone"', bundle.html)
        self.assertIn('class="axom-countdown"', bundle.html)
        self.assertIn('class="axom-stars"', bundle.html)
        self.assertIn("_axomSetLang(", bundle.js)
        self.assertIn("_axomLangText(", bundle.js)
        self.assertIn("_axomConfetti()", bundle.js)
        self.assertIn("_axomReadTime(", bundle.js)
        self.assertIn("_axomWordCount(", bundle.js)
        self.assertIn("_axomCopy(", bundle.js)
        self.assertIn("_axomPaste(", bundle.js)
        self.assertIn("_axomScrollTopBtn()", bundle.js)
        self.assertIn("_axomScrollProgress()", bundle.js)
        self.assertIn("_axomMatchShortcut(e,", bundle.js)
        self.assertIn("axom_draft_draft", bundle.js)

    def test_unique_v25_hinglish_seo_og_jsonld_sitemap_robots(self):
        code = """
        rasta "/" => Home
        rasta "/blog" => Blog
        panna Home {
            sheershak = "AXOM SEO Home"
            khojPehchaan {
                vivaran = "Pure Hinglish SEO description"
                shabd = "axom, seo, hinglish"
                tasveer = "https://axom.dev/og.png"
                pata = "https://axom.dev/"
                lekhak = "Samarjit"
                bhasha = "hi-IN"
                prakar = "website"
                dikhao = sahi
                schema = "SoftwareApplication"
            }
            vishay {
                badaLikho("SEO Ready")
            }
        }
        panna Blog {
            sheershak = "AXOM Blog"
            vishay {
                badaLikho("Blog")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn('<html lang="hi-IN">', bundle.html)
        self.assertIn('<meta name="description" content="Pure Hinglish SEO description" />', bundle.html)
        self.assertIn('<meta name="keywords" content="axom, seo, hinglish" />', bundle.html)
        self.assertIn('<meta name="robots" content="index, follow" />', bundle.html)
        self.assertIn('<link rel="canonical" href="https://axom.dev/" />', bundle.html)
        self.assertIn('<meta property="og:title" content="AXOM SEO Home" />', bundle.html)
        self.assertIn('<meta property="og:image" content="https://axom.dev/og.png" />', bundle.html)
        self.assertIn('<meta name="twitter:card" content="summary_large_image" />', bundle.html)
        self.assertIn('<script type="application/ld+json">', bundle.html)
        self.assertIn('"@type": "SoftwareApplication"', bundle.html)
        self.assertIn("<loc>https://axom.dev/</loc>", bundle.sitemap_xml)
        self.assertIn("<loc>https://axom.dev/blog</loc>", bundle.sitemap_xml)
        self.assertIn("Sitemap: https://axom.dev/sitemap.xml", bundle.robots_txt)

    def test_frontend_phases_f2_component_state_slots_scoped_css_and_f3_dynamic_routes_and_f4_minify_lint(self):
        code = """
        rasta "/" => Home
        rasta "/users/:id" => UserProfile
        rasta "*" => NotFound

        hissa CounterCard(cardTitle) {
            roop {
                pichheRang = "#f1f5f9"
                golai = "12px"
            }
            stithi count = 0
            badaLikho(cardTitle, 2)
            likho("Count: " + count)
            dabao("+1") {
                dabanePar {
                    count = count + 1
                }
            }
            andar()
        }

        panna Home {
            sheershak = "Home"
            vishay {
                CounterCard("Card A") {
                    likho("Slot A")
                }
                CounterCard("Card B") {
                    likho("Slot B")
                }
                tasveer("pic.png")
            }
        }

        panna UserProfile {
            sheershak = "Profile"
            vishay {
                likho("User: " + raastaParam("id") + " Q: " + queryParam("tab"))
                dabao("Back") {
                    dabanePar {
                        jaao("/")
                    }
                }
            }
        }

        panna NotFound {
            sheershak = "404"
            vishay {
                badaLikho("Page Nahi Mila")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, minify=True)

        # F2: Isolated component state, slots, and scoped CSS
        self.assertIn("_c1_count", bundle.js)
        self.assertIn("_c2_count", bundle.js)
        self.assertIn("_c1_count=(_c1_count+1)" if False else "_c1_count = (_c1_count + 1)", bundle.js)
        self.assertIn('class="axom-comp-CounterCard"', bundle.html)
        self.assertIn(".axom-comp-CounterCard{", bundle.css)
        self.assertIn("Slot A", bundle.html)
        self.assertIn("Slot B", bundle.html)

        # F3: Dynamic routing, queryParam, 404 wildcard, jaao()
        self.assertIn("_axomMatchRoute(", bundle.js)
        self.assertIn("_axomRouteParams[String(\"id\")]", bundle.js)
        self.assertIn("URLSearchParams(location.search).get(String(\"tab\"))", bundle.js)
        self.assertIn("_axomNavigate(String(\"/\"), true)", bundle.js)

        # F4: Minifier & A11y/SEO Linter
        self.assertNotIn("\n  ", bundle.html)
        self.assertNotIn("// Generated by AXOM LANG", bundle.js)
        from axom.frontend import lint_accessibility_and_seo
        warnings = lint_accessibility_and_seo(program)
        self.assertTrue(any("alt" in w for w in warnings))
        self.assertTrue(any("khojPehchaan" in w for w in warnings))

    def test_frontend_phase_f5_default_props_lifecycle_route_guard_hash_purge_geo_ws(self):
        code = """
        jsLao "./custom_analytics.js"
        pakdo isLoggedIn = galat
        pakdo lat = 0
        pakdo lon = 0
        pakdo wsMsg = ""

        rasta "/" => Home
        rasta "/admin" => Admin raksha isLoggedIn

        hissa GreetCard(headingText = "Default Title") {
            stithi hits = 0
            khulnePar {
                hits = hits + 1
            }
            badaLikho(headingText, 2)
            likho("Hits: " + hits)
        }

        panna Home {
            sheershak = "Home"
            vishay {
                GreetCard()
                dabao("Geo & WS") {
                    dabanePar {
                        jagahBatao(lat, lon)
                        taarJodo("wss://echo.websocket.events", wsMsg)
                    }
                }
            }
        }

        panna Admin {
            sheershak = "Admin"
            vishay {
                badaLikho("Secret Admin")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, minify=True, hash_assets=True)

        # Default props + component onMount lifecycle
        self.assertIn("Default Title", bundle.html)
        self.assertIn("_c1_hits = (_c1_hits + 1)", bundle.js)
        # Route guard + external JS import
        self.assertIn("_axomGuards", bundle.js)
        self.assertIn("./custom_analytics.js", bundle.html)
        # Asset hashing + unused CSS purge
        self.assertRegex(bundle.css_filename, r"^style\.[0-9a-f]{8}\.css$")
        self.assertRegex(bundle.js_filename, r"^app\.[0-9a-f]{8}\.js$")
        self.assertIn(bundle.css_filename, bundle.html)
        self.assertIn(bundle.js_filename, bundle.html)
        self.assertNotIn(".axom-skeleton", bundle.css)
        # Geolocation + WebSocket
        self.assertIn("_axomGeo(", bundle.js)
        self.assertIn("_axomWs(", bundle.js)

    def test_frontend_v28_dirty_check_ssr_sourcemap_split_and_contrast_audit(self):
        code = """
        pakdo titleText = "Namaste"
        pakdo modalOpen = galat
        rasta "/" => Home
        rasta "/about" => About

        panna Home {
            sheershak = "Home"
            vishay {
                badaLikho(titleText) {
                    rang = "#cccccc"
                    pichheRang = "#ffffff"
                }
                khidki(modalOpen) {
                    likho("Dialog")
                }
            }
        }

        panna About {
            sheershak = "About"
            vishay {
                likho("About")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, ssr=True, sourcemap=True, split_routes=True)

        # Dirty-check reactive cache + modal focus trap
        self.assertIn("const _axomPrev = {};", bundle.js)
        self.assertIn('role="dialog" aria-modal="true"', bundle.html)
        self.assertIn("e.key !== 'Tab'", bundle.js)

        # SSR state snapshot & hydration marker
        self.assertIn('data-axom-hydrated="true"', bundle.html)
        self.assertIn('id="__AXOM_STATE__"', bundle.html)
        self.assertIn('"titleText": "Namaste"', bundle.html)

        # Source map + route chunks
        self.assertIn("//# sourceMappingURL=app.js.map", bundle.js)
        self.assertIn('"version":3', bundle.sourcemap_json)
        self.assertIn("chunk-axom-page-About.js", bundle.chunks)
        self.assertIn("__AXOM_MOUNT_PAGE", bundle.chunks["chunk-axom-page-About.js"])
        self.assertNotIn('id="axom-page-About" class="axom-page" style="display:none;">\n', bundle.html)

        # WCAG Contrast Audit
        from axom.frontend import lint_accessibility_and_seo
        warnings = lint_accessibility_and_seo(program)
        self.assertTrue(any("contrast" in w for w in warnings))

    def test_v29_brace_balanced_css_purge_safe_minifier_vlq_sourcemap_and_ssr_prerender(self):
        from pathlib import Path
        import axom
        from axom.frontend import minify_js, purge_unused_css

        # 1. Brace-balanced CSS purge removes whole multi-line unused .axom-* blocks cleanly
        sample_css = (
            ".axom-unused {\n  color: red;\n  padding: 10px;\n}\n"
            ".axom-used {\n  color: green;\n}"
        )
        purged = purge_unused_css(sample_css, '<div class="axom-used"></div>', "")
        self.assertNotIn(".axom-unused", purged)
        self.assertNotIn("padding: 10px", purged)
        self.assertIn(".axom-used", purged)

        # 2. String-safe JS minifier keeps URLs intact while stripping comments
        js_sample = '// top comment\nconst url = "https://axom.dev/docs";\nconst x = 1; // inline'
        min_js = minify_js(js_sample)
        self.assertIn('"https://axom.dev/docs"', min_js)
        self.assertNotIn("top comment", min_js)
        self.assertNotIn("inline", min_js)

        # 3. Real SSR HTML pre-rendering + VLQ source map + lazy route chunk
        code = """
        pakdo user = "Samarjit"
        pakdo greet = "Namaste " + user
        rasta "/" => Home
        rasta "/about" => About
        panna Home {
            sheershak = "Home"
            vishay {
                badaLikho(greet)
            }
        }
        panna About {
            sheershak = "About"
            vishay {
                likho("Lazy About Content")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, ssr=True, sourcemap=True, split_routes=True)
        self.assertIn(">Namaste Samarjit</h1>", bundle.html)
        self.assertIn(";", bundle.sourcemap_json)
        self.assertIn("Lazy About Content", bundle.chunks["chunk-axom-page-About.js"])
        self.assertNotIn("Lazy About Content", bundle.html)

        # 4. Version sync check
        pyproj = Path(__file__).resolve().parent.parent / "pyproject.toml"
        self.assertIn(f'version = "{axom.__version__}"', pyproj.read_text(encoding="utf-8"))

    def test_v30_css_string_minifier_js_regex_ssr_xss_hydration_and_js_chunks(self):
        from axom.frontend import minify_css, minify_js

        # 1. CSS minifier preserves spaces inside quoted strings (e.g. "Hello: World")
        css_in = '.message::after { content: "Hello: World"; color: #000; }'
        css_out = minify_css(css_in)
        self.assertIn('content:"Hello: World";', css_out)

        # 2. JS minifier preserves regex literals containing //
        js_in = 'const re = /https?:\\/\\/example\\.com/;\n// real comment\nconst y = 2;'
        js_out = minify_js(js_in)
        self.assertIn('/https?:\\/\\/example\\.com/', js_out)
        self.assertNotIn("real comment", js_out)

        # 3. SSR XSS-safe serialization + computed state + hydration + page-specific JS chunk extraction
        code = """
        pakdo xss = "</script><script>alert(1)</script>"
        pakdo user = "Samarjit"
        pakdo greet = "Namaste " + user
        rasta "/" => Home
        rasta "/about" => About
        panna Home {
            sheershak = "Home"
            vishay {
                badaLikho(greet)
            }
        }
        panna About {
            sheershak = "About"
            vishay {
                dabao("AboutAction") {
                    dabanePar {
                        dikhao("About clicked")
                    }
                }
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, ssr=True, split_routes=True, sourcemap=True)
        # Script-safe SSR escaping & computed state
        self.assertNotIn("</script><script>alert(1)", bundle.html)
        self.assertIn("\\u003c/script\\u003e", bundle.html)
        self.assertIn('"greet": "Namaste Samarjit"', bundle.html)
        self.assertIn("window.__AXOM_INITIAL_STATE__", bundle.js)
        # Page-specific click handler moved into About chunk, NOT in main app.js
        about_chunk = bundle.chunks["chunk-axom-page-About.js"]
        self.assertIn("About clicked", about_chunk)
        self.assertNotIn("About clicked", bundle.js)
        self.assertIn("s.onerror", bundle.js)

    def test_v32_unified_mount_ssr_restore_flag_conflict_dup_routes_regex_css_multi_and_minify_map(self):
        import json
        from axom.frontend import minify_js, purge_unused_css
        from axom.transpiler import TranspileError

        # 1. Unified _axomBindEvents() inside __AXOM_MOUNT_PAGE + axomBound guard
        # 2. SSR state actually hydrates generated variables
        code = """
        pakdo user = "Samarjit"
        pakdo nameInput = ""
        rasta "/" => Home
        rasta "/about" => About
        panna Home {
            sheershak = "Home"
            vishay { badaLikho(user) }
        }
        panna About {
            sheershak = "About"
            vishay { likhneKa(nameInput, "Name...") }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(
            program, ssr=True, split_routes=True, minify=True, sourcemap=True
        )
        self.assertIn("function _axomBindEvents()", bundle.js)
        self.assertIn("_axomBindEvents(); _axomMountWidgets(el); _axomRender();", bundle.js)
        self.assertIn("dataset.axomBound", bundle.js)
        self.assertIn('user=_hs["user"]', bundle.js.replace(" ", ""))
        sm = json.loads(bundle.sourcemap_json)
        # Post-minify sourcemap segment count matches minified JS line count (minus comment line)
        js_code_lines = [ln for ln in bundle.js.splitlines() if not ln.startswith("//# sourceMappingURL=")]
        self.assertEqual(len(sm["mappings"].split(";")), len(js_code_lines))

        # 3. --single-file + --split conflict rejected
        with self.assertRaises(TranspileError):
            WebTranspiler().transpile(program, single_file=True, split_routes=True)

        # 4. Duplicate route rejected
        dup_code = """
        rasta "/" => A
        rasta "/" => B
        panna A { sheershak = "A" vishay { likho("A") } }
        panna B { sheershak = "B" vishay { likho("B") } }
        """
        dup_prog = Parser(Lexer(dup_code).tokenize()).parse()
        with self.assertRaises(TranspileError):
            WebTranspiler().transpile(dup_prog)

        # 5. Keyword-preceded regex literal preserved by minify_js
        js_in = "function getPattern() { return /https?:\\/\\/example\\.com/; } // comment"
        self.assertIn("/https?:\\/\\/example\\.com/", minify_js(js_in))
        self.assertNotIn("comment", minify_js(js_in))

        # 6. Multi-selector CSS rule preserved if at least one .axom-* selector is used
        css_in = ".axom-old, .axom-active { display: flex; }\n.axom-dead { color: red; }"
        purged = purge_unused_css(css_in, '<div class="axom-active"></div>', "")
        self.assertIn(".axom-old, .axom-active", purged)
        self.assertNotIn(".axom-dead", purged)

    def test_v33_transpiler_reset_widget_mount_css_comments_is_selector_sourcemap_and_jaanch(self):
        import json
        from axom.frontend import minify_js_with_map, purge_unused_css

        # 1. Reusing same WebTranspiler() instance does not leak stale state
        compiler = WebTranspiler()
        p1 = Parser(Lexer('panna P1 { sheershak = "One" vishay { badaLikho("First") } }').tokenize()).parse()
        p2 = Parser(Lexer('panna P2 { sheershak = "Two" vishay { likho("Second") } }').tokenize()).parse()
        b1 = compiler.transpile(p1)
        b2 = compiler.transpile(p2)
        self.assertIn("First", b1.html)
        self.assertNotIn("First", b2.html)
        self.assertIn("Second", b2.html)

        # 2. _axomMountWidgets(el) called on lazy page mount with axomWidgetBound guard
        lazy_src = """
        rasta "/" => Home
        rasta "/widgets" => Widgets
        panna Home { sheershak = "Home" vishay { likho("Hi") } }
        panna Widgets {
            sheershak = "Widgets"
            vishay {
                khanchaBox { khancha("A") { likho("Tab A") } }
            }
        }
        """
        lazy_prog = Parser(Lexer(lazy_src).tokenize()).parse()
        lazy_bundle = WebTranspiler().transpile(lazy_prog, split_routes=True)
        self.assertIn("function _axomMountWidgets(", lazy_bundle.js)
        self.assertIn("_axomMountWidgets(el)", lazy_bundle.js)
        self.assertIn("axomWidgetBound", lazy_bundle.js)

        # 3. CSS purge strips /* { } */ comments, supports :is(...) parens, and preserves js_text classes
        css_in = "/* fake { brace } */\n:is(.axom-a, .axom-b) { color: red; }\n.axom-dyn { color: blue; }\n.axom-unused { color: gray; }"
        purged = purge_unused_css(css_in, '<div class="axom-b"></div>', 'el.classList.add("axom-dyn")')
        self.assertIn(":is(.axom-a, .axom-b)", purged)
        self.assertIn(".axom-dyn", purged)
        self.assertNotIn(".axom-unused", purged)

        # 4. Multiline template literal preserved across lines in minify_js_with_map
        js_tmpl = "const s = `line1\n// keep inside template\nline3`;\n// real comment\nconst z = 1;"
        min_tmpl, _ = minify_js_with_map(js_tmpl, {4: 10})
        self.assertIn("// keep inside template", min_tmpl)
        self.assertNotIn("real comment", min_tmpl)

        # 5. Unmapped lines in sourcemap produce empty segments instead of fake line numbers
        sm = json.loads(WebTranspiler().transpile(p2, sourcemap=True).sourcemap_json)
        self.assertIn(";;", sm["mappings"])

    def test_v34_template_whitespace_preserve_unmount_cleanup_sourcemap_col_and_js_codegen(self):
        import json
        from axom.frontend import build_sourcemap, minify_js

        # 1. Multiline template literal preserves internal indentation/whitespace
        js_tmpl = "const msg = `\n    Hello World\n      Welcome to AXOM\n`;\nconst a = 1;"
        min_out = minify_js(js_tmpl)
        self.assertIn("    Hello World", min_out)
        self.assertIn("      Welcome to AXOM", min_out)

        # 2. _axomUnmountWidgets cleanup lifecycle clears timers, camera streams, mouseup listeners
        src = """
        rasta "/" => Home
        rasta "/cam" => Cam
        panna Home { sheershak = "Home" vishay { likho("Home") } }
        panna Cam { sheershak = "Cam" vishay { ulatiGinti("2026-12-31 23:59:59") } }
        """
        prog = Parser(Lexer(src).tokenize()).parse()
        bundle = WebTranspiler().transpile(prog)
        self.assertIn("function _axomUnmountWidgets(", bundle.js)
        self.assertIn("_axomUnmountWidgets(el)", bundle.js)
        self.assertIn("clearInterval(el._axomTimerId)", bundle.js)
        self.assertIn("getTracks()", bundle.js)
        self.assertIn("_axomAC.abort()", bundle.js)

        # 3. Column-aware Base64-VLQ sourcemap encoding
        sm = json.loads(build_sourcemap("app.js", line_count=2, col_map={0: (1, 4), 1: (2, 8)}))
        self.assertEqual(sm["mappings"], "AAAI;AACI")

    def test_v35_abort_controller_camera_race_real_iso_qr_and_node_runtime_execution(self):
        import subprocess
        from axom.frontend.runtime import RUNTIME_JS_HELPERS

        # 1. AbortController & camera async race guard in generated JS
        src = """
        rasta "/" => Home
        rasta "/widgets" => Widgets
        panna Home { sheershak = "Home" vishay { qrBanao("https://axom.dev", "160px") } }
        panna Widgets { sheershak = "Widgets" vishay { ulatiGinti("2026-12-31 23:59:59") } }
        """
        bundle = WebTranspiler().transpile(Parser(Lexer(src).tokenize()).parse(), sourcemap=True)
        self.assertIn("new AbortController()", bundle.js)
        self.assertIn("_axomAC.abort()", bundle.js)
        self.assertIn("cam.dataset.axomActive !== '1'", bundle.js)

        # 2. Real ISO-18004 QR encoder executed in Node.js (GF(256) Reed-Solomon + V1 21x21 + V2 25x25)
        qr_fn = next(h for h in RUNTIME_JS_HELPERS if "function _axomQrSvg" in h)
        node_script = (
            qr_fn
            + "\nconst s1 = _axomQrSvg('AXOM', '160px');"
            + "\nconst s2 = _axomQrSvg('https://github.com/Samarjitkashyp/axom-lang', '200px');"
            + "\nif (!s1.includes('viewBox=\"0 0 25 25\"')) throw new Error('Expected V1 21+4=25 viewBox');"
            + "\nif (!s2.includes('viewBox=\"0 0 33 33\"')) throw new Error('Expected V3 29+4=33 viewBox');"
            + "\nconsole.log('QR_OK');"
        )
        res = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=True)
        self.assertIn("QR_OK", res.stdout)

    def test_v36_phase0_countdown_clear_fallback_global_cleanup_atomic_build_cli_valueerror_qr_limit_and_minify_colmap(self):
        import json
        import subprocess
        from axom.cli import main as cli_main
        from axom.frontend.runtime import RUNTIME_JS_HELPERS

        # 1. Countdown clearInterval on expiry, _axomOn fallback, _axomCleanupGlobal, and minified col_map
        src = """
        pakdo x = 10
        panna Home {
            sheershak = "V36"
            vishay {
                ulatiGinti("2020-01-01 00:00:00")
            }
        }
        """
        bundle = WebTranspiler().transpile(Parser(Lexer(src).tokenize()).parse(), minify=True, sourcemap=True)
        self.assertIn("_axomOn(", bundle.js)
        self.assertIn("_axomFallbackListeners", bundle.js)
        self.assertIn("_axomCleanupGlobal()", bundle.js)
        self.assertIn("clearInterval(el._axomTimerId)", bundle.js)
        sm = json.loads(bundle.sourcemap_json)
        self.assertTrue(any(seg for seg in sm["mappings"].split(";") if seg))

        # 2. QR > 53 bytes throws explicit error in Node.js (no silent truncation)
        qr_fn = next(h for h in RUNTIME_JS_HELPERS if "function _axomQrSvg" in h)
        node_qr_err = (
            qr_fn
            + "\nlet threw = false;"
            + "\ntry { _axomQrSvg('A'.repeat(60), '160px'); } catch (e) { threw = e.message.includes('53 bytes'); }"
            + "\nif (!threw) throw new Error('Expected QR > 53 bytes to throw');"
            + "\nconsole.log('QR_LIMIT_OK');"
        )
        res = subprocess.run(["node", "-e", node_qr_err], capture_output=True, text=True, check=True)
        self.assertIn("QR_LIMIT_OK", res.stdout)

        # 3. Atomic build preserves existing dist/ on failure & CLI catches ValueError cleanly
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            proj = root / "app"
            create_project(proj, "app")
            out_dir = root / "dist"
            self.assertEqual(cli_main(["build", str(proj), "--out", str(out_dir)]), 0)
            self.assertTrue((out_dir / "index.html").is_file())
            # Introduce a root-escaping import -> CLI catches ValueError cleanly (exit code 1) & dist stays intact!
            (proj / "dimag" / "app.ax").write_text('lao "../../outside.ax"\n', encoding="utf-8")
            self.assertEqual(cli_main(["build", str(proj), "--out", str(out_dir)]), 1)
            self.assertTrue((out_dir / "index.html").is_file())

    def test_v37_phase1_central_runtime_lifecycle_component_mount_unmount_and_100x_stress(self):
        import subprocess
        from axom.frontend.runtime import RUNTIME_JS_HELPERS

        code = """
        rasta "/" => Home
        rasta "/about" => About

        hissa SensorPanel() {
            stithi active = galat
            mount {
                active = sahi
            }
            bandHonePar {
                active = galat
            }
            likho("Sensor: " + active)
        }

        panna Home {
            sheershak = "Home"
            vishay {
                SensorPanel()
                ulatiGinti("2099-01-01T00:00:00Z")
            }
        }

        panna About {
            sheershak = "About"
            vishay {
                likho("About Page")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program)
        self.assertIn("const _axomRuntime =", bundle.js)
        self.assertIn("_axomRuntime.safeRun('mount:SensorPanel'", bundle.js)
        self.assertIn('_axomRuntime.registerCleanup("axom-page-Home", () => { _c2_mounted = false; _axomRuntime.safeRun(\'unmount:SensorPanel\'', bundle.js)
        self.assertIn("_axomRuntime.cleanupScope(_scopeId);", bundle.js)
        self.assertIn("_axomRuntime.setInterval(_scopeId, tick, 1000)", bundle.js)

        runtime_src = "\n".join(RUNTIME_JS_HELPERS)
        node_stress = (
            "function _axomRender() {}\n"
            + runtime_src
            + "\nlet unmountCount = 0;\n"
            + "for (let i = 0; i < 100; i++) {\n"
            + "  _axomRuntime.setInterval('axom-page-Home', () => {}, 1000);\n"
            + "  _axomRuntime.setTimeout('axom-page-Home', () => {}, 5000);\n"
            + "  _axomRuntime.registerCleanup('axom-page-Home', () => { unmountCount++; });\n"
            + "  _axomRuntime.cleanupScope('axom-page-Home');\n"
            + "}\n"
            + "const bad = _axomRuntime.safeRun('badWidget', () => { throw new Error('boom'); });\n"
            + "if (bad !== undefined) throw new Error('Expected undefined on error boundary');\n"
            + "if (unmountCount !== 100) throw new Error('Expected 100 unmounts, got ' + unmountCount);\n"
            + "if (_axomRuntime.intervals.size !== 0 || _axomRuntime.timers.size !== 0) throw new Error('Timer/interval leak detected');\n"
            + "if (Object.keys(_axomRuntime.scopes).length !== 0) throw new Error('Scope leak detected');\n"
            + "console.log('PHASE1_RUNTIME_100X_OK');\n"
        )
        res = subprocess.run(["node", "-e", node_stress], capture_output=True, text=True, check=True)
        self.assertIn("PHASE1_RUNTIME_100X_OK", res.stdout)

    def test_v38_phase2_semantic_analyzer_optional_types_scopes_and_diagnostics(self):
        import io
        from contextlib import redirect_stdout
        from axom.interpreter import AxomRuntimeError
        from axom.semantic import analyze_program

        # 1. Valid typed program (Hinglish + English aliases + generic list<number>) runs cleanly
        valid_code = """
        pakdo naam: text = "Samarjit"
        pakdo umar: ank = 31
        pakdo active: boolean = sahi
        pakdo scores: list<number> = [80, 90, 95]

        kaam jodo(a: number, b: number): number {
            bhejo a + b
        }

        pakdo kul: number = jodo(10, umar)
        dikhao(naam + ":" + kul)
        """
        prog_ok = Parser(Lexer(valid_code).tokenize()).parse()
        rep_ok = analyze_program(prog_ok)
        self.assertTrue(rep_ok.ok, f"Unexpected semantic errors: {[e.format() for e in rep_ok.errors]}")

        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            Interpreter().run(prog_ok)
        self.assertIn("Samarjit:41", out_buf.getvalue())

        # 2. Type mismatch on declaration, assignment, call args, return type, arity & unreachable warning
        bad_code = """
        pakdo count: number = "not-a-number"
        count = sahi

        kaam add(x: number, y: number): number {
            bhejo "wrong"
            dikhao("unreachable")
        }

        pakdo res = add("bad")
        """
        prog_bad = Parser(Lexer(bad_code).tokenize()).parse()
        rep_bad = analyze_program(prog_bad)
        self.assertFalse(rep_bad.ok)
        err_msgs = "\n".join(e.format() for e in rep_bad.errors)
        self.assertIn("expected 'number', got 'text'", err_msgs)
        self.assertIn("Cannot assign 'boolean' to 'count'", err_msgs)
        self.assertIn("Invalid return type: expected 'number', got 'text'", err_msgs)
        self.assertIn("expects 2 argument(s), got 1", err_msgs)
        self.assertTrue(any("Unreachable code" in w.format() for w in rep_bad.warnings))

        # 3. Runtime type enforcement in Interpreter for typed variables
        with self.assertRaises(AxomRuntimeError):
            Interpreter().run(Parser(Lexer('pakdo x: number = "oops"').tokenize()).parse())

    def test_v40_phase3_modules_exports_aliases_isolation_and_package_cli(self):
        import json
        import tempfile
        from pathlib import Path
        from axom.cli import main as cli_main
        from axom.interpreter import AxomRuntimeError
        from axom.project import load_program

        with tempfile.TemporaryDirectory() as tmpdir:
            proj = Path(tmpdir) / "mod_app"
            proj.mkdir()

            # Package CLI: init, install, list, remove
            self.assertEqual(cli_main(["package", "init", "--dir", str(proj)]), 0)
            self.assertTrue((proj / "axom.json").is_file())
            self.assertTrue((proj / "axom-lock.json").is_file())
            self.assertEqual(cli_main(["package", "install", "samay-kit@1.2.0", "--dir", str(proj)]), 1)
            local_pkg = proj / "local_samay"
            local_pkg.mkdir()
            (local_pkg / "index.ax").write_text(
                'pakdo version = "2.0.0"\nbhejoBahar version\n', encoding="utf-8"
            )
            self.assertEqual(cli_main(["package", "install", str(local_pkg), "--dir", str(proj)]), 0)
            self.assertTrue((proj / "axom_modules" / "local_samay" / "index.ax").is_file())
            lock_data = json.loads((proj / "axom-lock.json").read_text(encoding="utf-8"))
            self.assertEqual(lock_data["packages"]["local_samay"]["version"], "1.0.0")

            # Two modules with same internal helper name (no collision!) + explicit exports
            (proj / "math.ax").write_text(
                'pakdo secret = 99\n'
                'pakdo PI = 3\n'
                'kaam jodo(a, b) {\n'
                '  bhejo a + b\n'
                '}\n'
                'export jodo\n'
                'bhejoBahar PI\n',
                encoding="utf-8",
            )
            (proj / "extra.ax").write_text(
                'pakdo secret = 11\n'
                'kaam doubleIt(n) {\n'
                '  bhejo n * 2\n'
                '}\n'
                'export doubleIt\n',
                encoding="utf-8",
            )
            main_ax = proj / "main.ax"
            main_ax.write_text(
                'lao math as ganit\n'
                'lao "./extra.ax" naamSe ex\n'
                'lao "local_samay" as samay\n'
                'dikhao(ganit.jodo(ganit.PI, ex.doubleIt(5)))\n'
                'dikhao(samay.version)\n',
                encoding="utf-8",
            )

            # Local packages are available via bare module resolution too.
            main_ax.write_text(
                'lao math as ganit\n'
                'lao "./extra.ax" naamSe ex\n'
                'lao local_samay as samay\n'
                'dikhao(ganit.jodo(ganit.PI, ex.doubleIt(5)))\n',
                encoding="utf-8",
            )

            self.assertEqual(cli_main(["package", "remove", "local_samay", "--dir", str(proj)]), 0)
            self.assertFalse((proj / "axom_modules" / "local_samay").exists())
            next_pkg = proj / "samay_kit"
            next_pkg.mkdir()
            (next_pkg / "index.ax").write_text(
                'pakdo version = "2.0.0"\nbhejoBahar version\n', encoding="utf-8"
            )
            self.assertEqual(cli_main(["package", "install", str(next_pkg), "--dir", str(proj)]), 0)
            main_ax.write_text(
                'lao math as ganit\n'
                'lao "./extra.ax" naamSe ex\n'
                'lao samay_kit as samay\n'
                'dikhao(ganit.jodo(ganit.PI, ex.doubleIt(5)))\n'
                'dikhao(samay.version)\n',
                encoding="utf-8",
            )
            program, _ = load_program(main_ax)
            outputs = []
            Interpreter(output_fn=outputs.append).run(program)
            self.assertEqual(outputs, ["13", "2.0.0"])

            # Non-exported symbol 'secret' is isolated and raises error if accessed
            bad_ax = proj / "bad.ax"
            bad_ax.write_text('lao math as ganit\ndikhao(ganit.secret)\n', encoding="utf-8")
            bad_prog, _ = load_program(bad_ax)
            with self.assertRaises(AxomRuntimeError):
                Interpreter().run(bad_prog)

            # WebTranspiler emits isolated IIFE namespaces
            web_ax = proj / "web.ax"
            web_ax.write_text(
                'lao math as ganit\n'
                'panna Home { sheershak = "ModWeb" vishay { likho(ganit.jodo(1, 2)) } }\n',
                encoding="utf-8",
            )
            web_prog, _ = load_program(web_ax)
            bundle = WebTranspiler().transpile(web_prog)
            self.assertIn("const ganit = (() => {", bundle.js)
            self.assertIn("return { jodo, PI };", bundle.js)

    def test_v41_phase4_compiler_tokenizer_css_nested_purge_sourcemap_minify_colmap(self):
        from axom.compiler import format_diagnostic
        from axom.frontend.optimizer import minify_js_with_maps, purge_unused_css

        # 1. Nested @media purge + safelist
        css = """
        @media (max-width: 768px) {
          .axom-unused-widget { color: red; }
          .axom-card { padding: 8px; }
        }
        @media (min-width: 1200px) {
          .axom-unused-big { display: none; }
        }
        .axom-safe-item { opacity: 1; }
        """
        purged = purge_unused_css(css, '<div class="axom-card"></div>', safelist={"axom-safe-item"})
        self.assertIn(".axom-card", purged)
        self.assertIn(".axom-safe-item", purged)
        self.assertNotIn(".axom-unused-widget", purged)
        self.assertNotIn("min-width: 1200px", purged)

        # 2. JS tokenizer handles nested template interpolation comments & regex + adjusts col_map on minify
        js_src = (
            "  const re = /https?:\\/\\//;\n"
            "  // line comment\n"
            "  const msg = `hi ${/* inner */ 1 + 2} // keep`;\n"
        )
        m_js, m_lmap, m_cmap = minify_js_with_maps(
            js_src,
            {0: 10, 2: 12},
            {0: (2, 4), 2: (2, 6)},
        )
        self.assertIn("/https?:\\/\\//", m_js)
        self.assertIn("// keep", m_js)
        self.assertNotIn("/* inner */", m_js)
        self.assertNotIn("line comment", m_js)
        self.assertEqual(m_lmap[0], 10)
        self.assertEqual(m_cmap[0], (0, 4))
        self.assertEqual(m_lmap[1], 12)
        self.assertEqual(m_cmap[1], (0, 6))

        # 3. Unified CompilerDiagnostic formatting
        diag = format_diagnostic("optimizer", "warning", "Unused CSS rule", line=12, col=3, file="style.ax")
        self.assertEqual(diag, "[optimizer] [style.ax | Line 12, Col 3] WARNING: Unused CSS rule")

    def test_v42_phase5_keyed_list_reconcile_scroll_restoration_and_ssr_mismatch(self):
        code = """
        pakdo items = ["A", "B", "C"]
        rasta "/" => Home
        rasta "/about" => About
        panna Home {
            sheershak = "Home"
            vishay {
                har it mein items {
                    likho(it)
                }
            }
        }
        panna About {
            sheershak = "About"
            vishay {
                likho("About")
            }
        }
        """
        program = Parser(Lexer(code).tokenize()).parse()
        bundle = WebTranspiler().transpile(program, ssr=True)
        # 1. Keyed list reconciliation
        self.assertIn("data-axom-key", bundle.js)
        self.assertIn("replaceChildren(..._nextEls)", bundle.js)
        # 2. Router scroll restoration
        self.assertIn("const _axomScrollPos = {};", bundle.js)
        self.assertIn("window.scrollTo(_axomScrollPos[path].x, _axomScrollPos[path].y)", bundle.js)
        # 3. SSR hydration mismatch detection
        self.assertIn("window.__AXOM_HYDRATION_MISMATCHES__ = [];", bundle.js)
        self.assertIn("[AXOM Hydration] Mismatch on #", bundle.js)

    def test_v44_phase6_stdlib_and_backend_http_server(self):
        import json
        import tempfile
        import urllib.request
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = Path(tmpdir) / "note.txt"
            std_code = f"""
            pakdo root = ganit.sqrt(16)
            pakdo hash = gupt.sha256("axom")
            pakdo b64 = crypto.base64Encode("hi")
            pakdo uid = crypto.uuid()
            pakdo ts = samay.timestamp()
            fayal.likho({json.dumps(str(data_file))}, "namaste")
            pakdo content = fayal.padho({json.dumps(str(data_file))})
            dikhao(root)
            dikhao(hash)
            dikhao(crypto.base64Decode(b64))
            dikhao(content)
            """
            outputs = []
            Interpreter(output_fn=outputs.append).run(Parser(Lexer(std_code).tokenize()).parse())
            self.assertEqual(outputs[0], "4.0")
            self.assertEqual(len(outputs[1]), 64)
            self.assertEqual(outputs[2], "hi")
            self.assertEqual(outputs[3], "namaste")

        # Real HTTP server on ephemeral port 0
        srv_code = """
        server "/api/users/:id" {
            get(req) {
                bhejo json({ "status": "ok", "id": req.params.id, "role": req.query.role })
            }
            post(req) {
                bhejo json({ "created": sahi, "name": req.body.name })
            }
        }
        """
        srv_prog = Parser(Lexer(srv_code).tokenize()).parse()
        interp = Interpreter()
        interp.run(srv_prog)
        srv = interp.start_server(port=0, background=True)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{srv.port}/api/users/42?role=admin") as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data, {"status": "ok", "id": "42", "role": "admin"})

            post_req = urllib.request.Request(
                f"http://127.0.0.1:{srv.port}/api/users/42",
                data=json.dumps({"name": "Samarjit"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(post_req) as resp2:
                self.assertEqual(resp2.status, 200)
                data2 = json.loads(resp2.read().decode("utf-8"))
                self.assertEqual(data2, {"created": True, "name": "Samarjit"})
        finally:
            srv.shutdown()

        # Browser transpiler rejects backend server blocks
        from axom.transpiler import TranspileError
        with self.assertRaises(TranspileError):
            WebTranspiler().transpile(srv_prog)

    def test_v45_phase7_formatter_repl_and_lsp_diagnostics_completion_hover(self):
        import tempfile
        from pathlib import Path
        from axom.cli import main as cli_main
        from axom.lsp import AxomLanguageServer
        from axom.tooling import format_axom, run_repl

        # 1. Formatter normalizes indentation and preserves strings/comments
        raw = "kaam f(x){\n  pakdo msg=\"hello { world }\"\n// c\nbhejo x\n}\n"
        expected = 'kaam f(x){\n    pakdo msg="hello { world }"\n    // c\n    bhejo x\n}\n'
        self.assertEqual(format_axom(raw), expected)

        with tempfile.TemporaryDirectory() as tmpdir:
            ax_f = Path(tmpdir) / "app.ax"
            ax_f.write_text(raw, encoding="utf-8")
            self.assertEqual(cli_main(["format", str(ax_f), "--check"]), 1)
            self.assertEqual(cli_main(["format", str(ax_f)]), 0)
            self.assertEqual(cli_main(["format", str(ax_f), "--check"]), 0)

        # 2. REPL persists state across inputs
        inputs = iter(["pakdo x = 21", "dikhao(x * 2)", "niklo"])
        repl_out = []
        rc = run_repl(input_fn=lambda _: next(inputs), output_fn=repl_out.append)
        self.assertEqual(rc, 0)
        self.assertIn("42", repl_out)

        # 3. LSP server diagnostics, completion, hover, documentSymbol
        lsp = AxomLanguageServer()
        init_res = lsp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertTrue(init_res[0]["result"]["capabilities"]["hoverProvider"])

        uri = "file:///demo.ax"
        bad_src = 'pakdo age: number = "oops"\nkaam greet(n) {\n  bhejo n\n}\n'
        open_msgs = lsp.handle_message(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {"textDocument": {"uri": uri, "text": bad_src}},
            }
        )
        diags = open_msgs[0]["params"]["diagnostics"]
        self.assertTrue(any("expected 'number', got 'text'" in d["message"] for d in diags))

        comp = lsp.handle_message({"jsonrpc": "2.0", "id": 2, "method": "textDocument/completion", "params": {"textDocument": {"uri": uri}}})
        labels = [c["label"] for c in comp[0]["result"]]
        self.assertIn("greet", labels)
        self.assertIn("pakdo", labels)

        hov = lsp.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "textDocument/hover",
                "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 6}},
            }
        )
        self.assertIn("kaam greet(n)", hov[0]["result"]["contents"]["value"])

        syms = lsp.handle_message({"jsonrpc": "2.0", "id": 4, "method": "textDocument/documentSymbol", "params": {"textDocument": {"uri": uri}}})
        sym_names = [s["name"] for s in syms[0]["result"]]
        self.assertIn("greet", sym_names)
        self.assertIn("age", sym_names)


if __name__ == "__main__":
    unittest.main()
