"""Paper (by Peace) — Instant, lightweight cheat sheets for Anki & Onigiri.

Wiring only:
  - Registers local web exports for offline Allo Variable font & user sheets.
  - Binds a live-updatable reviewer hotkey (zero Anki restart required).
  - Integrates with Onigiri's menu, sidebar, and theme system when installed.
  - Cleans up all WebViews, shortcuts, and menus on profile close (zero leaks).
"""

from __future__ import annotations

import weakref
from typing import Any, Dict, Tuple

from aqt import gui_hooks, mw
from aqt.qt import QKeySequence, QShortcut, Qt, QTimer

from . import deck_widget, onigiri_bridge, settings, store, viewer

_initialized = False
_shortcut_refs: list[weakref.ref[QShortcut]] = []


def _prune_and_rebind_shortcuts(hotkey: str) -> None:
    """Update live reviewer QShortcuts immediately when the hotkey changes."""
    alive: list[weakref.ref[QShortcut]] = []
    seq = QKeySequence(hotkey)
    for ref in _shortcut_refs:
        sc = ref()
        if sc is None:
            continue
        try:
            sc.setKey(seq)
            alive.append(ref)
        except RuntimeError:
            pass
    _shortcut_refs[:] = alive


def _refresh_deck_browser() -> None:
    try:
        if getattr(mw, "state", None) == "deckBrowser" and getattr(mw, "deckBrowser", None):
            mw.deckBrowser.refresh()
    except Exception:
        pass


def _on_config_changed(cfg: Dict[str, Any]) -> None:
    _prune_and_rebind_shortcuts(str(cfg.get("hotkey") or "W"))
    onigiri_bridge.register_sidebar_entry(bool(cfg.get("show_onigiri_sidebar", True)))
    _refresh_deck_browser()


def _add_reviewer_shortcut(reviewer) -> None:
    web = getattr(reviewer, "web", None)
    if web is None:
        return

    # Replace any previous shortcut on this reviewer webview cleanly
    old = getattr(reviewer, "_paper_shortcut", None)
    if old is not None:
        try:
            old.setEnabled(False)
            old.deleteLater()
        except RuntimeError:
            pass

    hotkey = store.load_config().get("hotkey", "W")
    sc = QShortcut(QKeySequence(str(hotkey)), web)
    ctx_enum = getattr(Qt, "ShortcutContext", Qt)
    sc.setContext(ctx_enum.WidgetWithChildrenShortcut)
    sc.activated.connect(viewer.toggle_viewer)
    reviewer._paper_shortcut = sc
    _shortcut_refs.append(weakref.ref(sc))


def _setup_integrations(*_args) -> None:
    try:
        cfg = store.load_config()
        hook_id = f"{deck_widget.on_deck_browser_will_render_content.__module__}.{deck_widget.on_deck_browser_will_render_content.__name__}"
        onigiri_bridge.register_bento_bridge(
            open_viewer_cb=viewer.open_viewer,
            open_settings_cb=settings.open_settings_dialog,
            hook_id=hook_id,
        )
        onigiri_bridge.register_menus(
            open_viewer_cb=viewer.open_viewer,
            open_settings_cb=settings.open_settings_dialog,
        )
        onigiri_bridge.register_sidebar_entry(bool(cfg.get("show_onigiri_sidebar", True)))
    except Exception as exc:
        print(f"[Paper] Integration setup warning: {exc}")


def _on_main_window_did_init(*_args) -> None:
    _setup_integrations()
    QTimer.singleShot(0, _setup_integrations)


def _on_js_message(handled: Tuple[bool, Any], message: str, _context: Any) -> Tuple[bool, Any]:
    if message == onigiri_bridge.SIDEBAR_COMMAND:
        viewer.open_viewer()
        return (True, None)
    if message == "paper_open_settings":
        settings.open_settings_dialog()
        return (True, None)
    if isinstance(message, str) and message.startswith("paper_open_sheet:"):
        try:
            idx = int(message.split(":", 1)[1])
        except ValueError:
            idx = 0
        viewer.open_viewer(select_index=idx)
        return (True, None)
    return handled


def _on_profile_will_close(*_args) -> None:
    viewer.close_viewer()
    settings.close_settings_dialog()
    _shortcut_refs.clear()
    try:
        onigiri_bridge.unregister_menus()
    except Exception:
        pass


def init() -> None:
    global _initialized
    if _initialized:
        return
    _initialized = True

    mw.addonManager.setWebExports(__name__, r".*")
    mw.addonManager.setConfigAction(__name__, settings.open_settings_dialog)

    viewer.set_open_settings_callback(settings.open_settings_dialog)
    settings.set_on_config_changed_callback(_on_config_changed)

    gui_hooks.deck_browser_will_render_content.append(
        deck_widget.on_deck_browser_will_render_content
    )
    gui_hooks.reviewer_did_init.append(_add_reviewer_shortcut)
    gui_hooks.main_window_did_init.append(_on_main_window_did_init)
    gui_hooks.profile_did_open.append(_setup_integrations)
    gui_hooks.profile_will_close.append(_on_profile_will_close)
    gui_hooks.webview_did_receive_js_message.append(_on_js_message)

    _setup_integrations()


init()
