"""Shared visual foundation, Allo Variable typography, and spring UI primitives.

Adapts the Spring Dropdown, Tab Pill, and Toast micro-interactions from
Galeria de componentes.html into a lightweight, zero-leak vanilla JS kit:
  - Every spring uses an on-demand requestAnimationFrame loop that stops
    automatically once settled (0% idle CPU).
  - Global listeners use AbortController and release cleanly on teardown.
  - All icons use bundled dooicons (stroke) and Allo Variable loads offline
    from ``web/fonts/AlloVariable.woff2``.
"""

from __future__ import annotations

import json
import urllib.parse
from typing import Any, Dict, Iterable

from . import icons, store


def addon_web_root() -> str:
    pkg = urllib.parse.quote(store._addon_package_name())
    return f"/_addons/{pkg}"


def build_font_css() -> str:
    root = addon_web_root()
    return f"""
@font-face {{
  font-family: "Allo";
  src: url("{root}/web/fonts/AlloVariable.woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}}
"""


BASE_CSS = r"""
:root {
  --font: "Allo", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
  --accent: #FF8ABA;
  --accent-ink: #BC4FAE;
  --accent-fg: #26101D;
  --accent-soft: rgba(255, 138, 186, 0.16);
  --accent-border: rgba(255, 138, 186, 0.42);
  --radius-window: 16px;
  --radius-card: 14px;
  --radius-control: 10px;
  --radius-pill: 999px;
  --ease-out: cubic-bezier(.2, .8, .2, 1);
  color-scheme: light dark;
}

:root[data-theme="light"] {
  color-scheme: light;
  --bg: #F4F3EE;
  --bg-subtle: #ECEAE3;
  --surface: #FFFFFF;
  --surface-2: #F8F7F4;
  --surface-hover: #EFECE5;
  --ink: #1C1B18;
  --ink-2: #57544C;
  --muted: #7B776D;
  --line: rgba(28, 27, 24, 0.10);
  --line-strong: rgba(28, 27, 24, 0.18);
  --pill-bg: #1C1B18;
  --pill-fg: #FFFFFF;
  --menu-bg: #FFFFFF;
  --menu-line: rgba(28, 27, 24, 0.12);
  --menu-shadow: 0 12px 32px -8px rgba(24, 22, 18, 0.18), 0 2px 6px rgba(24, 22, 18, 0.06);
  --hl-bg: rgba(28, 27, 24, 0.065);
  --kbd-bg: #F1EFEA;
  --kbd-line: rgba(28, 27, 24, 0.14);
  --good: #1D8C5B;
  --good-soft: rgba(29, 140, 91, 0.12);
  --bad: #C93A32;
  --bad-soft: rgba(201, 58, 50, 0.11);
  --stage-dot: rgba(28, 27, 24, 0.09);
  --scroll-thumb: rgba(28, 27, 24, 0.22);
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #141416;
  --bg-subtle: #1B1B1E;
  --surface: #1F1F23;
  --surface-2: #26262B;
  --surface-hover: #2C2C32;
  --ink: #F3F2EE;
  --ink-2: #B5B3AC;
  --muted: #84827B;
  --line: rgba(255, 255, 255, 0.09);
  --line-strong: rgba(255, 255, 255, 0.17);
  --pill-bg: #F3F2EE;
  --pill-fg: #151517;
  --menu-bg: #232328;
  --menu-line: rgba(255, 255, 255, 0.12);
  --menu-shadow: 0 16px 38px -8px rgba(0, 0, 0, 0.62), 0 2px 8px rgba(0, 0, 0, 0.35);
  --hl-bg: rgba(255, 255, 255, 0.085);
  --kbd-bg: #2B2B31;
  --kbd-line: rgba(255, 255, 255, 0.14);
  --good: #4AD896;
  --good-soft: rgba(74, 216, 150, 0.14);
  --bad: #FF756D;
  --bad-soft: rgba(255, 117, 109, 0.14);
  --stage-dot: rgba(255, 255, 255, 0.08);
  --scroll-thumb: rgba(255, 255, 255, 0.20);
}

*, *::before, *::after {
  box-sizing: border-box;
}

html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font);
  font-size: 14px;
  line-height: 1.45;
  font-optical-sizing: auto;
  font-variation-settings: "ROND" 44;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
  accent-color: var(--accent);
  scrollbar-color: var(--scroll-thumb) transparent;
}

button, input {
  font: inherit;
  color: inherit;
}

button {
  cursor: pointer;
}

button:focus-visible,
input:focus-visible,
[tabindex]:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

::selection {
  background: var(--accent-soft);
  color: var(--ink);
}

::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: var(--scroll-thumb);
  border-radius: 999px;
  border: 2px solid transparent;
  background-clip: content-box;
}

[hidden] {
  display: none !important;
}

.di {
  display: inline-block;
  flex: none;
  vertical-align: middle;
}

.tnum {
  font-variant-numeric: tabular-nums;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}

/* ---- Buttons ---- */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  height: 36px;
  padding: 0 13px;
  border-radius: var(--radius-control);
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink);
  font-size: 13px;
  font-weight: 560;
  white-space: nowrap;
  transition: background-color 140ms ease, border-color 140ms ease, transform 120ms var(--ease-out), opacity 140ms ease;
}
.btn:hover:not(:disabled) {
  background: var(--surface-hover);
  border-color: var(--line-strong);
}
.btn:active:not(:disabled) {
  transform: scale(0.97);
}
.btn:disabled {
  opacity: 0.42;
  cursor: default;
}
.btn.primary {
  background: var(--accent);
  border-color: transparent;
  color: var(--accent-fg);
  font-weight: 600;
}
.btn.primary:hover:not(:disabled) {
  filter: brightness(1.06);
  background: var(--accent);
}
.btn.ghost {
  background: transparent;
  border-color: transparent;
}
.btn.ghost:hover:not(:disabled) {
  background: var(--hl-bg);
  border-color: transparent;
}
.btn.danger:hover:not(:disabled) {
  background: var(--bad-soft);
  border-color: transparent;
  color: var(--bad);
}
.btn.icon-only {
  width: 34px;
  height: 34px;
  padding: 0;
}
.btn.active-pin {
  background: var(--accent-soft);
  border-color: var(--accent-border);
  color: var(--accent-ink);
}

.kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 21px;
  padding: 0 6px;
  border-radius: 6px;
  border: 1px solid var(--kbd-line);
  background: var(--kbd-bg);
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 620;
  letter-spacing: 0.01em;
  line-height: 1;
}

/* ---- Spring Dropdown (from Galeria de componentes.html) ---- */
.spring-dropdown {
  position: relative;
  display: inline-block;
  min-width: 170px;
  isolation: isolate;
}
.spring-dropdown[data-open] {
  z-index: 40;
}
.spring-trigger {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  height: 36px;
  padding: 0 10px 0 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-control);
  background: var(--surface);
  color: var(--ink);
  font-size: 13px;
  font-weight: 540;
  text-align: left;
  transform-origin: center;
  transition: background-color 140ms ease, border-color 140ms ease;
}
.spring-trigger:hover {
  background: var(--surface-hover);
  border-color: var(--line-strong);
}
.spring-dropdown[data-open] .spring-trigger {
  border-color: var(--accent-border);
}
.spring-val-wrap {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  height: 22px;
  overflow: hidden;
}
.spring-slot {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
  overflow: hidden;
}
.spring-slot-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 560;
}
.spring-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex: none;
  background: var(--dot-color, var(--accent));
  box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.14);
}
.spring-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 19px;
  padding: 0 5px;
  border-radius: 5px;
  background: var(--bg-subtle);
  border: 1px solid var(--line);
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 640;
  flex: none;
  font-variant-numeric: tabular-nums;
}
.spring-chevron {
  width: 15px;
  height: 15px;
  color: var(--muted);
  flex: none;
  will-change: transform;
}
.spring-panel {
  position: absolute;
  inset-inline-start: 0;
  top: calc(100% + 6px);
  min-width: 100%;
  width: max-content;
  max-width: min(290px, calc(100vw - 24px));
  height: 0;
  overflow: hidden;
  background: var(--menu-bg);
  border: 1px solid var(--menu-line);
  border-radius: 13px;
  box-shadow: var(--menu-shadow);
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform-origin: top center;
}
.spring-dropdown[data-align="end"] .spring-panel {
  inset-inline-start: auto;
  inset-inline-end: 0;
}
.spring-dropdown[data-placement="top"] .spring-panel {
  top: auto;
  bottom: calc(100% + 6px);
  transform-origin: bottom center;
}
.spring-scroll {
  max-height: min(280px, 46vh);
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
}
.spring-options {
  position: relative;
  padding: 5px;
}
.spring-highlight {
  position: absolute;
  inset: 0 5px auto;
  height: 0;
  border-radius: 8px;
  background: var(--hl-bg);
  pointer-events: none;
}
.spring-option {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 34px;
  padding: 5px 9px;
  border-radius: 8px;
  cursor: pointer;
  color: var(--ink);
  font-size: 13px;
  line-height: 1.25;
  user-select: none;
}
.spring-option-main {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.spring-option-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.spring-option[aria-selected="true"] .spring-option-label {
  font-weight: 620;
}
.spring-option-sub {
  color: var(--muted);
  font-size: 11px;
  margin-left: 2px;
}
.spring-tick {
  width: 15px;
  height: 15px;
  color: var(--accent-ink);
  flex: none;
  opacity: 0;
  transform: scale(0.75);
  transition: opacity 150ms ease, transform 180ms var(--ease-out);
}
.spring-option[aria-selected="true"] .spring-tick {
  opacity: 1;
  transform: scale(1);
}

/* ---- Tab Pill (from Galeria de componentes.html) ---- */
.tab-pill {
  position: relative;
  display: inline-flex;
  align-items: center;
  padding: 4px;
  border-radius: var(--radius-pill);
  background: var(--bg-subtle);
  border: 1px solid var(--line);
}
.tab-pill-indicator {
  position: absolute;
  left: 0;
  top: 4px;
  bottom: 4px;
  border-radius: var(--radius-pill);
  background: var(--surface);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.10), 0 0 0 1px var(--line);
  pointer-events: none;
}
.tab-pill button {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 13px;
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--muted);
  font-size: 13px;
  font-weight: 560;
  white-space: nowrap;
  transition: color 180ms ease;
}
.tab-pill button[aria-selected="true"] {
  color: var(--ink);
  font-weight: 620;
}
.tab-pill .tab-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--hl-bg);
  font-size: 11px;
  font-weight: 640;
  font-variant-numeric: tabular-nums;
}

/* ---- Toast ---- */
.toast-host {
  position: fixed;
  left: 50%;
  bottom: 16px;
  transform: translateX(-50%);
  z-index: 80;
  pointer-events: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.toast-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 999px;
  background: var(--pill-bg);
  color: var(--pill-fg);
  font-size: 12.5px;
  font-weight: 560;
  box-shadow: var(--menu-shadow);
  opacity: 0;
  transform: translateY(10px) scale(0.96);
  transition: opacity 180ms ease, transform 240ms var(--ease-out);
}
.toast-pill[data-visible="true"] {
  opacity: 1;
  transform: translateY(0) scale(1);
}
.toast-pill[data-kind="error"] {
  background: var(--bad);
  color: #FFFFFF;
}

/* ---- Switch ---- */
.switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 42px;
  height: 24px;
  padding: 2px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--bg-subtle);
  flex: none;
  transition: background-color 180ms ease, border-color 180ms ease;
}
.switch[aria-checked="true"] {
  background: var(--accent);
  border-color: transparent;
}
.switch-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #FFFFFF;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.24);
  transform: translateX(0);
  transition: transform 220ms cubic-bezier(.34, 1.45, .64, 1);
}
.switch[aria-checked="true"] .switch-thumb {
  transform: translateX(18px);
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
"""


SHARED_JS = r"""
window.PaperUI = (() => {
  "use strict";

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const cleanups = new Set();
  const pauseHooks = new Set();

  function registerCleanup(fn) {
    cleanups.add(fn);
    return () => cleanups.delete(fn);
  }

  function registerPause(fn) {
    pauseHooks.add(fn);
    return () => pauseHooks.delete(fn);
  }

  function cleanup() {
    for (const fn of Array.from(cleanups)) {
      try { fn(); } catch {}
    }
    cleanups.clear();
    pauseHooks.clear();
  }

  function pause() {
    for (const fn of Array.from(pauseHooks)) {
      try { fn(); } catch {}
    }
  }

  window.addEventListener("pagehide", cleanup, { once: true });
  window.__paperCleanup = cleanup;
  window.__paperPause = pause;

  function applyAppearance(appearance) {
    if (!appearance) return;
    const root = document.documentElement;
    root.dataset.theme = appearance.theme === "dark" ? "dark" : "light";
    if (appearance.accent) root.style.setProperty("--accent", appearance.accent);
    if (appearance.accentInk) root.style.setProperty("--accent-ink", appearance.accentInk);
    if (appearance.accentFg) root.style.setProperty("--accent-fg", appearance.accentFg);
    if (appearance.accentSoft) root.style.setProperty("--accent-soft", appearance.accentSoft);
    if (appearance.accentBorder) root.style.setProperty("--accent-border", appearance.accentBorder);
    if (typeof appearance.radius === "number") {
      root.style.setProperty("--radius-window", appearance.radius + "px");
    }
  }

  function callPy(prefix, action, payload) {
    const msg = prefix + ":" + JSON.stringify({ action, payload: payload || {} });
    return new Promise((resolve) => {
      if (typeof pycmd !== "function") {
        resolve({ ok: false, error: "Bridge unavailable" });
        return;
      }
      try {
        pycmd(msg, (response) => resolve(response || { ok: true }));
      } catch {
        try {
          pycmd(msg);
          resolve({ ok: true });
        } catch (err) {
          resolve({ ok: false, error: String(err) });
        }
      }
    });
  }

  function norm(str) {
    return String(str || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  function iconSvg(name, cls = "di", size = 16) {
    return `<svg class="${cls}" width="${size}" height="${size}" aria-hidden="true" focusable="false"><use href="#di-${name}"></use></svg>`;
  }

  // ---- Toast Manager ----
  function createToast(host) {
    let timer = 0;
    let hideTimer = 0;
    let pill = null;

    function clearTimers() {
      if (timer) { clearTimeout(timer); timer = 0; }
      if (hideTimer) { clearTimeout(hideTimer); hideTimer = 0; }
    }

    function show(message, kind = "info", duration = 2200) {
      if (!host || !message) return;
      clearTimers();
      if (!pill) {
        pill = document.createElement("div");
        pill.className = "toast-pill";
        pill.setAttribute("role", "status");
        pill.setAttribute("aria-live", "polite");
        host.replaceChildren(pill);
      }
      pill.dataset.kind = kind;
      pill.textContent = message;
      requestAnimationFrame(() => {
        if (pill) pill.dataset.visible = "true";
      });
      timer = setTimeout(() => {
        if (pill) pill.dataset.visible = "false";
        hideTimer = setTimeout(() => {
          if (pill && pill.dataset.visible !== "true") {
            pill.remove();
            pill = null;
          }
        }, 240);
      }, duration);
    }

    function destroy() {
      clearTimers();
      if (pill) { pill.remove(); pill = null; }
    }

    const unreg = registerCleanup(destroy);
    return { show, destroy: () => { unreg(); destroy(); } };
  }

  // ---- Spring Dropdown (Galeria de componentes.html physics + zero idle CPU + zero leaks) ----
  function createSpringDropdown(host, config) {
    const label = config.label || "Select";
    const align = config.align || "start";
    const onChange = config.onChange || (() => {});
    const listId = (host.id || ("sd-" + Math.random().toString(36).slice(2, 7))) + "-list";

    host.classList.add("spring-dropdown");
    host.dataset.align = align;
    host.innerHTML =
      `<button type="button" class="spring-trigger" role="combobox" aria-expanded="false" aria-haspopup="listbox" aria-controls="${listId}">` +
      `<span class="spring-val-wrap"><span class="spring-slot" data-slot="0"></span><span class="spring-slot" data-slot="1"></span></span>` +
      iconSvg("chevron-down", "di spring-chevron", 15) +
      `</button>` +
      `<div class="spring-panel" aria-hidden="true"><div class="spring-scroll">` +
      `<div class="spring-options" id="${listId}" role="listbox" aria-label="${label.replace(/"/g, "&quot;")}">` +
      `<span class="spring-highlight" aria-hidden="true"></span>` +
      `</div></div></div>`;

    const trigger = host.querySelector(".spring-trigger");
    const slots = [host.querySelector('[data-slot="0"]'), host.querySelector('[data-slot="1"]')];
    const caret = host.querySelector(".spring-chevron");
    const panel = host.querySelector(".spring-panel");
    const scroller = host.querySelector(".spring-scroll");
    const list = host.querySelector(".spring-options");
    const highlight = host.querySelector(".spring-highlight");

    const ac = new AbortController();
    const { signal } = ac;

    const spring = (x, k, c) => ({ x, goal: x, v: 0, k, c });
    const height = spring(0, 300, 23);
    const opacity = spring(0, 400, 34);
    const rotation = spring(0, 300, 18);
    const press = spring(1, 520, 20);
    const roll = spring(1, 340, 26);
    const top = spring(5, 620, 36);
    const bottom = spring(39, 620, 36);

    let rows = [];
    let active = 0;
    let selected = 0;
    let frontSlot = 0;
    let opened = false;
    let frameId = 0;
    let previousTime = 0;
    let openedAt = 0;
    let query = "";
    let typedAt = 0;

    function fillSlot(slotEl, opt) {
      slotEl.replaceChildren();
      if (!opt) return;
      if (opt.color) {
        const dot = document.createElement("span");
        dot.className = "spring-dot";
        dot.style.setProperty("--dot-color", opt.color);
        slotEl.append(dot);
      }
      if (opt.badge != null && opt.badge !== "") {
        const badge = document.createElement("span");
        badge.className = "spring-badge";
        badge.textContent = String(opt.badge);
        slotEl.append(badge);
      }
      const text = document.createElement("span");
      text.className = "spring-slot-label";
      text.textContent = opt.label;
      slotEl.append(text);
    }

    function lead(edge, leading) {
      edge.k = leading ? 620 : 200;
      edge.c = leading ? 36 : 20;
    }

    function paint(now) {
      const dt = Math.min(previousTime ? (now - previousTime) / 1000 : 1 / 60, 1 / 30) / 4;
      previousTime = now;
      let unsettled = false;
      const instant = reducedMotion.matches;

      function advance(s) {
        if (!instant) {
          for (let step = 0; step < 4; step++) {
            s.v += (s.k * (s.goal - s.x) - s.c * s.v) * dt;
            s.x += s.v * dt;
          }
        }
        if (instant || (Math.abs(s.x - s.goal) < 0.015 && Math.abs(s.v) < 0.05)) {
          s.x = s.goal;
          s.v = 0;
        } else {
          unsettled = true;
        }
      }

      advance(height);
      advance(opacity);
      advance(rotation);
      advance(press);
      advance(roll);
      advance(top);
      advance(bottom);

      trigger.style.transform = Math.abs(press.x - 1) > 0.0005 ? `scale(${press.x.toFixed(4)})` : "";
      const clampedO = Math.max(0, Math.min(1, opacity.x));
      panel.style.height = Math.max(0, height.x).toFixed(2) + "px";
      panel.style.opacity = clampedO.toFixed(3);
      panel.style.transform = `scaleX(${(0.93 + 0.07 * clampedO).toFixed(4)})`;
      panel.style.visibility = opened || height.x > 0.5 ? "visible" : "hidden";
      caret.style.transform = `rotate(${(180 * rotation.x).toFixed(2)}deg)`;

      const hlTop = Math.min(top.x, bottom.x - 14);
      highlight.style.transform = `translateY(${hlTop.toFixed(2)}px)`;
      highlight.style.height = Math.max(14, bottom.x - hlTop).toFixed(2) + "px";
      highlight.style.opacity = (rows.length ? clampedO : 0).toFixed(3);

      const a = slots[frontSlot];
      const b = slots[frontSlot ^ 1];
      const r = Math.max(0, Math.min(1, roll.x));
      a.style.opacity = r.toFixed(3);
      a.style.transform = `translateY(${((1 - r) * 14).toFixed(2)}px)`;
      b.style.opacity = (1 - r).toFixed(3);
      b.style.transform = `translateY(${(-r * 14).toFixed(2)}px)`;

      for (let i = 0; i < rows.length; i++) {
        const entry = rows[i];
        const waiting = opened && !instant && now - openedAt < 32 + Math.min(i, 7) * 32;
        entry.motion.goal = opened && !waiting ? 1 : 0;
        advance(entry.motion);
        if (waiting) unsettled = true;
        const m = Math.max(0, Math.min(1, entry.motion.x));
        entry.row.style.opacity = m.toFixed(3);
        entry.row.style.transform = `translateY(${((m - 1) * 9).toFixed(2)}px)`;
      }

      if (unsettled) {
        frameId = requestAnimationFrame(paint);
      } else {
        frameId = 0;
        previousTime = 0;
      }
    }

    function animate() {
      if (frameId) cancelAnimationFrame(frameId);
      frameId = 0;
      if (reducedMotion.matches) {
        paint(performance.now());
      } else {
        frameId = requestAnimationFrame(paint);
      }
    }

    function stopLoop() {
      if (frameId) {
        cancelAnimationFrame(frameId);
        frameId = 0;
      }
      previousTime = 0;
    }

    function highlightRow(index, snap = false, scroll = false) {
      if (index < 0 || index >= rows.length) return;
      lead(top, index < active);
      lead(bottom, index > active);
      const row = rows[index].row;
      top.goal = row.offsetTop;
      bottom.goal = top.goal + row.offsetHeight;
      if (snap) {
        top.x = top.goal;
        bottom.x = bottom.goal;
        top.v = bottom.v = 0;
      }
      active = index;
      trigger.setAttribute("aria-activedescendant", row.id);
      if (scroll) {
        if (top.goal < scroller.scrollTop) scroller.scrollTop = Math.max(0, top.goal - 5);
        else if (bottom.goal > scroller.scrollTop + scroller.clientHeight) {
          scroller.scrollTop = bottom.goal - scroller.clientHeight + 5;
        }
      }
      animate();
    }

    function updatePlacement() {
      const rect = trigger.getBoundingClientRect();
      const needed = Math.min(scroller.scrollHeight + 4, 284);
      const spaceBelow = window.innerHeight - rect.bottom - 12;
      const spaceAbove = rect.top - 12;
      host.dataset.placement = (spaceBelow < needed && spaceAbove > spaceBelow) ? "top" : "bottom";
    }

    function setOpen(next) {
      if (next === opened) return;
      if (next && rows.length === 0) return;
      opened = next;
      if (opened) updatePlacement();
      host.toggleAttribute("data-open", opened);
      trigger.setAttribute("aria-expanded", String(opened));
      panel.setAttribute("aria-hidden", String(!opened));
      panel.style.pointerEvents = opened ? "auto" : "none";
      height.goal = opened ? Math.min(scroller.scrollHeight, 280) + 2 : 0;
      opacity.goal = rotation.goal = opened ? 1 : 0;
      if (opened) {
        openedAt = performance.now();
        highlightRow(selected, true, true);
      } else {
        trigger.removeAttribute("aria-activedescendant");
      }
      animate();
    }

    function setValue(value, shouldRoll = false) {
      const index = rows.findIndex((r) => r.opt.value === value);
      if (index < 0) return;
      const changed = index !== selected;
      selected = index;
      const opt = rows[index].opt;
      if (shouldRoll && changed && !reducedMotion.matches) {
        frontSlot ^= 1;
        fillSlot(slots[frontSlot], opt);
        roll.x = 0;
        roll.v = 0;
        roll.goal = 1;
        animate();
      } else {
        fillSlot(slots[frontSlot], opt);
        slots[frontSlot ^ 1].replaceChildren();
        roll.x = roll.goal = 1;
        roll.v = 0;
        slots[frontSlot].style.opacity = "1";
        slots[frontSlot].style.transform = "";
        slots[frontSlot ^ 1].style.opacity = "0";
      }
      trigger.setAttribute("aria-label", `${label}, ${opt.label}`);
      for (let i = 0; i < rows.length; i++) {
        rows[i].row.setAttribute("aria-selected", String(i === selected));
      }
    }

    function choose(index) {
      if (index < 0 || index >= rows.length) return;
      const val = rows[index].opt.value;
      press.x = 0.965;
      setValue(val, true);
      setOpen(false);
      onChange(val, rows[index].opt);
    }

    function setOptions(options, initialValue) {
      setOpen(false);
      // Remove existing option nodes while keeping highlight
      for (const r of rows) r.row.remove();
      rows = (options || []).map((opt, index) => {
        const row = document.createElement("div");
        row.className = "spring-option";
        row.id = `${listId}-${index}`;
        row.dataset.index = String(index);
        row.setAttribute("role", "option");
        row.setAttribute("aria-selected", "false");

        const main = document.createElement("span");
        main.className = "spring-option-main";
        if (opt.color) {
          const dot = document.createElement("span");
          dot.className = "spring-dot";
          dot.style.setProperty("--dot-color", opt.color);
          main.append(dot);
        }
        if (opt.badge != null && opt.badge !== "") {
          const badge = document.createElement("span");
          badge.className = "spring-badge";
          badge.textContent = String(opt.badge);
          main.append(badge);
        }
        const caption = document.createElement("span");
        caption.className = "spring-option-label";
        caption.textContent = opt.label;
        main.append(caption);
        if (opt.sub) {
          const sub = document.createElement("span");
          sub.className = "spring-option-sub";
          sub.textContent = opt.sub;
          main.append(sub);
        }
        row.append(main);
        row.insertAdjacentHTML("beforeend", iconSvg("check-tick-single", "di spring-tick", 15));
        list.append(row);
        return { row, opt, motion: spring(0, 320, 24) };
      });
      trigger.disabled = rows.length === 0;
      if (rows.length > 0) {
        const target = initialValue !== undefined ? initialValue : rows[0].opt.value;
        const found = rows.some((r) => r.opt.value === target);
        selected = -1;
        setValue(found ? target : rows[0].opt.value, false);
      } else {
        slots[0].replaceChildren();
        slots[1].replaceChildren();
        const empty = document.createElement("span");
        empty.className = "spring-slot-label";
        empty.textContent = config.emptyLabel || "No items";
        slots[0].append(empty);
      }
    }

    // Event delegation on list (zero per-row listeners!)
    list.addEventListener("pointermove", (e) => {
      if (!opened || e.pointerType === "touch") return;
      const row = e.target.closest(".spring-option");
      if (!row) return;
      const idx = Number(row.dataset.index);
      if (!Number.isNaN(idx) && idx !== active) highlightRow(idx);
    }, { signal });

    list.addEventListener("mousedown", (e) => {
      if (e.target.closest(".spring-option")) e.preventDefault();
    }, { signal });

    list.addEventListener("click", (e) => {
      if (!opened) return;
      const row = e.target.closest(".spring-option");
      if (!row) return;
      const idx = Number(row.dataset.index);
      if (!Number.isNaN(idx)) choose(idx);
    }, { signal });

    trigger.addEventListener("click", () => {
      trigger.focus({ preventScroll: true });
      press.x = 0.97;
      setOpen(!opened);
    }, { signal });

    trigger.addEventListener("keydown", (e) => {
      const { key } = e;
      if (key === "Escape" && opened) {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
      } else if (key === "Tab") {
        setOpen(false);
      } else if (key === "ArrowDown" || key === "ArrowUp" || key === "Home" || key === "End") {
        e.preventDefault();
        e.stopPropagation();
        if (!opened) {
          setOpen(true);
          if (key === "ArrowDown" || key === "ArrowUp") return;
        }
        const next = key === "Home" ? 0
          : key === "End" ? rows.length - 1
          : Math.max(0, Math.min(rows.length - 1, active + (key === "ArrowDown" ? 1 : -1)));
        highlightRow(next, false, true);
      } else if ((key === "Enter" || key === " ") && opened) {
        e.preventDefault();
        e.stopPropagation();
        choose(active);
      } else if (key.length === 1 && key !== " " && !e.ctrlKey && !e.altKey && !e.metaKey && opened) {
        e.preventDefault();
        const now = performance.now();
        query = now - typedAt < 650 ? query + key : key;
        typedAt = now;
        const idx = rows.findIndex((r) => norm(r.opt.label).startsWith(norm(query)));
        if (idx >= 0) highlightRow(idx, false, true);
      }
    }, { signal });

    document.addEventListener("pointerdown", (e) => {
      if (opened && !host.contains(e.target)) setOpen(false);
    }, { signal });

    window.addEventListener("blur", () => {
      if (opened) setOpen(false);
    }, { signal });

    function destroy() {
      stopLoop();
      ac.abort();
      rows = [];
    }

    const unregCleanup = registerCleanup(destroy);
    const unregPause = registerPause(() => {
      setOpen(false);
      stopLoop();
    });

    setOptions(config.options || [], config.value);

    return {
      setValue,
      setOptions,
      close: () => setOpen(false),
      isOpen: () => opened,
      get value() { return rows[selected] ? rows[selected].opt.value : null; },
      destroy: () => { unregCleanup(); unregPause(); destroy(); },
    };
  }

  // ---- Tab Pill (two-edge stretchy spring indicator from Galeria de componentes.html) ----
  function createTabPill(nav, onSelect) {
    const indicator = nav.querySelector(".tab-pill-indicator");
    const buttons = Array.from(nav.querySelectorAll('[role="tab"]'));
    const ac = new AbortController();
    const { signal } = ac;

    const spring = (x) => ({ x, goal: x, v: 0, k: 620, c: 36 });
    const left = spring(4);
    const right = spring(64);
    let current = Math.max(0, buttons.findIndex((b) => b.getAttribute("aria-selected") === "true"));
    let frameId = 0;
    let previousTime = 0;

    function paint(now) {
      const dt = Math.min(previousTime ? (now - previousTime) / 1000 : 1 / 60, 1 / 30) / 4;
      previousTime = now;
      let unsettled = false;
      const instant = reducedMotion.matches;

      for (const s of [left, right]) {
        if (!instant) {
          for (let step = 0; step < 4; step++) {
            s.v += (s.k * (s.goal - s.x) - s.c * s.v) * dt;
            s.x += s.v * dt;
          }
        }
        if (instant || (Math.abs(s.x - s.goal) < 0.05 && Math.abs(s.v) < 0.2)) {
          s.x = s.goal;
          s.v = 0;
        } else {
          unsettled = true;
        }
      }
      const l = Math.min(left.x, right.x - 16);
      const w = Math.max(16, right.x - l);
      indicator.style.transform = `translateX(${l.toFixed(2)}px)`;
      indicator.style.width = w.toFixed(2) + "px";

      if (unsettled) {
        frameId = requestAnimationFrame(paint);
      } else {
        frameId = 0;
        previousTime = 0;
      }
    }

    function moveTo(index, snap = false) {
      const btn = buttons[index];
      if (!btn) return;
      const goingRight = index > current;
      left.k = goingRight ? 210 : 620;
      left.c = goingRight ? 21 : 36;
      right.k = goingRight ? 620 : 210;
      right.c = goingRight ? 36 : 21;

      left.goal = btn.offsetLeft;
      right.goal = btn.offsetLeft + btn.offsetWidth;
      if (snap || reducedMotion.matches) {
        left.x = left.goal;
        right.x = right.goal;
        left.v = right.v = 0;
      }
      current = index;
      buttons.forEach((b, i) => {
        b.setAttribute("aria-selected", String(i === index));
        b.tabIndex = i === index ? 0 : -1;
      });
      if (frameId) cancelAnimationFrame(frameId);
      if (snap || reducedMotion.matches) {
        paint(performance.now());
      } else {
        frameId = requestAnimationFrame(paint);
      }
    }

    nav.addEventListener("click", (e) => {
      const btn = e.target.closest('[role="tab"]');
      if (!btn) return;
      const idx = buttons.indexOf(btn);
      if (idx >= 0 && idx !== current) {
        moveTo(idx, false);
        onSelect(btn.dataset.tab, idx);
      }
    }, { signal });

    nav.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      e.preventDefault();
      const next = (current + (e.key === "ArrowRight" ? 1 : -1) + buttons.length) % buttons.length;
      moveTo(next, false);
      buttons[next].focus();
      onSelect(buttons[next].dataset.tab, next);
    }, { signal });

    window.addEventListener("resize", () => moveTo(current, true), { signal });
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => moveTo(current, true));
    }
    requestAnimationFrame(() => moveTo(current, true));

    function destroy() {
      if (frameId) { cancelAnimationFrame(frameId); frameId = 0; }
      ac.abort();
    }

    const unreg = registerCleanup(destroy);
    return {
      select: (tabId, snap = false) => {
        const idx = buttons.findIndex((b) => b.dataset.tab === tabId);
        if (idx >= 0) moveTo(idx, snap);
      },
      measure: () => moveTo(current, true),
      destroy: () => { unreg(); destroy(); },
    };
  }

  return {
    applyAppearance,
    callPy,
    iconSvg,
    createToast,
    createSpringDropdown,
    createTabPill,
    registerCleanup,
    registerPause,
    cleanup,
    pause,
  };
})();
"""


def build_head(extra_css: str = "") -> str:
    """Build the <head> fragment with color-scheme meta, Allo Variable, and shared CSS."""
    return (
        '<meta name="color-scheme" content="light dark">'
        f"<style>{build_font_css()}{BASE_CSS}{extra_css}</style>"
    )


def build_bootstrap_script(initial_state: Dict[str, Any], appearance: Dict[str, Any]) -> str:
    """Inline initial state & immediate theme application before first paint."""
    state_json = json.dumps(initial_state, ensure_ascii=False).replace("</", "<\\/")
    app_json = json.dumps(appearance, ensure_ascii=False).replace("</", "<\\/")
    return (
        "<script>"
        f"window.__PAPER_INITIAL_STATE__={state_json};"
        f"window.__PAPER_INITIAL_APPEARANCE__={app_json};"
        "(()=>{const a=window.__PAPER_INITIAL_APPEARANCE__;"
        "const r=document.documentElement;"
        "r.dataset.theme=a.theme==='dark'?'dark':'light';"
        "r.style.setProperty('--accent',a.accent);"
        "r.style.setProperty('--accent-ink',a.accentInk||a.accent);"
        "r.style.setProperty('--accent-fg',a.accentFg);"
        "r.style.setProperty('--accent-soft',a.accentSoft);"
        "r.style.setProperty('--accent-border',a.accentBorder);"
        "r.style.setProperty('--radius-window',(a.radius||16)+'px');"
        "})();"
        "</script>"
        f"<script>{SHARED_JS}</script>"
    )


def build_sprite_and_head(icon_names: Iterable[str], extra_css: str = "") -> tuple[str, str]:
    return build_head(extra_css), icons.build_svg_sprite(icon_names)
