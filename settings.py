"""Rebranded Paper Settings dialog powered by AnkiWebView, Allo Variable,
dooicons, and spring UI primitives from Galeria de componentes.html.

Single live dialog instance with full WebView + Qt cleanup on close or
profile switch so repeated opens never leak memory.
"""

from __future__ import annotations

import json
import os
import webbrowser
from typing import Any, Callable, Dict, Optional

from aqt import mw
from aqt.qt import (
    QApplication,
    QCursor,
    QDialog,
    QFileDialog,
    QSize,
    Qt,
    QTimer,
    QVBoxLayout,
)
from aqt.utils import openFolder
from aqt.webview import AnkiWebView

from . import icons, onigiri_bridge, store, viewer, web_shared

_dialog: Optional["PaperSettingsDialog"] = None
_on_config_changed_cb: Optional[Callable[[Dict[str, Any]], None]] = None

SETTINGS_ICONS = (
    "notebook",
    "photo-image-default",
    "photo-image-plus",
    "cloud-arrow-upload",
    "upload-up",
    "chevron-down",
    "chevron-up",
    "check-tick-single",
    "check-tick-circle",
    "delete-dustbin-01",
    "pencil-edit-line",
    "eye-on",
    "folder-default",
    "keyboard-wireless",
    "settings-01",
    "color-palette",
    "grid-dashboard-bento",
    "coffee-cup-01",
    "multiple-cross-cancel-default",
    "layers-to",
)

SETTINGS_CSS = r"""
body {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

.dock-wrap {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 14px 20px 6px;
  background: var(--bg);
}

.pill-dock {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  padding: 5px 6px 5px 7px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: 0 4px 18px -8px rgba(0, 0, 0, 0.14), 0 1px 2px rgba(0, 0, 0, 0.04);
}

.dock-brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding-right: 4px;
  flex: none;
}

.brand-icon {
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.brand-icon svg {
  height: 100%;
  width: auto;
  display: block;
}

.dock-brand h1 {
  margin: 0;
  font-size: 14.5px;
  font-weight: 680;
  letter-spacing: -0.025em;
  line-height: 1;
}

.dock-sep {
  width: 1px;
  height: 18px;
  background: var(--line);
  flex: none;
}

.dock-tabs.tab-pill {
  padding: 0;
  background: transparent;
  border: 0;
}
.dock-tabs .tab-pill-indicator {
  top: 0;
  bottom: 0;
  background: var(--bg-subtle);
  box-shadow: inset 0 0 0 1px var(--line);
}
.dock-tabs button {
  height: 34px;
  padding: 0 12px;
}

.dock-actions {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: none;
}

.dock-icon-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border-radius: 999px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ink-2);
  transition: background-color 140ms ease, color 140ms ease, transform 120ms var(--ease-out);
}
.dock-icon-btn:hover {
  background: var(--bg-subtle);
  color: var(--ink);
}
.dock-icon-btn:active {
  transform: scale(0.94);
}

.onigiri-dot-btn svg {
  width: 17px;
  height: 17px;
  display: block;
}
.status-dot {
  position: absolute;
  right: 5px;
  bottom: 5px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--muted);
  box-shadow: 0 0 0 2px var(--surface);
}
.onigiri-dot-btn[data-connected="true"] .status-dot {
  background: var(--good);
}

.dock-cta {
  height: 34px;
  padding: 0 14px;
  border-radius: 999px;
}

.content {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 14px 20px 26px;
}

.tab-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 760px;
  margin: 0 auto;
}

/* ---- File Dropzone (from Galeria de componentes.html) ---- */
.dropzone {
  position: relative;
  width: 100%;
  min-height: 118px;
  padding: 18px 16px;
  border-radius: var(--radius-card);
  border: 1.5px dashed var(--line-strong);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 7px;
  text-align: center;
  transition: background-color 200ms ease, border-color 200ms ease, transform 240ms var(--ease-out);
}
.dropzone:hover {
  border-color: var(--accent-border);
  background: var(--surface-2);
}
.dropzone[data-over="true"] {
  border-color: var(--accent);
  background: var(--accent-soft);
  transform: scale(1.012);
}
.drop-symbol {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  display: grid;
  place-items: center;
  transition: transform 240ms var(--ease-out);
}
.dropzone[data-over="true"] .drop-symbol {
  transform: translateY(-4px) scale(1.06);
}
.drop-title {
  font-size: 13.5px;
  font-weight: 620;
  color: var(--ink);
}
.drop-hint {
  font-size: 12px;
  color: var(--muted);
}

/* ---- Sheet Grid ---- */
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.section-head h2 {
  margin: 0;
  font-size: 13px;
  font-weight: 640;
  color: var(--ink-2);
  letter-spacing: -0.01em;
}
.section-head .meta {
  font-size: 12px;
  color: var(--muted);
}

.sheet-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 12px;
}

.sheet-card {
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-card);
  background: var(--surface);
  border: 1px solid var(--line);
  overflow: hidden;
  transition: border-color 160ms ease, transform 180ms var(--ease-out), box-shadow 180ms ease;
}
.sheet-card:hover {
  border-color: var(--line-strong);
  box-shadow: 0 8px 20px -14px rgba(0, 0, 0, 0.32);
}

.sheet-thumb-wrap {
  position: relative;
  aspect-ratio: 16 / 10;
  background-color: var(--bg-subtle);
  background-image: radial-gradient(var(--stage-dot) 1px, transparent 1px);
  background-size: 14px 14px;
  overflow: hidden;
  cursor: pointer;
}
.sheet-thumb {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 260ms var(--ease-out);
}
.sheet-card:hover .sheet-thumb {
  transform: scale(1.03);
}
.slot-pill {
  position: absolute;
  top: 8px;
  left: 8px;
  min-width: 24px;
  height: 22px;
  padding: 0 7px;
  border-radius: 7px;
  background: rgba(20, 20, 22, 0.78);
  color: #FFFFFF;
  font-size: 11px;
  font-weight: 660;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(6px);
}
.ext-pill {
  position: absolute;
  top: 8px;
  right: 8px;
  height: 20px;
  padding: 0 6px;
  border-radius: 6px;
  background: rgba(20, 20, 22, 0.65);
  color: rgba(255, 255, 255, 0.88);
  font-size: 10px;
  font-weight: 620;
  display: inline-flex;
  align-items: center;
}

.sheet-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 11px 10px;
}

.sheet-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 26px;
}
.sheet-title {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 13px;
  font-weight: 620;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sheet-rename-input {
  flex: 1 1 auto;
  min-width: 0;
  height: 26px;
  padding: 0 8px;
  border-radius: 7px;
  border: 1.5px solid var(--accent);
  background: var(--bg);
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 560;
}

.sheet-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  padding-top: 6px;
  border-top: 1px solid var(--line);
}
.sheet-actions-group {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}
.sheet-actions .btn.icon-only {
  width: 28px;
  height: 28px;
  border-radius: 7px;
}

.empty-box {
  padding: 28px 20px;
  border-radius: var(--radius-card);
  background: var(--surface);
  border: 1px solid var(--line);
  text-align: center;
  color: var(--muted);
  font-size: 13px;
}

/* ---- Setting Cards ---- */
.card {
  border-radius: var(--radius-card);
  background: var(--surface);
  border: 1px solid var(--line);
  overflow: visible;
}
.card-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 16px;
}
.card-row + .card-row {
  border-top: 1px solid var(--line);
}
.row-info {
  min-width: 0;
}
.row-title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
}
.row-desc {
  margin-top: 2px;
  font-size: 12px;
  color: var(--muted);
}

.range-wrap {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.range-input {
  width: 124px;
  cursor: pointer;
}
.range-val {
  min-width: 38px;
  text-align: right;
  font-size: 12.5px;
  font-weight: 620;
  color: var(--ink-2);
}

/* ---- Shortcuts grid ---- */
.shortcut-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 8px;
  padding: 14px 16px;
}
.shortcut-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--bg-subtle);
  font-size: 12px;
  color: var(--ink-2);
}

/* ---- Onigiri & About Banner ---- */
.onigiri-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px;
  border-radius: var(--radius-card);
  background: var(--surface);
  border: 1px solid var(--line);
}
.onigiri-card-left {
  display: flex;
  align-items: center;
  gap: 13px;
  min-width: 0;
}
.onigiri-emblem {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: var(--bg-subtle);
  border: 1px solid var(--line);
  display: grid;
  place-items: center;
  flex: none;
}
.onigiri-emblem svg {
  width: 28px;
  height: 28px;
}

.support-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 16px;
  border-radius: var(--radius-card);
  background: var(--bg-subtle);
  border: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
}
"""


SETTINGS_JS = r"""
(() => {
  "use strict";
  const UI = window.PaperUI;
  const ac = new AbortController();
  const { signal } = ac;
  UI.registerCleanup(() => ac.abort());

  let state = window.__PAPER_INITIAL_STATE__;
  let activeTab = "sheets";
  let editingId = null;

  const toast = UI.createToast(document.getElementById("toastHost"));
  const tabNav = document.getElementById("tabNav");
  const tabCountEl = document.getElementById("sheetTabCount");
  const panels = {
    sheets: document.getElementById("panel-sheets"),
    controls: document.getElementById("panel-controls"),
    appearance: document.getElementById("panel-appearance"),
  };

  const dropzone = document.getElementById("dropzone");
  const sheetGrid = document.getElementById("sheetGrid");
  const emptyBox = document.getElementById("emptyBox");
  const sheetMeta = document.getElementById("sheetMeta");
  const openFolderBtn = document.getElementById("openFolderBtn");
  const openViewerBtn = document.getElementById("openViewerBtn");

  const pinSwitch = document.getElementById("pinSwitch");
  const rememberSwitch = document.getElementById("rememberSwitch");
  const sidebarSwitch = document.getElementById("sidebarSwitch");
  const widgetSwitch = document.getElementById("widgetSwitch");
  const opacityRange = document.getElementById("opacityRange");
  const opacityVal = document.getElementById("opacityVal");
  const shortcutHotkeyKbd = document.getElementById("shortcutHotkeyKbd");
  const openOnigiriBtn = document.getElementById("openOnigiriBtn");
  const supportBtn = document.getElementById("supportBtn");

  function send(action, payload) {
    return UI.callPy("paper_settings", action, payload);
  }

  // ---- Tab Pill ----
  const tabs = UI.createTabPill(tabNav, (tabId) => {
    activeTab = tabId;
    for (const [id, el] of Object.entries(panels)) {
      el.hidden = id !== tabId;
    }
  });

  // ---- Spring Dropdowns ----
  const hotkeyDropdown = UI.createSpringDropdown(document.getElementById("hotkeyDropdown"), {
    label: "Reviewer hotkey",
    align: "end",
    options: state.hotkeyChoices.map(([val, lbl]) => ({
      value: val,
      label: lbl,
      badge: val,
    })),
    value: state.config.hotkey,
    onChange: async (val) => {
      const res = await send("updateConfig", { patch: { hotkey: val } });
      if (res && res.ok) {
        applyPayload(res);
        toast.show(`Hotkey set to ${val} — active now`);
      }
    },
  });

  const fitDropdown = UI.createSpringDropdown(document.getElementById("fitDropdown"), {
    label: "Default fit mode",
    align: "end",
    options: [
      { value: "width", label: "Fit Width" },
      { value: "contain", label: "Fit Window" },
      { value: "actual", label: "Actual Size (100%)" },
    ],
    value: state.config.fit_mode,
    onChange: async (val) => {
      const res = await send("updateConfig", { patch: { fit_mode: val } });
      if (res && res.ok) {
        applyPayload(res);
        toast.show("Default fit mode updated");
      }
    },
  });

  const themeDropdown = UI.createSpringDropdown(document.getElementById("themeDropdown"), {
    label: "Theme mode",
    align: "end",
    options: [
      {
        value: "onigiri",
        label: "Sync with Onigiri",
        sub: state.appearance.onigiriDetected ? "Active" : "Fallback to Anki",
      },
      { value: "anki", label: "Follow Anki" },
      { value: "light", label: "Light · Washi" },
      { value: "dark", label: "Dark · Sumi" },
    ],
    value: state.config.theme_mode,
    onChange: async (val) => {
      const res = await send("updateConfig", { patch: { theme_mode: val } });
      if (res && res.ok) {
        applyPayload(res);
        toast.show("Theme updated");
      }
    },
  });

  function buildAccentOptions() {
    const isDark = state.appearance.isDark;
    return state.accentChoices.map((c) => ({
      value: c.key,
      label: c.label,
      color: c.key === "onigiri" && state.appearance.onigiriDetected
        ? (state.onigiriAccentHex || (isDark ? c.dark : c.light))
        : (isDark ? c.dark : c.light),
    }));
  }

  const accentDropdown = UI.createSpringDropdown(document.getElementById("accentDropdown"), {
    label: "Accent color",
    align: "end",
    options: buildAccentOptions(),
    value: state.config.accent_preset,
    onChange: async (val) => {
      const res = await send("updateConfig", { patch: { accent_preset: val } });
      if (res && res.ok) {
        applyPayload(res);
        toast.show("Accent color updated");
      }
    },
  });

  // ---- Sheets Rendering ----
  function formatSize(bytes) {
    if (!bytes) return "";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function renderSheets() {
    const sheets = state.sheets || [];
    tabCountEl.textContent = String(sheets.length);
    sheetMeta.textContent = sheets.length === 1
      ? "1 sheet · Press 1 in viewer"
      : `${sheets.length} sheets · Press 1–${Math.min(9, Math.max(1, sheets.length))} in viewer`;

    if (sheets.length === 0) {
      sheetGrid.replaceChildren();
      sheetGrid.hidden = true;
      emptyBox.hidden = false;
      tabs.measure();
      return;
    }

    emptyBox.hidden = true;
    sheetGrid.hidden = false;
    const frag = document.createDocumentFragment();

    sheets.forEach((s, idx) => {
      const card = document.createElement("article");
      card.className = "sheet-card";
      card.dataset.id = s.id;
      card.dataset.index = String(idx);

      const slotText = s.slot <= 10 ? String(s.slot === 10 ? 0 : s.slot) : "#" + s.slot;
      const isEditing = editingId === s.id;

      const titleHtml = isEditing
        ? `<input type="text" class="sheet-rename-input" value="${s.title.replace(/"/g, "&quot;")}" maxlength="64" aria-label="Rename sheet">`
        : `<span class="sheet-title" title="${s.title.replace(/"/g, "&quot;")}">${s.title.replace(/</g, "&lt;")}</span>`;

      card.innerHTML =
        `<div class="sheet-thumb-wrap" data-action="preview" title="Open in viewer">` +
          `<img class="sheet-thumb" src="${s.url}" alt="${s.title.replace(/"/g, "&quot;")}" loading="lazy" decoding="async">` +
          `<span class="slot-pill tnum">${slotText}</span>` +
          `<span class="ext-pill">${s.ext}${s.sizeBytes ? " · " + formatSize(s.sizeBytes) : ""}</span>` +
        `</div>` +
        `<div class="sheet-body">` +
          `<div class="sheet-title-row">${titleHtml}</div>` +
          `<div class="sheet-actions">` +
            `<div class="sheet-actions-group">` +
              `<button type="button" class="btn ghost icon-only" data-action="move-up" ${idx === 0 ? "disabled" : ""} title="Move earlier" aria-label="Move earlier">${UI.iconSvg("chevron-up", "di", 15)}</button>` +
              `<button type="button" class="btn ghost icon-only" data-action="move-down" ${idx === sheets.length - 1 ? "disabled" : ""} title="Move later" aria-label="Move later">${UI.iconSvg("chevron-down", "di", 15)}</button>` +
            `</div>` +
            `<div class="sheet-actions-group">` +
              `<button type="button" class="btn ghost icon-only" data-action="rename" title="Rename sheet" aria-label="Rename sheet">${UI.iconSvg("pencil-edit-line", "di", 15)}</button>` +
              `<button type="button" class="btn ghost icon-only" data-action="preview" title="Preview in viewer" aria-label="Preview sheet">${UI.iconSvg("eye-on", "di", 15)}</button>` +
              `<button type="button" class="btn ghost danger icon-only" data-action="delete" title="Delete sheet" aria-label="Delete sheet">${UI.iconSvg("delete-dustbin-01", "di", 15)}</button>` +
            `</div>` +
          `</div>` +
        `</div>`;

      frag.append(card);
    });

    sheetGrid.replaceChildren(frag);
    if (editingId) {
      const input = sheetGrid.querySelector(".sheet-rename-input");
      if (input) {
        input.focus();
        input.select();
      }
    }
    tabs.measure();
  }

  async function commitRename(card, value) {
    const id = card.dataset.id;
    editingId = null;
    const trimmed = String(value || "").trim();
    if (!trimmed) {
      renderSheets();
      return;
    }
    const res = await send("renameSheet", { id, title: trimmed });
    if (res && res.ok) {
      applyPayload(res);
      toast.show("Sheet renamed");
    } else {
      renderSheets();
    }
  }

  // Event delegation on sheetGrid (zero per-card listener leaks)
  sheetGrid.addEventListener("click", async (e) => {
    const actionEl = e.target.closest("[data-action]");
    if (!actionEl) return;
    const card = actionEl.closest(".sheet-card");
    if (!card) return;
    const id = card.dataset.id;
    const idx = Number(card.dataset.index);
    const action = actionEl.dataset.action;

    if (action === "preview") {
      await send("openViewer", { index: idx });
    } else if (action === "rename") {
      editingId = id;
      renderSheets();
    } else if (action === "move-up" || action === "move-down") {
      const res = await send("reorderSheet", { id, direction: action === "move-up" ? -1 : 1 });
      if (res && res.ok) applyPayload(res);
    } else if (action === "delete") {
      const res = await send("deleteSheet", { id });
      if (res && res.ok) {
        applyPayload(res);
        toast.show(res.message || "Sheet deleted");
      }
    }
  }, { signal });

  sheetGrid.addEventListener("dblclick", (e) => {
    const titleEl = e.target.closest(".sheet-title");
    if (!titleEl) return;
    const card = titleEl.closest(".sheet-card");
    if (!card) return;
    editingId = card.dataset.id;
    renderSheets();
  }, { signal });

  sheetGrid.addEventListener("keydown", (e) => {
    const input = e.target.closest(".sheet-rename-input");
    if (!input) return;
    const card = input.closest(".sheet-card");
    if (e.key === "Enter") {
      e.preventDefault();
      commitRename(card, input.value);
    } else if (e.key === "Escape") {
      e.preventDefault();
      editingId = null;
      renderSheets();
    }
  }, { signal });

  sheetGrid.addEventListener("focusout", (e) => {
    const input = e.target.closest(".sheet-rename-input");
    if (!input) return;
    const card = input.closest(".sheet-card");
    if (card && editingId === card.dataset.id) {
      commitRename(card, input.value);
    }
  }, { signal });

  // ---- Drag & Drop + File Picker ----
  dropzone.addEventListener("click", async () => {
    const res = await send("pickFiles");
    if (res && res.ok) {
      applyPayload(res);
      if (res.message) toast.show(res.message);
    }
  }, { signal });

  let dragDepth = 0;
  dropzone.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dragDepth++;
    dropzone.dataset.over = "true";
  }, { signal });

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
  }, { signal });

  dropzone.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) dropzone.dataset.over = "false";
  }, { signal });

  dropzone.addEventListener("drop", async (e) => {
    e.preventDefault();
    dragDepth = 0;
    dropzone.dataset.over = "false";
    const files = Array.from((e.dataTransfer && e.dataTransfer.files) || []);
    if (!files.length) return;

    let added = 0;
    let lastRes = null;
    for (const file of files) {
      const dataUrl = await new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(typeof reader.result === "string" ? reader.result : "");
        reader.onerror = () => resolve("");
        reader.readAsDataURL(file);
      });
      if (!dataUrl) continue;
      const res = await send("dropFile", { name: file.name, dataUrl });
      if (res && res.ok) {
        added++;
        lastRes = res;
      } else if (res && res.error) {
        toast.show(res.error, "error");
      }
    }
    if (lastRes) {
      applyPayload(lastRes);
      toast.show(added === 1 ? "Added 1 cheat sheet" : `Added ${added} cheat sheets`);
    }
  }, { signal });

  // ---- Controls & Appearance Bindings ----
  function syncControls() {
    const cfg = state.config;
    pinSwitch.setAttribute("aria-checked", String(Boolean(cfg.always_on_top)));
    rememberSwitch.setAttribute("aria-checked", String(Boolean(cfg.remember_last_sheet)));
    sidebarSwitch.setAttribute("aria-checked", String(Boolean(cfg.show_onigiri_sidebar)));
    widgetSwitch.setAttribute("aria-checked", String(Boolean(cfg.show_deck_widget)));
    opacityRange.value = String(cfg.viewer_opacity || 100);
    opacityVal.textContent = (cfg.viewer_opacity || 100) + "%";
    shortcutHotkeyKbd.textContent = cfg.hotkey || "W";
    hotkeyDropdown.setValue(cfg.hotkey, false);
    fitDropdown.setValue(cfg.fit_mode, false);
    themeDropdown.setValue(cfg.theme_mode, false);
    accentDropdown.setOptions(buildAccentOptions(), cfg.accent_preset);
  }

  function applyPayload(res) {
    if (!res) return;
    if (res.state) state = res.state;
    if (state.appearance) UI.applyAppearance(state.appearance);
    syncControls();
    renderSheets();
  }

  async function toggleSwitch(el, key, label) {
    const next = el.getAttribute("aria-checked") !== "true";
    el.setAttribute("aria-checked", String(next));
    const res = await send("updateConfig", { patch: { [key]: next } });
    if (res && res.ok) {
      applyPayload(res);
      toast.show(label + (next ? " enabled" : " disabled"));
    }
  }

  pinSwitch.addEventListener("click", () => toggleSwitch(pinSwitch, "always_on_top", "Always on top"), { signal });
  rememberSwitch.addEventListener("click", () => toggleSwitch(rememberSwitch, "remember_last_sheet", "Remember last sheet"), { signal });
  sidebarSwitch.addEventListener("click", () => toggleSwitch(sidebarSwitch, "show_onigiri_sidebar", "Onigiri sidebar action"), { signal });
  widgetSwitch.addEventListener("click", () => toggleSwitch(widgetSwitch, "show_deck_widget", "Onigiri Bento widget"), { signal });

  let opacityTimer = 0;
  UI.registerCleanup(() => { if (opacityTimer) clearTimeout(opacityTimer); });
  opacityRange.addEventListener("input", () => {
    const val = Number(opacityRange.value);
    opacityVal.textContent = val + "%";
    if (opacityTimer) clearTimeout(opacityTimer);
    opacityTimer = setTimeout(async () => {
      const res = await send("updateConfig", { patch: { viewer_opacity: val } });
      if (res && res.ok) applyPayload(res);
    }, 120);
  }, { signal });

  openFolderBtn.addEventListener("click", () => send("openFolder"), { signal });
  openViewerBtn.addEventListener("click", () => send("openViewer", {}), { signal });
  const onigiriDockBtn = document.getElementById("onigiriDockBtn");
  if (onigiriDockBtn) {
    onigiriDockBtn.addEventListener("click", () => {
      activeTab = "appearance";
      tabs.select("appearance", false);
      for (const [id, el] of Object.entries(panels)) el.hidden = id !== "appearance";
    }, { signal });
  }
  if (openOnigiriBtn) {
    openOnigiriBtn.addEventListener("click", () => send("openOnigiri"), { signal });
  }
  if (supportBtn) {
    supportBtn.addEventListener("click", () => send("openUrl", { url: "https://buymeacoffee.com/peacemonk" }), { signal });
  }

  syncControls();
  renderSheets();
  requestAnimationFrame(() => {
    if (document.activeElement && document.activeElement !== document.body) {
      document.activeElement.blur();
    }
  });
})();
"""


def _build_settings_state() -> tuple[Dict[str, Any], Dict[str, Any]]:
    cfg = store.load_config()
    appearance = onigiri_bridge.resolve_appearance(cfg)
    sheets = store.build_sheet_payloads(cfg)
    accent_choices = [
        {"key": key, "label": data["label"], "light": data["light"], "dark": data["dark"]}
        for key, data in store.ACCENT_PRESETS.items()
    ]
    state = {
        "config": {k: v for k, v in cfg.items() if k != "sheets"},
        "sheets": sheets,
        "appearance": appearance,
        "hotkeyChoices": store.HOTKEY_CHOICES,
        "accentChoices": accent_choices,
        "onigiriAccentHex": onigiri_bridge.onigiri_accent(bool(appearance["isDark"])),
    }
    return state, appearance


def _build_settings_body(state: Dict[str, Any], appearance: Dict[str, Any]) -> str:
    _, sprite = web_shared.build_sprite_and_head(SETTINGS_ICONS)
    detected = bool(appearance.get("onigiriDetected"))
    version = str(appearance.get("onigiriVersion") or "")
    onigiri_label = f"Onigiri {version}".strip() if detected else "Onigiri Companion"
    onigiri_desc = (
        "Connected — Paper mounts in Onigiri's menu, syncs theme & corner radius, and can be pinned to your sidebar."
        if detected
        else "Install Onigiri to sync themes, corner radius, and pin Paper directly in your Anki sidebar."
    )
    open_onigiri_btn = (
        f'<button type="button" class="btn" id="openOnigiriBtn">'
        f'{icons.icon_html("grid-dashboard-bento", "di", 15)}'
        f"<span>Onigiri Settings</span></button>"
        if detected
        else ""
    )

    return f"""
{sprite}
<header class="dock-wrap">
  <div class="pill-dock">
    <div class="dock-brand" title="Paper v3.0 · by Peace">
      <span class="brand-icon">{icons.PAPER_LOGO_SVG}</span>
      <h1>Paper</h1>
    </div>

    <span class="dock-sep" aria-hidden="true"></span>

    <nav class="tab-pill dock-tabs" id="tabNav" role="tablist" aria-label="Paper settings sections">
      <span class="tab-pill-indicator" aria-hidden="true"></span>
      <button type="button" role="tab" data-tab="sheets" aria-selected="true">
        {icons.icon_html("notebook", "di", 15)}
        <span>Sheets</span>
        <span class="tab-count" id="sheetTabCount">0</span>
      </button>
      <button type="button" role="tab" data-tab="controls" aria-selected="false">
        {icons.icon_html("keyboard-wireless", "di", 15)}
        <span>Controls</span>
      </button>
      <button type="button" role="tab" data-tab="appearance" aria-selected="false">
        {icons.icon_html("color-palette", "di", 15)}
        <span>Appearance</span>
      </button>
    </nav>

    <span class="dock-sep" aria-hidden="true"></span>

    <div class="dock-actions">
      <button type="button" class="dock-icon-btn onigiri-dot-btn" id="onigiriDockBtn" data-connected="{str(detected).lower()}" title="{onigiri_label} · Appearance &amp; Onigiri" aria-label="{onigiri_label}">
        {icons.ONIGIRI_MINI_SVG}
        <span class="status-dot" aria-hidden="true"></span>
      </button>
      <button type="button" class="dock-icon-btn" id="openFolderBtn" title="Open sheets folder" aria-label="Open sheets folder">
        {icons.icon_html("folder-default", "di", 16)}
      </button>
      <button type="button" class="btn primary dock-cta" id="openViewerBtn">
        {icons.icon_html("eye-on", "di", 15)}
        <span>Viewer</span>
      </button>
    </div>
  </div>
</header>

<main class="content">
  <!-- TAB 1: SHEETS -->
  <section id="panel-sheets" class="tab-panel" role="tabpanel">
    <button type="button" id="dropzone" class="dropzone">
      <span class="drop-symbol" aria-hidden="true">
        {icons.icon_html("cloud-arrow-upload", "di", 22)}
      </span>
      <span class="drop-title">Drop cheat sheets here or click to browse</span>
      <span class="drop-hint">PNG, JPG, WebP, GIF, or SVG · Changes apply instantly with no restart</span>
    </button>

    <div class="section-head">
      <h2>Your Notebook</h2>
      <span class="meta tnum" id="sheetMeta"></span>
    </div>

    <div id="sheetGrid" class="sheet-grid"></div>
    <div id="emptyBox" class="empty-box" hidden>
      No cheat sheets added yet. Drop images above to start building your study notebook.
    </div>
  </section>

  <!-- TAB 2: CONTROLS -->
  <section id="panel-controls" class="tab-panel" role="tabpanel" hidden>
    <div class="card">
      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Reviewer Hotkey</div>
          <div class="row-desc">Toggles Paper while reviewing cards. Applies immediately — no restart needed.</div>
        </div>
        <div id="hotkeyDropdown"></div>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Default Fit Mode</div>
          <div class="row-desc">How cheat sheets scale when you open the viewer.</div>
        </div>
        <div id="fitDropdown"></div>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Always on Top</div>
          <div class="row-desc">Keep Paper floating above Anki while you answer cards.</div>
        </div>
        <button type="button" class="switch" id="pinSwitch" role="switch" aria-checked="false" aria-label="Always on top">
          <span class="switch-thumb"></span>
        </button>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Remember Last Sheet</div>
          <div class="row-desc">Reopen the same cheat sheet you viewed last time.</div>
        </div>
        <button type="button" class="switch" id="rememberSwitch" role="switch" aria-checked="true" aria-label="Remember last sheet">
          <span class="switch-thumb"></span>
        </button>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Viewer Opacity</div>
          <div class="row-desc">Lower opacity to peek at your card behind a pinned sheet.</div>
        </div>
        <div class="range-wrap">
          <input type="range" id="opacityRange" class="range-input" min="60" max="100" step="5" value="100" aria-label="Viewer opacity">
          <span id="opacityVal" class="range-val tnum">100%</span>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="shortcut-grid">
        <div class="shortcut-item"><span>Toggle Paper</span><kbd class="kbd" id="shortcutHotkeyKbd">W</kbd></div>
        <div class="shortcut-item"><span>Jump to sheet</span><kbd class="kbd">1 – 9</kbd></div>
        <div class="shortcut-item"><span>Prev / Next</span><span><kbd class="kbd">←</kbd> <kbd class="kbd">→</kbd></span></div>
        <div class="shortcut-item"><span>Zoom in / out</span><span><kbd class="kbd">+</kbd> <kbd class="kbd">-</kbd></span></div>
        <div class="shortcut-item"><span>Pin on top</span><kbd class="kbd">P</kbd></div>
        <div class="shortcut-item"><span>Close viewer</span><kbd class="kbd">Esc</kbd></div>
      </div>
    </div>
  </section>

  <!-- TAB 3: APPEARANCE & ONIGIRI -->
  <section id="panel-appearance" class="tab-panel" role="tabpanel" hidden>
    <div class="card">
      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Theme</div>
          <div class="row-desc">Sync automatically with Onigiri, follow Anki, or pick Washi Light / Sumi Dark.</div>
        </div>
        <div id="themeDropdown"></div>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Accent Color</div>
          <div class="row-desc">Use Onigiri's accent color or pick a signature Paper ink tone.</div>
        </div>
        <div id="accentDropdown"></div>
      </div>
    </div>

    <div class="onigiri-card">
      <div class="onigiri-card-left">
        <div class="onigiri-emblem">{icons.ONIGIRI_MINI_SVG}</div>
        <div class="row-info">
          <div class="row-title">Onigiri Ecosystem Integration</div>
          <div class="row-desc">{onigiri_desc}</div>
        </div>
      </div>
      {open_onigiri_btn}
    </div>

    <div class="card">
      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Show Deck Browser &amp; Onigiri Widget</div>
          <div class="row-desc">Displays your cheat sheets card in Onigiri's Bento Widget Grid for one-click access.</div>
        </div>
        <button type="button" class="switch" id="widgetSwitch" role="switch" aria-checked="true" aria-label="Show Onigiri widget">
          <span class="switch-thumb"></span>
        </button>
      </div>

      <div class="card-row">
        <div class="row-info">
          <div class="row-title">Expose in Onigiri Sidebar</div>
          <div class="row-desc">Makes Paper available to pin inside Onigiri's sidebar layout editor.</div>
        </div>
        <button type="button" class="switch" id="sidebarSwitch" role="switch" aria-checked="true" aria-label="Expose in Onigiri sidebar">
          <span class="switch-thumb"></span>
        </button>
      </div>
    </div>

    <div class="support-bar">
      <span>Paper v3.0 · Allo Variable &amp; dooicons · Crafted for Anki &amp; Onigiri</span>
      <button type="button" class="btn" id="supportBtn">
        {icons.icon_html("coffee-cup-01", "di", 15)}
        <span>Support Peace</span>
      </button>
    </div>
  </section>
</main>

<div id="toastHost" class="toast-host"></div>
{web_shared.build_bootstrap_script(state, appearance)}
<script>{SETTINGS_JS}</script>
"""


def _center_dialog(dialog: QDialog) -> None:
    try:
        parent = dialog.parentWidget() or mw
        screen = (
            parent.screen()
            if parent is not None and hasattr(parent, "screen")
            else QApplication.screenAt(QCursor.pos())
        ) or QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        frame = dialog.frameGeometry()
        frame.moveCenter(avail.center())
        x = max(avail.x(), min(frame.x(), avail.x() + avail.width() - frame.width()))
        y = max(avail.y(), min(frame.y(), avail.y() + avail.height() - frame.height()))
        dialog.move(x, y)
    except Exception:
        pass


class PaperSettingsDialog(QDialog):
    def __init__(self) -> None:
        super().__init__(mw)
        self._closed = False
        self._centered_once = False
        self.setWindowTitle("Paper Settings")
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setMinimumSize(QSize(640, 500))
        self.resize(780, 620)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web = AnkiWebView(parent=self, title="paper_settings")
        self.web.set_bridge_command(self._on_bridge, self)
        layout.addWidget(self.web)

        state, appearance = _build_settings_state()
        head = web_shared.build_head(SETTINGS_CSS)
        body = _build_settings_body(state, appearance)
        try:
            self.web.stdHtml(body, css=[], head=head, context=self, default_css=False)
        except TypeError:
            self.web.stdHtml(body, css=[], head=head, context=self)

        self.finished.connect(self.teardown)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._centered_once:
            self._centered_once = True
            _center_dialog(self)
            QTimer.singleShot(0, lambda: (not self._closed) and _center_dialog(self))

    def closeEvent(self, event) -> None:
        self.teardown()
        super().closeEvent(event)

    def teardown(self, *_args) -> None:
        global _dialog
        if self._closed:
            return
        self._closed = True
        try:
            self.web.eval("window.__paperCleanup && window.__paperCleanup();")
        except Exception:
            pass
        try:
            self.web.cleanup()
        except Exception:
            pass
        if _dialog is self:
            _dialog = None
        self.deleteLater()

    def _ok(self, message: str = "") -> Dict[str, Any]:
        state, _ = _build_settings_state()
        payload: Dict[str, Any] = {"ok": True, "state": state}
        if message:
            payload["message"] = message
        return payload

    def _notify_changed(self, cfg: Dict[str, Any]) -> None:
        viewer.refresh_if_open()
        if callable(_on_config_changed_cb):
            try:
                _on_config_changed_cb(cfg)
            except Exception:
                pass

    def _on_bridge(self, message: str):
        if not isinstance(message, str) or not message.startswith("paper_settings:"):
            return None
        try:
            req = json.loads(message[len("paper_settings:"):])
            action = req.get("action", "")
            payload = req.get("payload") or {}
        except ValueError:
            return {"ok": False, "error": "Malformed request"}

        try:
            if action == "updateConfig":
                patch = payload.get("patch") or {}
                if not isinstance(patch, dict):
                    return {"ok": False, "error": "Invalid config patch"}
                cfg = store.update_config(patch)
                self._notify_changed(cfg)
                return self._ok()

            if action == "pickFiles":
                files, _ = QFileDialog.getOpenFileNames(
                    self,
                    "Add Cheat Sheet Images",
                    os.path.expanduser("~"),
                    "Images (*.png *.jpg *.jpeg *.webp *.gif *.svg)",
                )
                if not files:
                    return {"ok": True}
                cfg, added = store.add_sheets_from_paths(files)
                self._notify_changed(cfg)
                count = len(added)
                msg = (
                    f"Added {added[0]}" if count == 1
                    else (f"Added {count} cheat sheets" if count > 1 else "No supported images selected")
                )
                return self._ok(message=msg)

            if action == "dropFile":
                name = str(payload.get("name") or "sheet.png")
                data_url = str(payload.get("dataUrl") or "")
                cfg, title, err = store.add_sheet_from_data_url(name, data_url)
                if err:
                    return {"ok": False, "error": err}
                self._notify_changed(cfg)
                return self._ok(message=f"Added {title}")

            if action == "renameSheet":
                sid = str(payload.get("id") or "")
                title = str(payload.get("title") or "")
                cfg, changed = store.rename_sheet(sid, title)
                if changed:
                    self._notify_changed(cfg)
                return self._ok()

            if action == "reorderSheet":
                sid = str(payload.get("id") or "")
                direction = int(payload.get("direction") or 0)
                cfg, changed = store.reorder_sheet(sid, direction)
                if changed:
                    self._notify_changed(cfg)
                return self._ok()

            if action == "deleteSheet":
                sid = str(payload.get("id") or "")
                cfg, removed_title = store.delete_sheet(sid)
                if removed_title:
                    self._notify_changed(cfg)
                    return self._ok(message=f"Deleted {removed_title}")
                return self._ok()

            if action == "openViewer":
                raw_idx = payload.get("index")
                idx = int(raw_idx) if raw_idx is not None else None
                viewer.open_viewer(select_index=idx)
                return {"ok": True}

            if action == "openFolder":
                store.ensure_dirs()
                openFolder(store.SHEETS_DIR)
                return {"ok": True}

            if action == "openOnigiri":
                onigiri_bridge.open_onigiri_settings()
                return {"ok": True}

            if action == "openUrl":
                url = str(payload.get("url") or "")
                if url.startswith("https://"):
                    webbrowser.open(url)
                return {"ok": True}

        except Exception as exc:
            return {"ok": False, "error": str(exc) or exc.__class__.__name__}

        return {"ok": False, "error": f"Unknown action: {action}"}


def set_on_config_changed_callback(cb: Callable[[Dict[str, Any]], None]) -> None:
    global _on_config_changed_cb
    _on_config_changed_cb = cb


def open_settings_dialog() -> None:
    """Open or focus the single Paper Settings dialog."""
    global _dialog
    if _dialog is not None:
        try:
            _dialog.raise_()
            _dialog.activateWindow()
            return
        except RuntimeError:
            _dialog = None

    _dialog = PaperSettingsDialog()
    _dialog.show()
    _dialog.raise_()
    _dialog.activateWindow()


def close_settings_dialog() -> None:
    global _dialog
    if _dialog is None:
        return
    try:
        _dialog.teardown()
    except RuntimeError:
        pass
    _dialog = None


# Backwards-compatible alias
open_hotkey_dialog = open_settings_dialog
