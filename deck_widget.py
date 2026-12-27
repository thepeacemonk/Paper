"""Deck Browser & Onigiri Bento Grid widget for Paper.

Renders a lightweight, container-query-responsive card that adapts cleanly to
any Onigiri Bento Grid span (1x1, 1x2, 1x3, 1x4, 2x1, 2x2) with zero JS timers
and zero memory leaks. Clicking any sheet opens Paper Viewer straight to it.
"""

from __future__ import annotations

import html as html_lib
from typing import Any, Dict, List

from aqt import mw

from . import icons, onigiri_bridge, store


def _inline_dooicon(name: str, size: int = 14) -> str:
    vb, inner = icons.DOOICONS.get(name, ("0 0 24 24", ""))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="{vb}" fill="none" aria-hidden="true" focusable="false">{inner}</svg>'
    )


def _sizing_css(radius: int) -> str:
    return f"""
    .paper-widget-container {{
      width: 280px;
      height: 200px;
      max-width: 100%;
      margin: 10px auto;
      box-sizing: border-box;
      border-radius: {radius}px;
      overflow: hidden;
    }}
    .paper-widget {{
      width: 100%;
      height: 100%;
      box-sizing: border-box;
      border-radius: inherit;
    }}
    .external-widget-container .paper-widget-container {{
      width: 100% !important;
      height: 100% !important;
      min-width: 0 !important;
      min-height: 0 !important;
      margin: 0 !important;
      display: flex !important;
      border-radius: var(--onigiri-widget-radius, {radius}px) !important;
      overflow: hidden !important;
    }}
    .external-widget-container .paper-widget {{
      width: 100% !important;
      height: 100% !important;
      max-width: none !important;
      max-height: none !important;
      min-width: 0 !important;
      min-height: 0 !important;
      margin: 0 !important;
      flex: 1 1 auto !important;
      border-radius: inherit !important;
    }}
    """


def _resolve_surface(theme: str, default_radius: int) -> Dict[str, Any]:
    effect = onigiri_bridge.onigiri_widget_effect(theme)
    if effect:
        blur = float(effect.get("blur_px") or 0)
        blur_css = (
            f"backdrop-filter: blur({blur}px); -webkit-backdrop-filter: blur({blur}px);"
            if blur > 0
            else ""
        )
        return {
            "background": effect["background"],
            "border": effect.get("border") or (
                "1px solid rgba(255,255,255,.09)" if theme == "dark" else "1px solid rgba(28,27,24,.10)"
            ),
            "blur_css": blur_css,
            "radius": int(effect.get("radius") or default_radius),
        }

    is_dark = theme == "dark"
    return {
        "background": "#1F1F23" if is_dark else "#FFFFFF",
        "border": "1px solid rgba(255,255,255,.10)" if is_dark else "1px solid rgba(28,27,24,.10)",
        "blur_css": "",
        "radius": default_radius,
    }


def render_widget() -> str:
    cfg = store.load_config()
    if not cfg.get("show_deck_widget", True):
        return ""

    appearance = onigiri_bridge.resolve_appearance(cfg)
    theme = str(appearance["theme"])
    is_dark = bool(appearance["isDark"])
    accent = str(appearance["accent"])
    accent_ink = str(appearance.get("accentInk") or accent)
    accent_fg = str(appearance["accentFg"])
    accent_soft = str(appearance["accentSoft"])
    accent_border = str(appearance["accentBorder"])
    surface = _resolve_surface(theme, int(appearance.get("radius") or 16))

    ink = "#F3F2EE" if is_dark else "#1C1B18"
    muted = "#9B9890" if is_dark else "#6B675E"
    tile_bg = "rgba(255,255,255,.06)" if is_dark else "rgba(28,27,24,.045)"
    tile_hover = "rgba(255,255,255,.11)" if is_dark else "rgba(28,27,24,.08)"
    line = "rgba(255,255,255,.09)" if is_dark else "rgba(28,27,24,.09)"

    sheets: List[Dict[str, Any]] = store.build_sheet_payloads(cfg)
    total = len(sheets)
    hotkey = html_lib.escape(str(cfg.get("hotkey") or "W"))
    count_label = "1 sheet" if total == 1 else f"{total} sheets"

    if sheets:
        cards_html_parts: List[str] = []
        for idx, s in enumerate(sheets[:6]):
            slot = "0" if s["slot"] == 10 else str(s["slot"])
            title = html_lib.escape(s["title"])
            url = html_lib.escape(s["url"], quote=True)
            cards_html_parts.append(
                f'<button type="button" class="pw-sheet" onclick="pycmd(\'paper_open_sheet:{idx}\');" '
                f'title="Open {title}">'
                f'<span class="pw-thumb-box">'
                f'<img class="pw-thumb" src="{url}" alt="{title}" loading="lazy" decoding="async">'
                f'<span class="pw-slot">{slot}</span>'
                f'</span>'
                f'<span class="pw-sheet-name">{title}</span>'
                f'</button>'
            )
        body_html = f'<div class="pw-grid" data-count="{min(total, 6)}">{"".join(cards_html_parts)}</div>'
    else:
        body_html = (
            '<div class="pw-empty">'
            '<span class="pw-empty-text">No cheat sheets yet</span>'
            '<button type="button" class="pw-cta" onclick="pycmd(\'paper_open_settings\');">'
            f'{_inline_dooicon("photo-image-plus", 14)}<span>Add Sheets</span>'
            '</button>'
            '</div>'
        )

    gear_svg = _inline_dooicon("settings-01", 14)
    eye_svg = _inline_dooicon("eye-on", 14)

    return f"""
    <style>
    {_sizing_css(surface["radius"])}
    .paper-widget {{
      --pw-accent: {accent};
      --pw-accent-ink: {accent_ink};
      --pw-accent-fg: {accent_fg};
      --pw-accent-soft: {accent_soft};
      --pw-accent-border: {accent_border};
      --pw-ink: {ink};
      --pw-muted: {muted};
      --pw-tile: {tile_bg};
      --pw-tile-hover: {tile_hover};
      --pw-line: {line};
      position: relative;
      display: flex;
      flex-direction: column;
      gap: clamp(6px, 3cqh, 12px);
      padding: clamp(10px, 4.5cqh, 16px) clamp(11px, 3.2cqw, 16px);
      background: {surface["background"]};
      border: {surface["border"]};
      {surface["blur_css"]}
      color: var(--pw-ink);
      font-family: "Allo", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
      font-variation-settings: "ROND" 44;
      container-type: size;
      overflow: hidden;
      text-align: left;
      user-select: none;
    }}
    .pw-head {{
      flex: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-width: 0;
    }}
    .pw-brand {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }}
    .pw-logo {{
      display: inline-flex;
      align-items: center;
      height: clamp(19px, 9cqh, 24px);
      flex: none;
    }}
    .pw-logo svg {{
      height: 100%;
      width: auto;
      display: block;
    }}
    .pw-title {{
      font-size: clamp(13px, 6cqh, 15px);
      font-weight: 660;
      letter-spacing: -0.02em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .pw-count {{
      padding: 2px 7px;
      border-radius: 999px;
      background: var(--pw-accent-soft);
      color: var(--pw-accent-ink);
      font-size: 11px;
      font-weight: 640;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .pw-actions {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      flex: none;
    }}
    .pw-kbd {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 22px;
      height: 22px;
      padding: 0 6px;
      border-radius: 6px;
      background: var(--pw-tile);
      border: 1px solid var(--pw-line);
      color: var(--pw-muted);
      font-size: 11px;
      font-weight: 640;
    }}
    .pw-icon-btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 26px;
      height: 26px;
      padding: 0;
      border: 1px solid transparent;
      border-radius: 8px;
      background: transparent;
      color: var(--pw-muted);
      cursor: pointer;
      transition: background-color 140ms ease, color 140ms ease, transform 140ms ease;
    }}
    .pw-icon-btn:hover {{
      background: var(--pw-tile-hover);
      color: var(--pw-ink);
    }}
    .pw-icon-btn:active {{
      transform: scale(0.94);
    }}
    .pw-grid {{
      flex: 1 1 auto;
      min-height: 0;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(92px, 1fr));
      grid-auto-rows: minmax(0, 1fr);
      gap: 8px;
      overflow: hidden;
    }}
    .pw-sheet {{
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 5px;
      min-width: 0;
      min-height: 0;
      padding: 5px;
      border-radius: 11px;
      border: 1px solid var(--pw-line);
      background: var(--pw-tile);
      color: var(--pw-ink);
      cursor: pointer;
      text-align: left;
      overflow: hidden;
      transition: background-color 150ms ease, border-color 150ms ease, transform 160ms ease;
    }}
    .pw-sheet:hover {{
      background: var(--pw-tile-hover);
      border-color: var(--pw-accent-border);
      transform: translateY(-1px);
    }}
    .pw-sheet:active {{
      transform: scale(0.98);
    }}
    .pw-thumb-box {{
      position: relative;
      flex: 1 1 auto;
      min-height: 36px;
      width: 100%;
      border-radius: 7px;
      overflow: hidden;
      background: rgba(0, 0, 0, 0.08);
      display: block;
    }}
    .pw-thumb {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .pw-slot {{
      position: absolute;
      top: 5px;
      left: 5px;
      min-width: 19px;
      height: 18px;
      padding: 0 5px;
      border-radius: 5px;
      background: rgba(20, 20, 22, 0.78);
      color: #FFFFFF;
      font-size: 10px;
      font-weight: 660;
      font-variant-numeric: tabular-nums;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}
    .pw-sheet-name {{
      flex: none;
      font-size: 11.5px;
      font-weight: 600;
      line-height: 1.2;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      padding: 0 2px;
    }}
    .pw-empty {{
      flex: 1 1 auto;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 9px;
      border-radius: 12px;
      border: 1px dashed var(--pw-line);
      background: var(--pw-tile);
      padding: 12px;
      text-align: center;
    }}
    .pw-empty-text {{
      font-size: 12px;
      color: var(--pw-muted);
      font-weight: 540;
    }}
    .pw-cta {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      height: 30px;
      padding: 0 12px;
      border: 0;
      border-radius: 9px;
      background: var(--pw-accent);
      color: var(--pw-accent-fg);
      font-family: inherit;
      font-size: 12px;
      font-weight: 630;
      cursor: pointer;
      transition: filter 140ms ease, transform 140ms ease;
    }}
    .pw-cta:hover {{
      filter: brightness(1.05);
    }}
    .pw-cta:active {{
      transform: scale(0.96);
    }}

    /* Compact 1x1 / narrow widget adjustments */
    @container (max-width: 240px) {{
      .pw-count, .pw-kbd {{ display: none; }}
      .pw-grid {{ grid-template-columns: 1fr; }}
      .pw-sheet:nth-child(n+2) {{ display: none; }}
    }}
    @container (min-width: 241px) and (max-width: 390px) and (max-height: 230px) {{
      .pw-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .pw-sheet:nth-child(n+3) {{ display: none; }}
    }}
    @container (min-width: 391px) and (max-height: 230px) {{
      .pw-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
      .pw-sheet:nth-child(n+5) {{ display: none; }}
    }}
    @container (min-height: 231px) {{
      .pw-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .pw-sheet:nth-child(n+5) {{ display: none; }}
    }}
    </style>
    <div class="paper-widget-container">
      <div class="paper-widget" role="region" aria-label="Paper cheat sheets">
        <div class="pw-head">
          <div class="pw-brand">
            <span class="pw-logo">{icons.PAPER_LOGO_SVG}</span>
            <span class="pw-title">Paper</span>
            <span class="pw-count">{count_label}</span>
          </div>
          <div class="pw-actions">
            <span class="pw-kbd" title="Reviewer hotkey: {hotkey}">{hotkey}</span>
            <button type="button" class="pw-icon-btn" onclick="pycmd('paper_open_sheets');" title="Open Paper Viewer" aria-label="Open Paper Viewer">{eye_svg}</button>
            <button type="button" class="pw-icon-btn" onclick="pycmd('paper_open_settings');" title="Paper Settings" aria-label="Paper Settings">{gear_svg}</button>
          </div>
        </div>
        {body_html}
      </div>
    </div>
    """


def on_deck_browser_will_render_content(deck_browser, content) -> None:
    try:
        widget_html = render_widget()
        if widget_html:
            content.stats = widget_html + content.stats
    except Exception as exc:
        print(f"[Paper] Deck widget render error: {exc}")


on_deck_browser_will_render_content.bento_color = "#FF8ABA"
