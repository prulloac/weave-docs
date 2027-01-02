/* Kumonosu documentation site — progressive enhancements.
   The site works without JavaScript; search, copy buttons, theme toggle,
   accessible table regions and scroll spy are added when JS is available. */
(function () {
  "use strict";

  const doc = document;
  const root = doc.documentElement;
  const body = doc.body;

  function $(selector, scope) {
    return (scope || doc).querySelector(selector);
  }

  function $all(selector, scope) {
    return Array.from((scope || doc).querySelectorAll(selector));
  }

  function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char]));
  }

  function readStorage(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (_error) {
      return null;
    }
  }

  function writeStorage(key, value) {
    try {
      window.localStorage.setItem(key, value);
      return true;
    } catch (_error) {
      return false;
    }
  }

  function currentTheme() {
    const stored = readStorage("kumonosu-docs-theme");
    if (stored === "light" || stored === "dark") {
      return stored;
    }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    const toggle = $("#theme-toggle");
    if (toggle) {
      const next = theme === "dark" ? "light" : "dark";
      toggle.setAttribute("aria-label", `Switch to ${next} theme`);
      toggle.setAttribute("title", `Switch to ${next} theme`);
    }
  }

  function initTheme() {
    applyTheme(currentTheme());
    const toggle = $("#theme-toggle");
    if (!toggle) return;
    toggle.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      writeStorage("kumonosu-docs-theme", next);
      applyTheme(next);
    });
  }

  function initSidebar() {
    const toggle = $("#nav-toggle");
    const sidebar = $("#sidebar");
    const scrim = $("#nav-scrim");
    if (!toggle || !sidebar || !scrim) return;
    const mobile = () => window.matchMedia("(max-width: 860px)").matches;
    let lastFocus = null;

    const syncClosedState = () => {
      if (mobile()) {
        if (body.classList.contains("nav-open")) {
          sidebar.inert = false;
          sidebar.removeAttribute("aria-hidden");
        } else {
          sidebar.inert = true;
          sidebar.setAttribute("aria-hidden", "true");
        }
      } else {
        sidebar.inert = false;
        sidebar.removeAttribute("aria-hidden");
      }
    };
    const close = (restoreFocus) => {
      body.classList.remove("nav-open");
      toggle.setAttribute("aria-expanded", "false");
      scrim.hidden = true;
      syncClosedState();
      if (restoreFocus && lastFocus && typeof lastFocus.focus === "function") {
        lastFocus.focus();
      }
    };
    const open = () => {
      lastFocus = doc.activeElement;
      body.classList.add("nav-open");
      toggle.setAttribute("aria-expanded", "true");
      scrim.hidden = false;
      syncClosedState();
      const first = $(".nav-link", sidebar);
      if (first) setTimeout(() => first.focus(), 0);
    };
    toggle.addEventListener("click", () => {
      if (body.classList.contains("nav-open")) close(true);
      else open();
    });
    scrim.addEventListener("click", () => close(true));
    $all(".nav-link", sidebar).forEach((link) => link.addEventListener("click", () => close(false)));
    doc.addEventListener("keydown", (event) => {
      if (!body.classList.contains("nav-open")) return;
      if (event.key === "Escape") {
        event.preventDefault();
        close(true);
        return;
      }
      if (event.key === "Tab") {
        const focusable = $all("a[href], button:not([disabled])", sidebar);
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && doc.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && doc.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    });
    window.addEventListener("resize", () => {
      if (!mobile()) close(false);
      syncClosedState();
    });
    syncClosedState();
  }

  function initCodeBlocks() {
    $all(".prose pre").forEach((pre) => {
      const code = pre.querySelector("code");
      if (!code) return;
      const langClass = Array.from(code.classList).find((name) => name.startsWith("language-"));
      if (langClass && !pre.dataset.lang) {
        pre.dataset.lang = langClass.replace("language-", "");
      }
      if ($(".copy-btn", pre)) return;
      const button = doc.createElement("button");
      button.type = "button";
      button.className = "copy-btn";
      button.textContent = "Copy";
      button.setAttribute("aria-label", "Copy code block");
      button.addEventListener("click", async () => {
        const text = code.innerText;
        let copied = false;
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(text);
            copied = true;
          } else {
            const area = doc.createElement("textarea");
            area.value = text;
            area.style.position = "fixed";
            area.style.opacity = "0";
            body.appendChild(area);
            area.select();
            copied = doc.execCommand("copy");
            area.remove();
          }
        } catch (_error) {
          copied = false;
        }
        button.textContent = copied ? "Copied" : "Copy failed";
        setTimeout(() => { button.textContent = "Copy"; }, 1600);
      });
      pre.appendChild(button);
    });
  }

  function tableLabel(wrap) {
    const caption = wrap.querySelector("caption");
    if (caption && caption.textContent.trim()) {
      return `${caption.textContent.trim()} table`;
    }
    const section = wrap.closest("section");
    const heading = section && section.querySelector("h2, h3");
    if (heading && heading.textContent.trim()) {
      return `${heading.textContent.replace(/#\s*$/, "").trim()} table`;
    }
    return "Scrollable data table";
  }

  function enhanceTableWrap(wrap) {
    if (!wrap.hasAttribute("role")) wrap.setAttribute("role", "region");
    if (!wrap.hasAttribute("tabindex")) wrap.tabIndex = 0;
    if (!wrap.hasAttribute("aria-label")) {
      wrap.setAttribute("aria-label", tableLabel(wrap));
    }
  }

  function initTables() {
    $all(".prose table").forEach((table) => {
      if (table.parentElement && table.parentElement.classList.contains("table-wrap")) return;
      const wrap = doc.createElement("div");
      wrap.className = "table-wrap";
      table.parentNode.insertBefore(wrap, table);
      wrap.appendChild(table);
    });
    $all(".prose .table-wrap").forEach(enhanceTableWrap);
  }

  function initDiagramScrollRegions() {
    const diagrams = $all(".diagram");
    if (!diagrams.length) return;
    const update = () => {
      diagrams.forEach((figure) => {
        if (figure.scrollWidth > figure.clientWidth + 1) {
          figure.tabIndex = 0;
          figure.setAttribute("role", "group");
          if (!figure.hasAttribute("aria-label")) {
            const caption = figure.querySelector("figcaption");
            const title = figure.querySelector("svg title");
            const label = (title && title.textContent.trim()) ||
              (caption && caption.textContent.trim()) || "Diagram";
            figure.setAttribute("aria-label", `${label} (scroll horizontally)`);
          }
        } else {
          figure.removeAttribute("tabindex");
          figure.removeAttribute("role");
        }
      });
    };
    update();
    window.addEventListener("resize", update);
  }

  function initTOC() {
    const links = $all("#toc-nav a");
    if (!links.length) return;
    const byId = new Map();
    links.forEach((link) => {
      const id = decodeURIComponent(link.hash.slice(1));
      if (id) byId.set(id, link);
    });
    const headings = [];
    byId.forEach((link, id) => {
      const heading = doc.getElementById(id);
      if (heading) headings.push(heading);
    });
    if (!headings.length) return;
    let activeId = "";
    const setActive = (id) => {
      if (id === activeId) return;
      activeId = id;
      links.forEach((link) => {
        const current = decodeURIComponent(link.hash.slice(1)) === id;
        link.classList.toggle("active", current);
        if (current) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    };
    let ticking = false;
    const update = () => {
      ticking = false;
      const offset = (parseInt(getComputedStyle(root).getPropertyValue("--topbar-h"), 10) || 62) + 86;
      let candidate = headings[0];
      for (const heading of headings) {
        if (heading.getBoundingClientRect().top <= offset) candidate = heading;
        else break;
      }
      const scrollable = doc.documentElement.scrollHeight > window.innerHeight + 24;
      if (scrollable && window.scrollY > 0 &&
          window.innerHeight + window.scrollY >= doc.documentElement.scrollHeight - 8) {
        candidate = headings[headings.length - 1];
      }
      setActive(candidate.id);
    };
    const onScroll = () => {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(update);
      }
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    update();
  }

  function initSearch() {
    const modal = $("#search-modal");
    const openButton = $("#search-open");
    const input = $("#search-input");
    const results = $("#search-results");
    const status = $("#search-status");
    const closeButton = $("#search-close");
    const shell = $(".site-shell");
    if (!modal || !openButton || !input || !results) return;
    const entries = Array.isArray(window.KUMONOSU_DOCS_SEARCH) ? window.KUMONOSU_DOCS_SEARCH : [];
    let selected = 0;
    let current = [];
    let lastFocus = null;

    const tokenize = (text) => String(text).toLowerCase().split(/\s+/).filter(Boolean);

    function tokenCount(text, term) {
      if (!text.includes(term)) return 0;
      if (term.length <= 3) {
        const words = text.match(/[a-z0-9]+/g) || [];
        return words.reduce((count, word) => count + (word === term ? 1 : 0), 0);
      }
      return text.split(term).length - 1;
    }

    function highlight(text, terms) {
      if (!terms.length) return escapeHTML(text);
      const pattern = terms
        .slice()
        .sort((a, b) => b.length - a.length)
        .map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
        .join("|");
      if (!pattern) return escapeHTML(text);
      const regex = new RegExp(pattern, "gi");
      let output = "";
      let last = 0;
      let match;
      while ((match = regex.exec(text)) !== null) {
        if (match.index === regex.lastIndex) regex.lastIndex += 1;
        output += escapeHTML(text.slice(last, match.index));
        output += `<mark>${escapeHTML(match[0])}</mark>`;
        last = match.index + match[0].length;
      }
      return output + escapeHTML(text.slice(last));
    }

    function scoreEntry(entry, terms, phrase) {
      const page = entry.page.toLowerCase();
      const title = entry.title.toLowerCase();
      const section = (entry.section || "").toLowerCase();
      const text = (entry.text || "").toLowerCase();
      let score = 0;
      for (const term of terms) {
        const pageCount = tokenCount(page, term);
        const titleCount = tokenCount(title, term);
        const sectionCount = tokenCount(section, term);
        const textCount = tokenCount(text, term);
        if (pageCount + titleCount + sectionCount + textCount === 0) return -1;
        if (page === term) score += 12;
        else if (pageCount) score += 4 + pageCount;
        if (title === term) score += 16;
        else if (titleCount) score += 7 + Math.min(titleCount, 3) * 2;
        if (sectionCount) score += 4 + Math.min(sectionCount, 2);
        score += Math.min(textCount, 6) * 1.5;
      }
      if (phrase && (title.includes(phrase) || section.includes(phrase))) score += 16;
      if (entry.kind === "page") score += 2;
      if (title.length < 120) score += 1;
      return score;
    }

    function snippetAround(text, terms) {
      if (!text) return "";
      const lower = text.toLowerCase();
      let position = -1;
      for (const term of terms) {
        const found = lower.indexOf(term);
        if (found >= 0 && (position < 0 || found < position)) position = found;
      }
      const start = Math.max(0, position < 0 ? 0 : position - 70);
      const end = Math.min(text.length, start + 220);
      return `${start > 0 ? "…" : ""}${text.slice(start, end)}${end < text.length ? "…" : ""}`;
    }

    function updateActiveDescendant() {
      const item = current[selected];
      if (item && item._optionId) {
        input.setAttribute("aria-activedescendant", item._optionId);
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    }

    function render() {
      const raw = input.value.trim();
      const terms = tokenize(raw);
      const phrase = raw.toLowerCase();
      if (!raw) {
        current = entries.filter((entry) => entry.kind === "page").slice(0, 10);
        selected = 0;
      } else {
        const seen = new Set();
        current = entries
          .map((entry) => ({ entry, score: scoreEntry(entry, terms, phrase) }))
          .filter((item) => item.score >= 0)
          .sort((a, b) => b.score - a.score ||
            a.entry.page.localeCompare(b.entry.page) ||
            a.entry.title.localeCompare(b.entry.title))
          .filter((item) => {
            const key = `${item.entry.page}|${item.entry.title.toLowerCase()}|${item.entry.href}`;
            if (seen.has(key)) return false;
            seen.add(key);
            return true;
          })
          .slice(0, 12)
          .map((item) => item.entry);
        selected = 0;
      }
      if (!current.length) {
        results.innerHTML = `<div class="search-empty">No matches for <strong>${escapeHTML(raw)}</strong>. Try a command, feature, table name or concept.</div>`;
        input.removeAttribute("aria-activedescendant");
        if (status) status.textContent = `No results for ${raw}`;
        return;
      }
      results.innerHTML = current.map((entry, index) => {
        const optionId = `search-option-${index}`;
        entry._optionId = optionId;
        const title = entry.title;
        const snippet = snippetAround(entry.text || "", terms);
        const active = index === selected;
        return `<a class="search-result${active ? " selected" : ""}" id="${optionId}" role="option" aria-selected="${active}" href="${escapeHTML(entry.href)}" data-index="${index}">
          <div class="sr-title"><span class="sr-page">${escapeHTML(entry.page)}</span>${highlight(title, terms)}</div>
          ${snippet ? `<p class="sr-text">${highlight(snippet, terms)}</p>` : ""}
        </a>`;
      }).join("");
      updateActiveDescendant();
      if (status) status.textContent = `${current.length} result${current.length === 1 ? "" : "s"}${raw ? ` for ${raw}` : ""}`;
    }

    function updateSelection(nextIndex) {
      if (!current.length) return;
      selected = (nextIndex + current.length) % current.length;
      $all(".search-result", results).forEach((element, index) => {
        const active = index === selected;
        element.classList.toggle("selected", active);
        element.setAttribute("aria-selected", String(active));
        if (active) element.scrollIntoView({ block: "nearest" });
      });
      updateActiveDescendant();
    }

    function focusSelected() {
      const item = current[selected];
      if (!item) return;
      modal.hidden = true;
      if (shell) shell.inert = false;
      body.classList.remove("search-open");
      window.location.href = item.href;
    }

    function open() {
      lastFocus = doc.activeElement;
      if (shell) shell.inert = true;
      modal.hidden = false;
      body.classList.add("search-open");
      render();
      setTimeout(() => input.focus(), 0);
    }

    function close() {
      modal.hidden = true;
      if (shell) shell.inert = false;
      body.classList.remove("search-open");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    }

    openButton.addEventListener("click", open);
    if (closeButton) closeButton.addEventListener("click", close);
    modal.addEventListener("click", (event) => {
      if (event.target === modal) close();
    });
    input.addEventListener("input", render);
    modal.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        close();
        return;
      }
      if (event.key === "Tab") {
        const focusable = $all("input, button, a[href]", modal);
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && doc.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && doc.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        updateSelection(selected + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        updateSelection(selected - 1);
      } else if (event.key === "Enter") {
        event.preventDefault();
        focusSelected();
      }
    });
    results.addEventListener("click", (event) => {
      const result = event.target.closest(".search-result");
      if (!result) return;
      modal.hidden = true;
      if (shell) shell.inert = false;
      body.classList.remove("search-open");
    });
    doc.addEventListener("keydown", (event) => {
      const target = event.target;
      const typing = target && (
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.tagName === "SELECT" ||
        target.isContentEditable
      );
      if ((event.key === "k" || event.key === "K") && (event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        if (modal.hidden) open();
        else close();
      } else if (event.key === "/" && !typing && modal.hidden) {
        event.preventDefault();
        open();
      }
    });
  }

  function safeInit(name, fn) {
    try {
      fn();
    } catch (error) {
      if (window.console && console.warn) {
        console.warn(`kumonosu docs: ${name} failed`, error);
      }
    }
  }

  function init() {
    safeInit("theme", initTheme);
    safeInit("sidebar", initSidebar);
    safeInit("code blocks", initCodeBlocks);
    safeInit("tables", initTables);
    safeInit("diagrams", initDiagramScrollRegions);
    safeInit("toc", initTOC);
    safeInit("search", initSearch);
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
