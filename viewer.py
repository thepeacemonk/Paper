"""Lightweight, zero-leak cheat-sheet viewer for Paper.

Uses a single reusable ``AnkiWebView`` dialog per session for near-instant
hotkey toggling during reviews, with zero idle CPU usage (all spring loops
stop when settled) and complete WebView + Qt teardown on close or profile switch.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, Optional

from aqt import mw
from aqt.qt import (
    QApplication,
    QCursor,
    QDialog,
    QKeyEvent,
    QSize,
    Qt,
    QTimer,
    QVBoxLayout,
)
from aqt.webview import AnkiWebView

from . import icons, onigiri_bridge, store, web_shared

_viewer: Optional["PaperViewerDialog"] = None
_open_settings_cb: Optional[Callable[[], None]] = None

VIEWER_ICONS = (
    "chevron-down",
    "chevron-left",
    "chevron-right",
    "check-tick-single",
    "search-default-zoom-in",
    "search-default-zoom-out",
    "maximize-two-arrow",
    "pin-default",
    "pin-slant",
    "settings-01",
    "multiple-cross-cancel-default",
    "photo-image-plus",
    "refresh",
)

VIEWER_CSS = r"""
body {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
  user-select: none;
}

.topbar {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  height: 52px;
  padding: 0 12px;
  background: var(--surface);
  border-bottom: 1px solid var(--line);
  position: relative;
  z-index: 30;
}

.topbar-left,
.topbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.topbar-left {
  flex: 1 1 auto;
}

.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 26px;
  flex: none;
}
.brand-mark svg {
  height: 100%;
  width: auto;
  display: block;
}

.sheet-picker {
  flex: 0 1 240px;
  min-width: 140px;
}
.sheet-picker .spring-trigger {
  height: 34px;
  background: var(--surface-2);
}

.nav-group,
.zoom-group {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border-radius: var(--radius-control);
  background: var(--bg-subtle);
  border: 1px solid var(--line);
}

.nav-group .btn,
.zoom-group .btn {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  border-color: transparent;
  background: transparent;
}
.nav-group .btn:hover:not(:disabled),
.zoom-group .btn:hover:not(:disabled) {
  background: var(--surface);
}

.counter {
  min-width: 44px;
  text-align: center;
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-2);
  padding: 0 4px;
}

.zoom-readout {
  min-width: 46px;
  height: 28px;
  padding: 0 6px;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
}
.zoom-readout:hover {
  background: var(--surface);
  color: var(--ink);
}

.divider {
  width: 1px;
  height: 18px;
  background: var(--line);
  margin: 0 2px;
}

/* ---- Stage ---- */
.stage-wrap {
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  background-color: var(--bg);
  background-image: radial-gradient(var(--stage-dot) 1px, transparent 1px);
  background-size: 18px 18px;
}

.stage-inner {
  min-width: 100%;
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.stage-inner.align-top {
  align-items: flex-start;
}

.sheet-frame {
  position: relative;
  display: inline-flex;
  border-radius: calc(var(--radius-window) - 2px);
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: 0 10px 30px -12px rgba(0, 0, 0, 0.22);
  overflow: hidden;
  transition: opacity 150ms ease, transform 200ms var(--ease-out);
}
.sheet-frame.switching {
  opacity: 0.35;
  transform: scale(0.992);
}

.sheet-img {
  display: block;
  max-width: none;
  height: auto;
  user-select: none;
  -webkit-user-drag: none;
}

.stage-wrap.mode-width .sheet-frame {
  max-width: 100%;
}
.stage-wrap.mode-width .sheet-img {
  width: 100%;
  max-width: 100%;
  height: auto;
}

.stage-wrap.mode-contain .sheet-frame {
  max-width: 100%;
  max-height: calc(100vh - 134px);
}
.stage-wrap.mode-contain .sheet-img {
  max-width: calc(100vw - 44px);
  max-height: calc(100vh - 138px);
  width: auto;
  height: auto;
  object-fit: contain;
}

.stage-wrap.can-pan {
  cursor: grab;
}
.stage-wrap.panning {
  cursor: grabbing;
}

/* ---- Empty State ---- */
.empty-state {
  margin: auto;
  max-width: 360px;
  padding: 28px 24px;
  border-radius: var(--radius-window);
  background: var(--surface);
  border: 1px solid var(--line);
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  box-shadow: var(--menu-shadow);
}
.empty-logo {
  height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.empty-logo svg {
  height: 100%;
  width: auto;
  display: block;
}
.empty-state h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 650;
  letter-spacing: -0.02em;
}
.empty-state p {
  margin: 0;
  font-size: 13px;
  color: var(--muted);
  line-height: 1.5;
}

/* ---- Bottom Bar + Pagination Dots ---- */
.footer {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  height: 38px;
  padding: 0 14px;
  background: var(--surface);
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
}

.dots {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.dot-btn {
  width: 7px;
  height: 7px;
  padding: 0;
  border: 0;
  border-radius: 999px;
  background: var(--line-strong);
  transition: width 240ms cubic-bezier(.22, 1.25, .36, 1), background-color 180ms ease;
}
.dot-btn:hover {
  background: var(--muted);
}
.dot-btn[aria-current="true"] {
  width: 22px;
  background: var(--accent);
}

.hints {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
}
.hint-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.onigiri-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 540;
}
.onigiri-tag svg {
  width: 14px;
  height: 14px;
}
"""


VIEWER_JS = r"""
(() => {
  "use strict";
  const UI = window.PaperUI;
  const ac = new AbortController();
  const { signal } = ac;
  UI.registerCleanup(() => ac.abort());

  let state = window.__PAPER_INITIAL_STATE__;
  let currentIdx = Math.max(0, state.currentIndex || 0);
  let zoom = 1;
  let fitMode = state.fitMode || "width";
  let manualZoom = false;

  const sheetPickerHost = document.getElementById("sheetPicker");
  const prevBtn = document.getElementById("prevBtn");
  const nextBtn = document.getElementById("nextBtn");
  const counterEl = document.getElementById("counter");
  const zoomOutBtn = document.getElementById("zoomOutBtn");
  const zoomInBtn = document.getElementById("zoomInBtn");
  const zoomReadout = document.getElementById("zoomReadout");
  const fitBtn = document.getElementById("fitBtn");
  const pinBtn = document.getElementById("pinBtn");
  const settingsBtn = document.getElementById("settingsBtn");
  const closeBtn = document.getElementById("closeBtn");
  const stageWrap = document.getElementById("stageWrap");
  const stageInner = document.getElementById("stageInner");
  const sheetFrame = document.getElementById("sheetFrame");
  const sheetImg = document.getElementById("sheetImg");
  const emptyState = document.getElementById("emptyState");
  const emptyAddBtn = document.getElementById("emptyAddBtn");
  const dotsEl = document.getElementById("dots");
  const hotkeyHintEl = document.getElementById("hotkeyHint");
  const toast = UI.createToast(document.getElementById("toastHost"));

  const sheetMenu = UI.createSpringDropdown(sheetPickerHost, {
    label: "Switch cheat sheet",
    emptyLabel: "No sheets yet",
    options: [],
    onChange: (val) => {
      const idx = state.sheets.findIndex((s) => s.id === val);
      if (idx >= 0) selectSheet(idx);
    },
  });

  function send(action, payload) {
    return UI.callPy("paper_viewer", action, payload);
  }

  function applyZoomLayout() {
    stageWrap.classList.remove("mode-width", "mode-contain", "can-pan");
    if (!manualZoom) {
      if (fitMode === "width") {
        stageWrap.classList.add("mode-width");
        sheetImg.style.width = "";
        zoomReadout.textContent = "Fit W";
      } else if (fitMode === "contain") {
        stageWrap.classList.add("mode-contain");
        sheetImg.style.width = "";
        zoomReadout.textContent = "Fit";
      } else {
        sheetImg.style.width = sheetImg.naturalWidth ? sheetImg.naturalWidth + "px" : "";
        zoomReadout.textContent = "100%";
      }
    } else {
      const baseW = sheetImg.naturalWidth || 720;
      sheetImg.style.width = Math.round(baseW * zoom) + "px";
      zoomReadout.textContent = Math.round(zoom * 100) + "%";
    }

    requestAnimationFrame(() => {
      const tall = stageInner.scrollHeight > stageWrap.clientHeight + 8;
      stageInner.classList.toggle("align-top", tall);
      const overflows =
        stageWrap.scrollWidth > stageWrap.clientWidth + 4 ||
        stageWrap.scrollHeight > stageWrap.clientHeight + 4;
      stageWrap.classList.toggle("can-pan", overflows && state.sheets.length > 0);
    });
  }

  function renderDots() {
    const total = state.sheets.length;
    if (total <= 1 || total > 16) {
      dotsEl.replaceChildren();
      return;
    }
    const frag = document.createDocumentFragment();
    for (let i = 0; i < total; i++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dot-btn";
      btn.dataset.index = String(i);
      btn.title = `${i + 1}. ${state.sheets[i].title}`;
      btn.setAttribute("aria-label", `Open sheet ${i + 1}: ${state.sheets[i].title}`);
      if (i === currentIdx) btn.setAttribute("aria-current", "true");
      frag.append(btn);
    }
    dotsEl.replaceChildren(frag);
  }

  function updatePinVisual() {
    const pinned = Boolean(state.alwaysOnTop);
    pinBtn.classList.toggle("active-pin", pinned);
    pinBtn.setAttribute("aria-pressed", String(pinned));
    pinBtn.title = pinned ? "Unpin window (P)" : "Pin always on top (P)";
    const use = pinBtn.querySelector("use");
    if (use) use.setAttribute("href", pinned ? "#di-pin-slant" : "#di-pin-default");
  }

  function selectSheet(idx, silent = false) {
    const sheets = state.sheets || [];
    const total = sheets.length;
    if (total === 0) {
      sheetFrame.hidden = true;
      emptyState.hidden = false;
      sheetImg.removeAttribute("src");
      counterEl.textContent = "0 / 0";
      prevBtn.disabled = true;
      nextBtn.disabled = true;
      zoomOutBtn.disabled = true;
      zoomInBtn.disabled = true;
      fitBtn.disabled = true;
      renderDots();
      return;
    }

    currentIdx = ((idx % total) + total) % total;
    const item = sheets[currentIdx];
    emptyState.hidden = true;
    sheetFrame.hidden = false;
    prevBtn.disabled = total <= 1;
    nextBtn.disabled = total <= 1;
    zoomOutBtn.disabled = false;
    zoomInBtn.disabled = false;
    fitBtn.disabled = false;
    counterEl.textContent = `${currentIdx + 1} / ${total}`;

    sheetMenu.setValue(item.id, !silent);

    if (sheetImg.dataset.srcUrl !== item.url) {
      sheetFrame.classList.add("switching");
      sheetImg.dataset.srcUrl = item.url;
      sheetImg.alt = item.title;
      sheetImg.src = item.url;
    } else {
      applyZoomLayout();
    }

    renderDots();
    if (!silent) {
      send("selectSheet", { id: item.id, index: currentIdx });
    }
  }

  function syncState(nextState, appearance) {
    if (appearance) UI.applyAppearance(appearance);
    if (!nextState) return;
    state = nextState;
    fitMode = state.fitMode || "width";
    hotkeyHintEl.textContent = state.hotkey || "W";
    updatePinVisual();

    const opts = (state.sheets || []).map((s) => ({
      value: s.id,
      label: s.title,
      badge: s.slot <= 10 ? String(s.slot === 10 ? 0 : s.slot) : String(s.slot),
    }));
    const targetIdx = Math.max(0, Math.min(state.currentIndex || 0, Math.max(0, opts.length - 1)));
    const activeId = opts[targetIdx] ? opts[targetIdx].value : undefined;
    sheetMenu.setOptions(opts, activeId);
    selectSheet(targetIdx, true);
  }

  sheetImg.addEventListener("load", () => {
    sheetFrame.classList.remove("switching");
    stageWrap.scrollTop = 0;
    stageWrap.scrollLeft = 0;
    applyZoomLayout();
  }, { signal });

  sheetImg.addEventListener("error", () => {
    sheetFrame.classList.remove("switching");
    toast.show("Could not load sheet image", "error");
  }, { signal });

  prevBtn.addEventListener("click", () => selectSheet(currentIdx - 1), { signal });
  nextBtn.addEventListener("click", () => selectSheet(currentIdx + 1), { signal });

  function stepZoom(delta) {
    if (!state.sheets.length) return;
    if (!manualZoom) {
      const rendered = sheetImg.getBoundingClientRect().width;
      const nat = sheetImg.naturalWidth || rendered || 720;
      zoom = Math.max(0.4, Math.min(3.0, rendered / nat));
    }
    manualZoom = true;
    zoom = Math.max(0.4, Math.min(3.0, Math.round((zoom + delta) * 20) / 20));
    applyZoomLayout();
  }

  function cycleFitMode() {
    manualZoom = false;
    const order = ["width", "contain", "actual"];
    fitMode = order[(order.indexOf(fitMode) + 1) % order.length];
    zoom = 1;
    applyZoomLayout();
    const names = { width: "Fit Width", contain: "Fit Window", actual: "Actual Size (100%)" };
    toast.show(names[fitMode]);
  }

  zoomOutBtn.addEventListener("click", () => stepZoom(-0.15), { signal });
  zoomInBtn.addEventListener("click", () => stepZoom(0.15), { signal });
  zoomReadout.addEventListener("click", () => {
    manualZoom = false;
    zoom = 1;
    applyZoomLayout();
  }, { signal });
  fitBtn.addEventListener("click", cycleFitMode, { signal });

  pinBtn.addEventListener("click", async () => {
    const next = !state.alwaysOnTop;
    state.alwaysOnTop = next;
    updatePinVisual();
    await send("setPin", { alwaysOnTop: next });
    toast.show(next ? "Pinned always on top" : "Unpinned");
  }, { signal });

  settingsBtn.addEventListener("click", () => send("openSettings"), { signal });
  emptyAddBtn.addEventListener("click", () => send("openSettings"), { signal });
  closeBtn.addEventListener("click", () => send("hide"), { signal });

  dotsEl.addEventListener("click", (e) => {
    const btn = e.target.closest(".dot-btn");
    if (!btn) return;
    const idx = Number(btn.dataset.index);
    if (!Number.isNaN(idx)) selectSheet(idx);
  }, { signal });

  // Ctrl/Cmd + Wheel zoom
  stageWrap.addEventListener("wheel", (e) => {
    if (!(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    stepZoom(e.deltaY < 0 ? 0.1 : -0.1);
  }, { signal, passive: false });

  // Drag-to-pan when overflowing
  let pan = null;
  stageWrap.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || !stageWrap.classList.contains("can-pan")) return;
    pan = { x: e.clientX, y: e.clientY, sl: stageWrap.scrollLeft, st: stageWrap.scrollTop };
    stageWrap.classList.add("panning");
    try { stageWrap.setPointerCapture(e.pointerId); } catch {}
  }, { signal });

  stageWrap.addEventListener("pointermove", (e) => {
    if (!pan) return;
    stageWrap.scrollLeft = pan.sl - (e.clientX - pan.x);
    stageWrap.scrollTop = pan.st - (e.clientY - pan.y);
  }, { signal });

  function endPan() {
    if (!pan) return;
    pan = null;
    stageWrap.classList.remove("panning");
  }
  stageWrap.addEventListener("pointerup", endPan, { signal });
  stageWrap.addEventListener("pointercancel", endPan, { signal });

  // Keyboard shortcuts inside WebView
  document.addEventListener("keydown", (e) => {
    if (sheetMenu.isOpen()) return;
    if (e.target && e.target.closest("input, textarea")) return;

    const k = e.key;
    if (k === "Escape") {
      e.preventDefault();
      send("hide");
      return;
    }
    if (!e.ctrlKey && !e.metaKey && !e.altKey) {
      if (k >= "1" && k <= "9") {
        const idx = Number(k) - 1;
        if (idx < state.sheets.length) {
          e.preventDefault();
          selectSheet(idx);
        }
        return;
      }
      if (k === "0") {
        if (state.sheets.length >= 10) {
          e.preventDefault();
          selectSheet(9);
        } else {
          manualZoom = false;
          zoom = 1;
          applyZoomLayout();
        }
        return;
      }
      if (k === "ArrowLeft" || k === "a" || k === "A") {
        if (state.sheets.length > 1) {
          e.preventDefault();
          selectSheet(currentIdx - 1);
        }
        return;
      }
      if (k === "ArrowRight" || k === "d" || k === "D") {
        if (state.sheets.length > 1) {
          e.preventDefault();
          selectSheet(currentIdx + 1);
        }
        return;
      }
      if (k === "+" || k === "=") {
        e.preventDefault();
        stepZoom(0.15);
        return;
      }
      if (k === "-") {
        e.preventDefault();
        stepZoom(-0.15);
        return;
      }
      if (k === "p" || k === "P") {
        e.preventDefault();
        pinBtn.click();
        return;
      }
      if (state.hotkey && state.hotkey.length === 1 && k.toLowerCase() === state.hotkey.toLowerCase()) {
        e.preventDefault();
        send("hide");
        return;
      }
    }
  }, { signal });

  window.addEventListener("resize", () => {
    if (!manualZoom) applyZoomLayout();
  }, { signal });

  window.__paperViewerSync = syncState;
  syncState(state, window.__PAPER_INITIAL_APPEARANCE__);
})();
"""


def _build_viewer_state(select_index: Optional[int] = None) -> tuple[Dict[str, Any], Dict[str, Any]]:
    cfg = store.load_config()
    appearance = onigiri_bridge.resolve_appearance(cfg)
    sheets = store.build_sheet_payloads(cfg)

    idx = 0
    if select_index is not None and 0 <= select_index < len(sheets):
        idx = select_index
    elif cfg.get("remember_last_sheet") and cfg.get("last_sheet_id"):
        saved_id = cfg["last_sheet_id"]
        found = next((i for i, s in enumerate(sheets) if s["id"] == saved_id), -1)
        if found >= 0:
            idx = found

    state = {
        "sheets": sheets,
        "currentIndex": idx,
        "hotkey": cfg["hotkey"],
        "fitMode": cfg["fit_mode"],
        "alwaysOnTop": cfg["always_on_top"],
        "opacity": cfg["viewer_opacity"],
        "onigiriDetected": appearance["onigiriDetected"],
    }
    return state, appearance


def _build_viewer_body(state: Dict[str, Any], appearance: Dict[str, Any]) -> str:
    _, sprite = web_shared.build_sprite_and_head(VIEWER_ICONS)
    onigiri_badge = (
        f'<span class="onigiri-tag">{icons.ONIGIRI_MINI_SVG}<span>Onigiri</span></span>'
        if appearance.get("onigiriDetected")
        else '<span class="onigiri-tag">Paper</span>'
    )
    return f"""
{sprite}
<header class="topbar">
  <div class="topbar-left">
    <span class="brand-mark" title="Paper">{icons.PAPER_LOGO_SVG}</span>
    <div id="sheetPicker" class="sheet-picker"></div>
    <div class="nav-group" role="group" aria-label="Sheet navigation">
      <button type="button" class="btn icon-only" id="prevBtn" title="Previous sheet (←)" aria-label="Previous sheet">
        {icons.icon_html("chevron-left", "di", 16)}
      </button>
      <span id="counter" class="counter tnum">0 / 0</span>
      <button type="button" class="btn icon-only" id="nextBtn" title="Next sheet (→)" aria-label="Next sheet">
        {icons.icon_html("chevron-right", "di", 16)}
      </button>
    </div>
  </div>
  <div class="topbar-right">
    <div class="zoom-group" role="group" aria-label="Zoom controls">
      <button type="button" class="btn icon-only" id="zoomOutBtn" title="Zoom out (-)" aria-label="Zoom out">
        {icons.icon_html("search-default-zoom-out", "di", 15)}
      </button>
      <button type="button" class="zoom-readout tnum" id="zoomReadout" title="Reset zoom">Fit W</button>
      <button type="button" class="btn icon-only" id="zoomInBtn" title="Zoom in (+)" aria-label="Zoom in">
        {icons.icon_html("search-default-zoom-in", "di", 15)}
      </button>
      <button type="button" class="btn icon-only" id="fitBtn" title="Cycle fit mode" aria-label="Cycle fit mode">
        {icons.icon_html("maximize-two-arrow", "di", 15)}
      </button>
    </div>
    <span class="divider" aria-hidden="true"></span>
    <button type="button" class="btn ghost icon-only" id="pinBtn" aria-pressed="false" title="Pin always on top (P)" aria-label="Pin always on top">
      {icons.icon_html("pin-default", "di", 16)}
    </button>
    <button type="button" class="btn ghost icon-only" id="settingsBtn" title="Paper Settings" aria-label="Paper Settings">
      {icons.icon_html("settings-01", "di", 16)}
    </button>
    <button type="button" class="btn ghost icon-only" id="closeBtn" title="Close (Esc)" aria-label="Close viewer">
      {icons.icon_html("multiple-cross-cancel-default", "di", 16)}
    </button>
  </div>
</header>

<main id="stageWrap" class="stage-wrap mode-width">
  <div id="stageInner" class="stage-inner">
    <div id="sheetFrame" class="sheet-frame" hidden>
      <img id="sheetImg" class="sheet-img" alt="" decoding="async">
    </div>
    <section id="emptyState" class="empty-state" hidden>
      <div class="empty-logo">{icons.PAPER_LOGO_SVG}</div>
      <h2>Your Paper notebook is empty</h2>
      <p>Drop PNG, JPG, WebP, or SVG cheat sheets in Paper Settings to pull them up instantly during reviews.</p>
      <button type="button" class="btn primary" id="emptyAddBtn">
        {icons.icon_html("photo-image-plus", "di", 16)}
        <span>Add Cheat Sheets</span>
      </button>
    </section>
  </div>
</main>

<footer class="footer">
  {onigiri_badge}
  <div id="dots" class="dots" aria-label="Sheet pages"></div>
  <div class="hints" aria-hidden="true">
    <span class="hint-item"><kbd class="kbd">1–9</kbd> jump</span>
    <span class="hint-item"><kbd class="kbd">←</kbd><kbd class="kbd">→</kbd> flip</span>
    <span class="hint-item"><kbd class="kbd" id="hotkeyHint">W</kbd> close</span>
  </div>
</footer>

<div id="toastHost" class="toast-host"></div>
{web_shared.build_bootstrap_script(state, appearance)}
<script>{VIEWER_JS}</script>
"""


def _center_on_screen(dialog: QDialog) -> None:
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


class PaperViewerDialog(QDialog):
    def __init__(self, initial_index: Optional[int] = None) -> None:
        super().__init__(mw)
        self._closed = False
        self._centered_once = False
        self._loaded = False

        cfg = store.load_config()
        self.setWindowTitle("Paper")
        self._apply_window_flags(bool(cfg.get("always_on_top", False)), show_again=False)
        self.setSizeGripEnabled(True)
        self.setMinimumSize(QSize(520, 380))
        w, h = cfg.get("viewer_size", [860, 620])
        self.resize(int(w), int(h))
        self._apply_opacity(int(cfg.get("viewer_opacity", 100)))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web = AnkiWebView(parent=self, title="paper_viewer")
        self.web.set_bridge_command(self._on_bridge, self)
        layout.addWidget(self.web)

        state, appearance = _build_viewer_state(initial_index)
        head = web_shared.build_head(VIEWER_CSS)
        body = _build_viewer_body(state, appearance)
        try:
            self.web.stdHtml(body, css=[], head=head, context=self, default_css=False)
        except TypeError:
            self.web.stdHtml(body, css=[], head=head, context=self)
        self._loaded = True

    def _apply_window_flags(self, always_on_top: bool, show_again: bool = True) -> None:
        flags = (
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        was_visible = self.isVisible()
        self.setWindowFlags(flags)
        if show_again and was_visible:
            self.show()
            self.raise_()
            self.activateWindow()

    def _apply_opacity(self, opacity_pct: int) -> None:
        try:
            self.setWindowOpacity(max(0.60, min(1.0, opacity_pct / 100.0)))
        except Exception:
            pass

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._centered_once:
            self._centered_once = True
            _center_on_screen(self)
            QTimer.singleShot(0, lambda: (not self._closed) and _center_on_screen(self))

    def sync(self, select_index: Optional[int] = None) -> None:
        if self._closed or not self._loaded:
            return
        state, appearance = _build_viewer_state(select_index)
        self._apply_opacity(int(state.get("opacity", 100)))
        self._apply_window_flags(bool(state.get("alwaysOnTop", False)), show_again=True)
        js = (
            "window.__paperViewerSync && window.__paperViewerSync("
            f"{json.dumps(state, ensure_ascii=False)}, "
            f"{json.dumps(appearance, ensure_ascii=False)});"
        )
        try:
            self.web.eval(js)
        except Exception:
            pass

    def hide_viewer(self) -> None:
        if self._closed:
            return
        self._save_size()
        try:
            self.web.eval("window.__paperPause && window.__paperPause();")
        except Exception:
            pass
        self.hide()
        self._restore_anki_focus()

    def _restore_anki_focus(self) -> None:
        try:
            if mw is not None:
                mw.activateWindow()
                if getattr(mw, "state", None) == "review" and getattr(mw, "reviewer", None):
                    mw.reviewer.web.setFocus()
        except Exception:
            pass

    def _save_size(self) -> None:
        try:
            if not self.isMaximized():
                store.update_config({"viewer_size": [self.width(), self.height()]})
        except Exception:
            pass

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide_viewer()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        # Full teardown when user explicitly closes via window X
        self.teardown()
        super().closeEvent(event)

    def teardown(self) -> None:
        global _viewer
        if self._closed:
            return
        self._closed = True
        self._save_size()
        try:
            self.web.eval("window.__paperCleanup && window.__paperCleanup();")
        except Exception:
            pass
        try:
            self.web.cleanup()
        except Exception:
            pass
        if _viewer is self:
            _viewer = None
        self.deleteLater()

    def _on_bridge(self, message: str):
        if not isinstance(message, str) or not message.startswith("paper_viewer:"):
            return None
        try:
            req = json.loads(message[len("paper_viewer:"):])
            action = req.get("action", "")
            payload = req.get("payload") or {}
        except ValueError:
            return {"ok": False}

        if action == "hide":
            self.hide_viewer()
            return {"ok": True}
        if action == "selectSheet":
            sid = str(payload.get("id") or "")
            if sid:
                store.update_config({"last_sheet_id": sid})
            return {"ok": True}
        if action == "setPin":
            pinned = bool(payload.get("alwaysOnTop", False))
            store.update_config({"always_on_top": pinned})
            self._apply_window_flags(pinned, show_again=True)
            return {"ok": True}
        if action == "openSettings":
            if callable(_open_settings_cb):
                _open_settings_cb()
            return {"ok": True}
        return {"ok": False}


def set_open_settings_callback(cb: Callable[[], None]) -> None:
    global _open_settings_cb
    _open_settings_cb = cb


def open_viewer(select_index: Optional[int] = None) -> None:
    global _viewer
    if _viewer is not None:
        try:
            _viewer.sync(select_index)
            _viewer.show()
            _viewer.raise_()
            _viewer.activateWindow()
            return
        except RuntimeError:
            _viewer = None

    _viewer = PaperViewerDialog(initial_index=select_index)
    _viewer.show()
    _viewer.raise_()
    _viewer.activateWindow()


def toggle_viewer() -> None:
    global _viewer
    if _viewer is not None:
        try:
            if _viewer.isVisible():
                _viewer.hide_viewer()
                return
            _viewer.sync()
            _viewer.show()
            _viewer.raise_()
            _viewer.activateWindow()
            return
        except RuntimeError:
            _viewer = None

    open_viewer()


def refresh_if_open() -> None:
    global _viewer
    if _viewer is None:
        return
    try:
        _viewer.sync()
    except RuntimeError:
        _viewer = None


def close_viewer() -> None:
    global _viewer
    if _viewer is None:
        return
    try:
        _viewer.teardown()
    except RuntimeError:
        pass
    _viewer = None
