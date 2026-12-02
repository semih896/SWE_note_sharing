/* ==========================================================================
   Note Sharing App — Frontend UX Interactions (Vanilla JS, Zero Dependencies)
   ========================================================================== */

(function () {
  "use strict";

  const THEME_KEY = "ns_theme";
  const MAX_BYTES = 10_000_000;
  const ALLOWED_EXTS = new Set([".pdf", ".jpg", ".jpeg", ".png"]);

  /* ---------- 1. Theme Toggle (Dark default + Light persisted) ---------- */
  function initTheme() {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const label = btn.querySelector("[data-theme-label]");

    function syncLabel(theme) {
      if (label) label.textContent = theme === "light" ? "Dark" : "Light";
      btn.setAttribute("aria-label", theme === "light" ? "Switch to dark mode" : "Switch to light mode");
    }

    const current = document.documentElement.getAttribute("data-theme") || "dark";
    syncLabel(current);

    btn.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem(THEME_KEY, next); } catch (_) {}
      syncLabel(next);
    });
  }

  /* ---------- 2. Mobile Nav Drawer ---------- */
  function initMobileNav() {
    const toggle = document.getElementById("nav-menu-toggle");
    const nav = document.getElementById("primary-nav");
    if (!toggle || !nav) return;
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  /* ---------- 3. Toast Notifications ---------- */
  function showToast(message, variant = "success") {
    const stack = document.getElementById("toast-stack");
    if (!stack) return;
    const toast = document.createElement("div");
    toast.className = `ns-toast ns-toast-${variant}`;
    toast.setAttribute("role", variant === "danger" || variant === "warning" ? "alert" : "status");

    const text = document.createElement("span");
    text.textContent = message;

    const close = document.createElement("button");
    close.type = "button";
    close.className = "ns-toast-close";
    close.setAttribute("aria-label", "Dismiss notification");
    close.textContent = "×";
    close.addEventListener("click", () => toast.remove());

    toast.append(text, close);
    stack.appendChild(toast);

    window.setTimeout(() => {
      if (toast.isConnected) toast.remove();
    }, 5000);
  }

  /* ---------- 4. Keyboard Shortcut '/' to Focus Search ---------- */
  function initSearchShortcut() {
    const searchInput = document.querySelector("[data-search-focus]");
    if (!searchInput) return;

    document.addEventListener("keydown", (event) => {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
      const tag = (document.activeElement && document.activeElement.tagName) || "";
      if (["INPUT", "TEXTAREA", "SELECT"].includes(tag) || document.activeElement?.isContentEditable) {
        return;
      }
      event.preventDefault();
      searchInput.focus();
      searchInput.select();
    });
  }

  /* ---------- 5. Drag & Drop Upload + Client Pre-Validation ---------- */
  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1_000_000) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1_000_000).toFixed(2)} MB`;
  }

  function initUploadZone() {
    const form = document.getElementById("upload-form");
    const zone = document.getElementById("upload-dropzone");
    const input = document.getElementById("file");
    if (!form || !zone || !input) return;

    const preview = document.getElementById("file-preview");
    const thumb = document.getElementById("file-preview-thumb");
    const pdfBadge = document.getElementById("file-preview-pdf");
    const nameEl = document.getElementById("file-preview-name");
    const metaEl = document.getElementById("file-preview-meta");
    const statusEl = document.getElementById("file-preview-status");
    const meterBar = document.getElementById("file-size-bar");
    const fileErr = document.getElementById("file-client-error");
    const maxBytes = Number(form.dataset.maxBytes || MAX_BYTES);

    let currentObjectUrl = null;

    function validateFile(file) {
      if (currentObjectUrl) {
        URL.revokeObjectURL(currentObjectUrl);
        currentObjectUrl = null;
      }
      zone.classList.remove("is-error");
      fileErr.classList.remove("is-visible");
      fileErr.textContent = "";

      if (!file) {
        preview.classList.remove("is-visible");
        return false;
      }

      const dotIdx = file.name.lastIndexOf(".");
      const ext = dotIdx >= 0 ? file.name.slice(dotIdx).toLowerCase() : "";
      const validType = ALLOWED_EXTS.has(ext);
      const validSize = file.size > 0 && file.size <= maxBytes;

      preview.classList.add("is-visible");
      nameEl.textContent = file.name;
      metaEl.textContent = `${ext ? ext.slice(1).toUpperCase() : "UNKNOWN"} · ${formatBytes(file.size)} / ${formatBytes(maxBytes)}`;

      const pct = Math.min(100, Math.round((file.size / maxBytes) * 100));
      meterBar.style.width = `${pct}%`;
      meterBar.classList.toggle("is-over", !validSize);

      if (ext === ".jpg" || ext === ".jpeg" || ext === ".png") {
        currentObjectUrl = URL.createObjectURL(file);
        thumb.src = currentObjectUrl;
        thumb.style.display = "block";
        pdfBadge.style.display = "none";
      } else {
        thumb.style.display = "none";
        pdfBadge.style.display = "flex";
        pdfBadge.textContent = ext === ".pdf" ? "PDF" : "!";
      }

      if (!validType) {
        zone.classList.add("is-error");
        statusEl.textContent = "Unsupported format";
        statusEl.className = "ns-status-badge ns-status-danger";
        fileErr.textContent = "Only PDF, JPG, or PNG files are supported (NFR3).";
        fileErr.classList.add("is-visible");
        return false;
      }
      if (file.size === 0) {
        zone.classList.add("is-error");
        statusEl.textContent = "Empty file";
        statusEl.className = "ns-status-badge ns-status-danger";
        fileErr.textContent = "Selected file is empty.";
        fileErr.classList.add("is-visible");
        return false;
      }
      if (!validSize) {
        zone.classList.add("is-error");
        statusEl.textContent = "Exceeds 10 MB";
        statusEl.className = "ns-status-badge ns-status-danger";
        fileErr.textContent = `File size (${formatBytes(file.size)}) exceeds the 10 MB limit.`;
        fileErr.classList.add("is-visible");
        return false;
      }

      statusEl.textContent = "Ready to upload";
      statusEl.className = "ns-status-badge ns-status-visible";
      return true;
    }

    input.addEventListener("change", () => {
      validateFile(input.files && input.files[0]);
    });

    ["dragenter", "dragover"].forEach((evtName) => {
      zone.addEventListener(evtName, (event) => {
        event.preventDefault();
        zone.classList.add("is-dragover");
      });
    });

    ["dragleave", "drop"].forEach((evtName) => {
      zone.addEventListener(evtName, (event) => {
        event.preventDefault();
        zone.classList.remove("is-dragover");
      });
    });

    zone.addEventListener("drop", (event) => {
      const files = event.dataTransfer && event.dataTransfer.files;
      if (!files || !files.length) return;
      try {
        const dt = new DataTransfer();
        dt.items.add(files[0]);
        input.files = dt.files;
      } catch (_) {}
      validateFile(files[0]);
    });

    form.addEventListener("submit", (event) => {
      let ok = true;
      ["title", "course_code"].forEach((id) => {
        const el = document.getElementById(id);
        const err = document.getElementById(`${id}-client-error`);
        if (!el || !err) return;
        const empty = !el.value.trim();
        el.classList.toggle("is-invalid", empty);
        err.classList.toggle("is-visible", empty);
        if (empty) ok = false;
      });
      const file = input.files && input.files[0];
      if (!file) {
        zone.classList.add("is-error");
        fileErr.textContent = "Please choose or drop a PDF, JPG, or PNG file.";
        fileErr.classList.add("is-visible");
        ok = false;
      } else if (!validateFile(file)) {
        ok = false;
      }
      if (!ok) {
        event.preventDefault();
        showToast("Please fix the highlighted upload fields before submitting.", "warning");
      }
    });
  }

  /* ---------- 6. Interactive 5-Star Rating (BR1 / BR2) ---------- */
  function initStarRating() {
    const form = document.getElementById("rating-form");
    if (!form) return;

    const select = document.getElementById("score");
    const buttons = Array.from(form.querySelectorAll("[data-star-value]"));
    const hint = document.getElementById("star-hint");
    const avgDisplay = document.getElementById("note-average-display");
    const submitBtn = document.getElementById("rating-submit-btn");

    let selected = Number(select ? select.value : 0) || 0;

    function paint(hoverVal) {
      const target = hoverVal || selected;
      buttons.forEach((btn) => {
        const val = Number(btn.dataset.starValue);
        btn.classList.toggle("is-selected", val <= selected);
        btn.classList.toggle("is-hovered", hoverVal > 0 && val <= target);
        btn.setAttribute("aria-pressed", String(val === selected));
      });
      if (hint) {
        if (hoverVal) {
          hint.textContent = `Click to select ${hoverVal} / 5`;
        } else if (selected) {
          hint.textContent = `Selected: ${selected} / 5 (BR1: submitting replaces your previous score)`;
        } else {
          hint.textContent = "Select a score from 1 to 5 stars";
        }
      }
    }

    paint(0);

    buttons.forEach((btn) => {
      const val = Number(btn.dataset.starValue);
      btn.addEventListener("mouseenter", () => paint(val));
      btn.addEventListener("mouseleave", () => paint(0));
      btn.addEventListener("click", () => {
        selected = val;
        if (select) select.value = String(val);
        paint(0);
      });
    });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!select || !select.value) {
        showToast("Choose a whole-number rating from 1 to 5.", "warning");
        return;
      }
      if (submitBtn) submitBtn.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: "POST",
          headers: { "X-Requested-With": "fetch" },
          body: new FormData(form),
        });
        const data = await response.json().catch(() => null);
        if (response.ok && data && data.ok) {
          if (avgDisplay) avgDisplay.textContent = data.average_label;
          if (submitBtn) submitBtn.textContent = "Update rating";
          showToast(data.message || "Rating saved.", "success");
        } else {
          const msg = (data && data.error) || "Could not save rating.";
          showToast(msg, response.status === 409 ? "warning" : "danger");
        }
      } catch (_) {
        form.submit();
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  /* ---------- 7. Report Modal + 409 Conflict / Success Toasts ---------- */
  function initReportModal() {
    const openBtn = document.getElementById("open-report-modal");
    const backdrop = document.getElementById("report-modal-backdrop");
    const closeBtns = document.querySelectorAll("[data-close-report-modal]");
    const form = document.getElementById("report-form");
    const textarea = document.getElementById("reason");
    const counter = document.getElementById("reason-counter");
    const submitBtn = document.getElementById("report-submit-btn");

    if (!backdrop || !form) return;

    function openModal() {
      backdrop.classList.add("is-open");
      backdrop.setAttribute("aria-hidden", "false");
      if (textarea) textarea.focus();
    }

    function closeModal() {
      backdrop.classList.remove("is-open");
      backdrop.setAttribute("aria-hidden", "true");
    }

    if (openBtn) openBtn.addEventListener("click", openModal);
    closeBtns.forEach((btn) => btn.addEventListener("click", closeModal));
    backdrop.addEventListener("click", (event) => {
      if (event.target === backdrop) closeModal();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && backdrop.classList.contains("is-open")) closeModal();
    });

    if (textarea && counter) {
      const updateCounter = () => {
        counter.textContent = `${textarea.value.length} / 500`;
      };
      textarea.addEventListener("input", updateCounter);
      updateCounter();
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!textarea || !textarea.value.trim()) {
        showToast("Enter a report reason of 1–500 characters.", "warning");
        if (textarea) textarea.focus();
        return;
      }
      if (submitBtn) submitBtn.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: "POST",
          headers: { "X-Requested-With": "fetch" },
          body: new FormData(form),
        });
        const data = await response.json().catch(() => null);
        if (response.ok && data && data.ok) {
          closeModal();
          showToast(data.message || "Report submitted for moderator review.", "success");
          if (data.redirect) {
            window.setTimeout(() => { window.location.assign(data.redirect); }, 900);
          }
        } else if (response.status === 409) {
          closeModal();
          showToast((data && data.error) || "You have already reported this note.", "warning");
        } else {
          showToast((data && data.error) || "Unable to submit report.", "danger");
        }
      } catch (_) {
        form.submit();
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initMobileNav();
    initSearchShortcut();
    initUploadZone();
    initStarRating();
    initReportModal();
  });
})();
