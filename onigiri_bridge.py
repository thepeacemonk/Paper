"""Resilient integration bridge between Paper and Onigiri (1011095603).

Paper works smoothly as a standalone add-on, and automatically upgrades its
integration when Onigiri is installed:
  - Mounts a clean ``Paper`` submenu inside Onigiri's top-level menu.
  - Registers an optional Onigiri Sidebar entry (with a Paper dooicon mask).
  - Syncs theme mode (light/dark), accent color, and corner radius from Onigiri.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from typing import Callable, Dict, Optional, Tuple

from aqt import mw
from aqt.qt import QAction, QMenu

from . import icons, store

ONIGIRI_ADDON_ID = "1011095603"
PAPER_BRIDGE_ID = "1803057887"
ONIGIRI_MENU_OBJECT = "onigiriMenu"
SUBMENU_MARKER = "paper:submenu"
TOOLS_MENU_MARKER = "paper:tools_menu"
SIDEBAR_ENTRY_ID = "paper.open_sheets"
SIDEBAR_COMMAND = "paper_open_sheets"


def _hex_ok(value: object) -> str:
    s = str(value or "").strip()
    if not s:
        return ""
    if not s.startswith("#"):
        s = "#" + s
    if len(s) == 4:
        s = "#" + "".join(ch * 2 for ch in s[1:])
    if len(s) != 7:
        return ""
    try:
        int(s[1:], 16)
    except ValueError:
        return ""
    return s.lower()


def _rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _luminance(hex_color: str) -> float:
    r, g, b = _rgb(hex_color)
    return (r * 299 + g * 587 + b * 114) / 1000.0 / 255.0


def _rgba(hex_color: str, alpha: float) -> str:
    r, g, b = _rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha:.3f})"


def _manifest_version(addon_id: str) -> str:
    if mw is None or getattr(mw, "addonManager", None) is None:
        return ""
    path = os.path.join(mw.addonManager.addonsFolder(), addon_id, "manifest.json")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return str(json.load(handle).get("version") or "")
    except Exception:
        return ""


def get_onigiri_info() -> Optional[dict]:
    """Return Onigiri metadata/API dict if installed, otherwise None."""
    if mw is None:
        return None
    api = getattr(mw, "onigiri_api", None)
    if isinstance(api, dict) and api.get("id") == ONIGIRI_ADDON_ID:
        return api
    for module_name, module in list(sys.modules.items()):
        if module_name == ONIGIRI_ADDON_ID or module_name.startswith(f"{ONIGIRI_ADDON_ID}."):
            module_api = getattr(module, "ONIGIRI_API", None)
            if isinstance(module_api, dict):
                return module_api
            return {
                "id": ONIGIRI_ADDON_ID,
                "version": _manifest_version(ONIGIRI_ADDON_ID),
                "status": "module-loaded",
            }
    try:
        if mw.addonManager.addonName(ONIGIRI_ADDON_ID):
            return {
                "id": ONIGIRI_ADDON_ID,
                "version": _manifest_version(ONIGIRI_ADDON_ID),
                "status": "installed",
            }
    except Exception:
        pass
    return None


def is_onigiri_detected() -> bool:
    return get_onigiri_info() is not None


def _onigiri_config() -> Optional[dict]:
    if not is_onigiri_detected():
        return None
    try:
        cfg_mod = importlib.import_module(f"{ONIGIRI_ADDON_ID}.core.config")
        if hasattr(cfg_mod, "get_config_readonly"):
            data = cfg_mod.get_config_readonly()
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    try:
        data = mw.addonManager.getConfig(ONIGIRI_ADDON_ID)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return None


def _anki_is_dark() -> bool:
    try:
        from aqt.theme import theme_manager

        return bool(theme_manager.night_mode)
    except Exception:
        try:
            return mw.app.palette().window().color().lightness() < 128
        except Exception:
            return False


def _onigiri_is_dark() -> bool:
    try:
        cfg_mod = importlib.import_module(f"{ONIGIRI_ADDON_ID}.core.config")
        if hasattr(cfg_mod, "effective_night_mode"):
            return bool(cfg_mod.effective_night_mode())
    except Exception:
        pass
    own = _onigiri_config()
    if isinstance(own, dict):
        mode = str(own.get("onigiriThemeMode", "system")).lower()
        if mode in ("dark", "night", "night_mode"):
            return True
        if mode in ("light", "day", "day_mode"):
            return False
    return _anki_is_dark()


def onigiri_accent(is_dark: bool) -> Optional[str]:
    own = _onigiri_config()
    if not isinstance(own, dict):
        return None
    colors = own.get("colors")
    if not isinstance(colors, dict):
        return None
    bucket = colors.get("dark" if is_dark else "light")
    if not isinstance(bucket, dict):
        return None
    return _hex_ok(bucket.get("--accent-color")) or None


def onigiri_radius(default: int = 16) -> int:
    info = get_onigiri_info()
    getter = info.get("get_widget_radius") if isinstance(info, dict) else None
    if callable(getter):
        try:
            return max(8, min(28, int(getter(default))))
        except Exception:
            pass
    return default


def onigiri_widget_effect(theme: str) -> Optional[dict]:
    """Read Onigiri's shared Bento widget chrome (background, blur, border, radius)."""
    info = get_onigiri_info()
    getter = info.get("get_widget_effect") if isinstance(info, dict) else None
    if not callable(getter):
        return None
    try:
        effect = getter(theme)
    except Exception:
        return None
    if not isinstance(effect, dict) or not effect.get("background"):
        return None
    return effect


def resolve_appearance(cfg: Optional[Dict] = None) -> Dict[str, object]:
    """Compute effective theme, accent tokens, radius, and Onigiri status."""
    conf = cfg if cfg is not None else store.load_config()
    info = get_onigiri_info()
    detected = info is not None
    version = str(info.get("version") or "") if isinstance(info, dict) else ""

    theme_mode = str(conf.get("theme_mode") or "onigiri")
    if theme_mode == "light":
        is_dark = False
    elif theme_mode == "dark":
        is_dark = True
    elif theme_mode == "onigiri" and detected:
        is_dark = _onigiri_is_dark()
    else:
        is_dark = _anki_is_dark()

    preset_key = str(conf.get("accent_preset") or "paper")
    preset = store.ACCENT_PRESETS.get(preset_key, store.ACCENT_PRESETS["paper"])

    synced_accent = False
    accent = preset["dark" if is_dark else "light"]
    if preset_key == "onigiri" and detected:
        oni_color = onigiri_accent(is_dark)
        if oni_color:
            accent = oni_color
            synced_accent = True

    accent_fg = "#26101D" if accent.lower() == "#ff8aba" else ("#161618" if _luminance(accent) > 0.62 else "#ffffff")
    if synced_accent:
        accent_ink = accent
    else:
        accent_ink = preset.get("ink_dark" if is_dark else "ink_light") or accent
    radius = onigiri_radius(16) if detected else 16

    return {
        "theme": "dark" if is_dark else "light",
        "isDark": is_dark,
        "accent": accent,
        "accentInk": accent_ink,
        "accentFg": accent_fg,
        "accentSoft": _rgba(accent, 0.18 if is_dark else 0.16),
        "accentBorder": _rgba(accent, 0.38 if is_dark else 0.42),
        "radius": radius,
        "onigiriDetected": detected,
        "onigiriVersion": version,
        "syncedWithOnigiri": detected and (theme_mode == "onigiri" or synced_accent),
    }


def open_onigiri_settings() -> bool:
    info = get_onigiri_info()
    opener = info.get("open_settings") if isinstance(info, dict) else None
    if callable(opener):
        try:
            opener(0)
            return True
        except Exception:
            pass
    try:
        bento = importlib.import_module(f"{ONIGIRI_ADDON_ID}.api.bento")
        bento.open_settings(0)
        return True
    except Exception:
        return False


def _remove_tools_menu() -> None:
    tools = getattr(getattr(mw, "form", None), "menuTools", None)
    if tools is None:
        return
    for action in list(tools.actions()):
        submenu = action.menu()
        if (submenu and submenu.property("paper_marker") == TOOLS_MENU_MARKER) or (
            action.property("paper_marker") == TOOLS_MENU_MARKER
        ):
            tools.removeAction(action)


def _mount_tools_menu(open_viewer_cb: Callable, open_settings_cb: Callable) -> None:
    tools = getattr(getattr(mw, "form", None), "menuTools", None)
    if tools is None:
        return
    _remove_tools_menu()
    menu = QMenu("Paper", mw)
    menu.setProperty("paper_marker", TOOLS_MENU_MARKER)

    act_open = QAction("Open Cheat Sheets", mw)
    act_open.triggered.connect(lambda _checked=False: open_viewer_cb())
    menu.addAction(act_open)

    act_settings = QAction("Paper Settings", mw)
    act_settings.triggered.connect(lambda _checked=False: open_settings_cb())
    menu.addAction(act_settings)

    action = tools.addMenu(menu)
    action.setProperty("paper_marker", TOOLS_MENU_MARKER)


def register_menus(open_viewer_cb: Callable, open_settings_cb: Callable) -> None:
    """Attach Paper inside Onigiri's menu when present, else under Tools."""
    info = get_onigiri_info()
    mounted_in_onigiri = False

    if isinstance(info, dict):
        registrar = info.get("register_menu_submenu")
        if callable(registrar):
            try:
                submenu = registrar(
                    "Paper",
                    [
                        ("Open Cheat Sheets", open_viewer_cb),
                        ("Paper Settings", open_settings_cb),
                    ],
                    marker=SUBMENU_MARKER,
                    before_settings=True,
                )
                mounted_in_onigiri = submenu is not None
            except Exception:
                mounted_in_onigiri = False

    if mounted_in_onigiri:
        _remove_tools_menu()
    else:
        _mount_tools_menu(open_viewer_cb, open_settings_cb)


def register_sidebar_entry(enabled: bool = True) -> None:
    """Expose Paper as a pinnable action in Onigiri's sidebar when enabled."""
    if not enabled or not is_onigiri_detected():
        return
    try:
        sidebar_mod = importlib.import_module(f"{ONIGIRI_ADDON_ID}.api.sidebar")
        if hasattr(sidebar_mod, "register_sidebar_action"):
            sidebar_mod.register_sidebar_action(
                entry_id=SIDEBAR_ENTRY_ID,
                label="Paper",
                command=SIDEBAR_COMMAND,
                icon_svg=icons.PAPER_SIDEBAR_SVG,
            )
    except Exception:
        pass


def register_bento_bridge(
    open_viewer_cb: Callable,
    open_settings_cb: Callable,
    hook_id: str = "",
) -> dict:
    """Publish Paper in ``mw.bento_widgets`` so Onigiri's Bridges page and
    Organize Widget Grid recognize Paper with its logo, accent, and actions."""
    if not hasattr(mw, "bento_widgets") or not isinstance(mw.bento_widgets, dict):
        mw.bento_widgets = {}
    pkg = store._addon_package_name()
    entry = {
        "id": PAPER_BRIDGE_ID,
        "addon_id": pkg,
        "pkg": pkg,
        "name": "Paper",
        "kind": "widget",
        "provider": "Paper",
        "color": "#FF8ABA",
        "accent_color": "#FF8ABA",
        "hook_id": hook_id or f"{pkg}.deck_widget.on_deck_browser_will_render_content",
        "settings_callback": open_settings_cb,
        "open_callback": open_viewer_cb,
        "onigiri_detected": is_onigiri_detected(),
    }
    mw.bento_widgets[PAPER_BRIDGE_ID] = entry
    return entry


def unregister_bento_bridge() -> None:
    widgets = getattr(mw, "bento_widgets", None)
    if isinstance(widgets, dict):
        widgets.pop(PAPER_BRIDGE_ID, None)


def unregister_menus() -> None:
    _remove_tools_menu()
    unregister_bento_bridge()
    info = get_onigiri_info()
    if isinstance(info, dict):
        unreg = info.get("unregister_menu_submenu")
        if callable(unreg):
            try:
                unreg(SUBMENU_MARKER)
            except Exception:
                pass
