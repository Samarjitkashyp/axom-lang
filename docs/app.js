(function () {
  const sections = Array.from(document.querySelectorAll(".doc-section"));
  const sideLinks = Array.from(document.querySelectorAll(".side-link"));
  const sidebar = document.getElementById("sidebar");
  const menuBtn = document.getElementById("menuBtn");
  const themeBtn = document.getElementById("themeBtn");
  const searchInput = document.getElementById("searchInput");
  const searchResults = document.getElementById("searchResults");

  const order = sections.map((s) => ({
    id: s.id,
    title: s.dataset.title || s.querySelector("h1")?.textContent?.trim() || s.id,
    summary: s.dataset.summary || "",
    text: s.textContent.toLowerCase(),
  }));

  function showSection(id, pushHash = true) {
    const targetId = order.some((o) => o.id === id) ? id : order[0].id;
    sections.forEach((sec) => sec.classList.toggle("active", sec.id === targetId));
    sideLinks.forEach((lnk) => {
      const active = lnk.getAttribute("href") === `#${targetId}`;
      lnk.classList.toggle("active", active);
    });
    if (pushHash && location.hash !== `#${targetId}`) {
      history.pushState(null, "", `#${targetId}`);
    }
    if (sidebar) sidebar.classList.remove("open");
    renderPager(targetId);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderPager(currentId) {
    const pager = document.getElementById("pager");
    if (!pager) return;
    const idx = order.findIndex((o) => o.id === currentId);
    const prev = idx > 0 ? order[idx - 1] : null;
    const next = idx < order.length - 1 ? order[idx + 1] : null;
    pager.innerHTML = "";
    if (prev) {
      const a = document.createElement("a");
      a.className = "pager-btn prev";
      a.href = `#${prev.id}`;
      a.innerHTML = `<small>Previous</small><span>&larr; ${prev.title}</span>`;
      a.addEventListener("click", (e) => {
        e.preventDefault();
        showSection(prev.id);
      });
      pager.appendChild(a);
    }
    if (next) {
      const a = document.createElement("a");
      a.className = "pager-btn next";
      a.href = `#${next.id}`;
      a.innerHTML = `<small>Next</small><span>${next.title} &rarr;</span>`;
      a.addEventListener("click", (e) => {
        e.preventDefault();
        showSection(next.id);
      });
      pager.appendChild(a);
    }
  }

  // Handle all internal doc links
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[href^='#']");
    if (!link) return;
    const id = link.getAttribute("href").slice(1);
    if (order.some((o) => o.id === id)) {
      e.preventDefault();
      showSection(id);
    }
  });

  window.addEventListener("hashchange", () => {
    showSection(location.hash.slice(1), false);
  });

  // Mobile sidebar toggle
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Dark / Light theme
  function applyTheme(dark) {
    document.body.classList.toggle("dark", dark);
    if (themeBtn) themeBtn.textContent = dark ? "Light" : "Dark";
  }

  try {
    const saved = localStorage.getItem("axom_docs_theme");
    applyTheme(saved ? saved === "dark" : false);
  } catch (_) {}

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = !document.body.classList.contains("dark");
      applyTheme(next);
      try {
        localStorage.setItem("axom_docs_theme", next ? "dark" : "light");
      } catch (_) {}
    });
  }

  // Search
  function runSearch(q) {
    const needle = q.trim().toLowerCase();
    if (!needle) {
      searchResults.classList.remove("open");
      searchResults.innerHTML = "";
      return;
    }
    const matches = order.filter(
      (o) =>
        o.title.toLowerCase().includes(needle) ||
        o.summary.toLowerCase().includes(needle) ||
        o.text.includes(needle)
    );
    searchResults.innerHTML = "";
    if (!matches.length) {
      searchResults.innerHTML = `<div class="search-item"><span>No documentation found for "${q}".</span></div>`;
    } else {
      matches.slice(0, 8).forEach((m) => {
        const a = document.createElement("a");
        a.className = "search-item";
        a.href = `#${m.id}`;
        a.innerHTML = `<strong>${m.title}</strong><span>${m.summary}</span>`;
        a.addEventListener("click", (e) => {
          e.preventDefault();
          searchResults.classList.remove("open");
          searchInput.value = "";
          showSection(m.id);
        });
        searchResults.appendChild(a);
      });
    }
    searchResults.classList.add("open");
  }

  if (searchInput && searchResults) {
    searchInput.addEventListener("input", () => runSearch(searchInput.value));
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInput.focus();
      } else if (e.key === "Escape") {
        searchResults.classList.remove("open");
      }
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".search-wrap")) {
        searchResults.classList.remove("open");
      }
    });
  }

  // Reading progress bar
  const progressBar = document.getElementById("readingProgress");
  if (progressBar) {
    window.addEventListener("scroll", () => {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      progressBar.style.width = `${h > 0 ? Math.min(100, (window.scrollY / h) * 100) : 0}%`;
    });
  }

  // Lightweight AXOM syntax highlighting for code blocks
  const kwRe = /\b(pakdo|agar|warna|kaam|bhejo|bhejoBahar|export|dikhao|lao|as|naamSe|jabtak|har|mein|koshish|pakdo_error|dhancha|class|naya|yeh|sahi|galat|khali|and|or|not|panna|page|rasta|route|raksha|guard|hissa|component|stithi|andar|slot|sheershak|title|vishay|body|roop|style|lagao|use|rangKhazana|tokens|khojPehchaan|seo|mount|unmount|bandHonePar|server|seva|get|laao|post|bhejoData|put|badlo|delete|hatao|uparAanePar|hover|dhyanPar|focus|chhotaScreen|mobile|dabanePar|onClick|bhejnePar|onSubmit|badalnePar|onChange|likhnePar|onKeyPress)\b/g;
  const typeRe = /\b(ank|shabd|tark|suchi|naksha|khaali|kuchbhi|number|text|boolean|list|map|void|any|null)\b/g;

  function highlightLine(line) {
    const escaped = line
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
    if (escaped.trim().startsWith("//") || escaped.trim().startsWith("#")) {
      return `<span class="tok-com">${escaped}</span>`;
    }
    const strings = [];
    let work = escaped.replace(/("(?:\\.|[^"])*"|'(?:\\.|[^'])*')/g, (m) => {
      const idx = strings.push(`<span class="tok-str">${m}</span>`) - 1;
      return `\u0000STR${idx}\u0000`;
    });
    work = work.replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="tok-num">$1</span>');
    work = work.replace(kwRe, '<span class="tok-kw">$1</span>');
    work = work.replace(typeRe, '<span class="tok-type">$1</span>');
    work = work.replace(/\u0000STR(\d+)\u0000/g, (_, i) => strings[Number(i)]);
    return work;
  }

  document.querySelectorAll(".code-block").forEach((block) => {
    const pre = block.querySelector("pre");
    const hdr = block.querySelector(".code-header span")?.textContent?.toLowerCase() || "";
    if (pre && (hdr.includes("axom") || hdr.endsWith(".ax"))) {
      pre.innerHTML = (pre.textContent || "").split("\n").map(highlightLine).join("\n");
    }
  });

  // Copy buttons on code blocks
  document.querySelectorAll(".code-block").forEach((block) => {
    const btn = block.querySelector(".copy-btn");
    const pre = block.querySelector("pre");
    if (!btn || !pre) return;
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent || "");
        const old = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => (btn.textContent = old), 1400);
      } catch (_) {
        btn.textContent = "Select & Copy";
      }
    });
  });

  // Initial section
  showSection(location.hash ? location.hash.slice(1) : "intro", false);
})();
