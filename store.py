"""Persistent configuration and cheat-sheet storage for Paper.

Stores user preferences and sheet metadata in ``user_files/paper_config.json``
so Anki add-on updates never wipe user sheets, while still reading legacy
``config.json`` and root-level ``sheet-*.png`` / ``sheet.png`` files cleanly.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import time
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional, Tuple

ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
USER_FILES_DIR = os.path.join(ADDON_DIR, "user_files")
SHEETS_DIR = os.path.join(USER_FILES_DIR, "sheets")
STATE_PATH = os.path.join(USER_FILES_DIR, "paper_config.json")
LEGACY_CONFIG_PATH = os.path.join(ADDON_DIR, "config.json")

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
MAX_DROP_BYTES = 25 * 1024 * 1024  # 25 MB safety cap for webview drag-and-drop

HOTKEY_CHOICES: List[Tuple[str, str]] = [
    ("W", "W"),
    ("X", "X"),
    ("Z", "Z"),
    ("Q", "Q"),
    ("C", "C"),
    ("V", "V"),
    ("P", "P"),
    ("F2", "F2"),
    ("Shift+W", "Shift + W"),
    ("Alt+P", "Alt + P"),
    ("Ctrl+Shift+P", "Ctrl + Shift + P"),
]
ALLOWED_HOTKEYS = {key for key, _ in HOTKEY_CHOICES}

ACCENT_PRESETS: Dict[str, Dict[str, str]] = {
    "paper": {
        "label": "Paper Pink",
        "light": "#FF8ABA",
        "dark": "#FF8ABA",
        "ink_light": "#BC4FAE",
        "ink_dark": "#FF8ABA",
    },
    "orchid": {
        "label": "Paper Orchid",
        "light": "#BC4FAE",
        "dark": "#D46CC7",
        "ink_light": "#A33E96",
        "ink_dark": "#E28AD7",
    },
    "onigiri": {
        "label": "Sync with Onigiri",
        "light": "#FF8ABA",
        "dark": "#FF8ABA",
        "ink_light": "#BC4FAE",
        "ink_dark": "#FF8ABA",
    },
    "indigo": {
        "label": "Washi Indigo",
        "light": "#3664D8",
        "dark": "#6B96FF",
    },
    "matcha": {
        "label": "Matcha Green",
        "light": "#248A5E",
        "dark": "#47C68E",
    },
    "ink": {
        "label": "Sumi Ink",
        "light": "#262626",
        "dark": "#EAE8E3",
    },
}

DEFAULTS: Dict[str, Any] = {
    "hotkey": "W",
    "theme_mode": "onigiri",        # "onigiri" | "anki" | "light" | "dark"
    "accent_preset": "paper",       # "paper" | "onigiri" | "indigo" | "matcha" | "ink"
    "fit_mode": "width",            # "width" | "contain" | "actual"
    "always_on_top": False,
    "remember_last_sheet": True,
    "last_sheet_id": "",
    "viewer_opacity": 100,          # 60..100
    "show_onigiri_sidebar": True,
    "show_deck_widget": True,
    "viewer_size": [860, 620],
    "sheets": [],
}

_LEGACY_SHEET_RE = re.compile(r"^sheet-(\d+)\.(png|jpe?g|webp|gif|svg)$", re.IGNORECASE)
_MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/svg+xml": ".svg",
}


def ensure_dirs() -> None:
    os.makedirs(SHEETS_DIR, exist_ok=True)


def _read_json(path: str) -> Optional[dict]:
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _write_json_atomic(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _prettify_title(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename))[0]
    m = re.match(r"^sheet-(\d+)$", stem, re.IGNORECASE)
    if m:
        return f"Sheet {m.group(1)}"
    if stem.lower() == "sheet":
        return "Sheet 1"
    cleaned = re.sub(r"[_\-]+", " ", stem).strip()
    return cleaned[:64] if cleaned else "Untitled Sheet"


def _addon_package_name() -> str:
    try:
        from aqt import mw

        if mw is not None and getattr(mw, "addonManager", None) is not None:
            pkg = mw.addonManager.addonFromModule(__name__)
            if pkg:
                return pkg
    except Exception:
        pass
    return os.path.basename(ADDON_DIR)


def resolve_sheet_path(sheet: Dict[str, Any]) -> Optional[str]:
    """Return the validated absolute path for a sheet entry, or None if invalid."""
    filename = os.path.basename(str(sheet.get("filename") or ""))
    if not filename or filename in (".", ".."):
        return None
    source = str(sheet.get("source") or "user_files")
    base = ADDON_DIR if source == "legacy" else SHEETS_DIR
    candidate = os.path.normpath(os.path.join(base, filename))
    base_norm = os.path.normpath(base)
    if not candidate.startswith(base_norm + os.sep):
        return None
    return candidate


def _discover_disk_sheets() -> List[Dict[str, Any]]:
    """Find sheet files in user_files/sheets and legacy root sheet-*.png."""
    ensure_dirs()
    found: List[Dict[str, Any]] = []

    # 1. Legacy root-level sheet-*.png / sheet.png (keeps backwards compatibility)
    legacy_numbered: List[Tuple[int, str]] = []
    legacy_single: Optional[str] = None
    try:
        for fname in os.listdir(ADDON_DIR):
            full = os.path.join(ADDON_DIR, fname)
            if not os.path.isfile(full):
                continue
            m = _LEGACY_SHEET_RE.match(fname)
            if m:
                legacy_numbered.append((int(m.group(1)), fname))
            elif fname.lower() == "sheet.png":
                legacy_single = fname
    except OSError:
        pass

    legacy_numbered.sort(key=lambda item: item[0])
    for _, fname in legacy_numbered:
        found.append({
            "id": f"legacy:{fname}",
            "filename": fname,
            "title": _prettify_title(fname),
            "source": "legacy",
        })
    if not legacy_numbered and legacy_single:
        found.append({
            "id": f"legacy:{legacy_single}",
            "filename": legacy_single,
            "title": _prettify_title(legacy_single),
            "source": "legacy",
        })

    # 2. Managed sheets in user_files/sheets/
    try:
        managed_files = sorted(os.listdir(SHEETS_DIR))
    except OSError:
        managed_files = []

    for fname in managed_files:
        ext = os.path.splitext(fname)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            continue
        full = os.path.join(SHEETS_DIR, fname)
        if not os.path.isfile(full):
            continue
        found.append({
            "id": f"sheet:{fname}",
            "filename": fname,
            "title": _prettify_title(fname),
            "source": "user_files",
        })

    return found


def _reconcile_sheets(saved_sheets: Any) -> List[Dict[str, Any]]:
    """Keep user's custom order & titles while adding new/pruning missing files."""
    disk_entries = _discover_disk_sheets()
    disk_by_key = {(entry["source"], entry["filename"]): entry for entry in disk_entries}

    reconciled: List[Dict[str, Any]] = []
    seen = set()

    if isinstance(saved_sheets, list):
        for raw in saved_sheets:
            if not isinstance(raw, dict):
                continue
            source = str(raw.get("source") or "user_files")
            filename = os.path.basename(str(raw.get("filename") or ""))
            key = (source, filename)
            if key not in disk_by_key or key in seen:
                continue
            seen.add(key)
            disk = disk_by_key[key]
            title = str(raw.get("title") or "").strip()[:64] or disk["title"]
            sid = str(raw.get("id") or disk["id"])
            reconciled.append({
                "id": sid,
                "filename": filename,
                "title": title,
                "source": source,
            })

    for entry in disk_entries:
        key = (entry["source"], entry["filename"])
        if key not in seen:
            seen.add(key)
            reconciled.append(entry)

    return reconciled


def _sanitize_config(raw: Dict[str, Any]) -> Dict[str, Any]:
    cfg = dict(DEFAULTS)
    cfg.update(raw)

    hotkey = str(cfg.get("hotkey") or "W").strip()
    if hotkey not in ALLOWED_HOTKEYS:
        hotkey = "W"
    cfg["hotkey"] = hotkey

    theme_mode = str(cfg.get("theme_mode") or "onigiri")
    if theme_mode not in ("onigiri", "anki", "light", "dark"):
        theme_mode = "onigiri"
    cfg["theme_mode"] = theme_mode

    accent_preset = str(cfg.get("accent_preset") or "paper")
    if accent_preset not in ACCENT_PRESETS:
        accent_preset = "paper"
    cfg["accent_preset"] = accent_preset

    fit_mode = str(cfg.get("fit_mode") or "width")
    if fit_mode not in ("width", "contain", "actual"):
        fit_mode = "width"
    cfg["fit_mode"] = fit_mode

    cfg["always_on_top"] = bool(cfg.get("always_on_top", False))
    cfg["remember_last_sheet"] = bool(cfg.get("remember_last_sheet", True))
    cfg["show_onigiri_sidebar"] = bool(cfg.get("show_onigiri_sidebar", True))
    cfg["show_deck_widget"] = bool(cfg.get("show_deck_widget", True))
    cfg["last_sheet_id"] = str(cfg.get("last_sheet_id") or "")

    try:
        opacity = int(cfg.get("viewer_opacity", 100))
    except (TypeError, ValueError):
        opacity = 100
    cfg["viewer_opacity"] = max(60, min(100, opacity))

    size = cfg.get("viewer_size")
    if isinstance(size, (list, tuple)) and len(size) == 2:
        try:
            w = max(520, min(2200, int(size[0])))
            h = max(380, min(1600, int(size[1])))
            cfg["viewer_size"] = [w, h]
        except (TypeError, ValueError):
            cfg["viewer_size"] = [860, 620]
    else:
        cfg["viewer_size"] = [860, 620]

    cfg["sheets"] = _reconcile_sheets(cfg.get("sheets"))
    return cfg


def load_config() -> Dict[str, Any]:
    """Load Paper configuration, importing legacy hotkey on first run."""
    data = _read_json(STATE_PATH)
    if data is None:
        legacy = _read_json(LEGACY_CONFIG_PATH) or {}
        data = {}
        legacy_key = str(legacy.get("hotkey") or "").strip().upper()
        if legacy_key in ALLOWED_HOTKEYS:
            data["hotkey"] = legacy_key
    cfg = _sanitize_config(data)
    return cfg


def save_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    clean = _sanitize_config(cfg)
    _write_json_atomic(STATE_PATH, clean)
    # Mirror hotkey into config.json if writable so Anki's Add-on Config view stays in sync
    try:
        legacy = _read_json(LEGACY_CONFIG_PATH) or {}
        if legacy.get("hotkey") != clean["hotkey"]:
            legacy["hotkey"] = clean["hotkey"]
            _write_json_atomic(LEGACY_CONFIG_PATH, legacy)
    except OSError:
        pass
    return clean


def update_config(patch: Dict[str, Any]) -> Dict[str, Any]:
    cfg = load_config()
    for key, value in patch.items():
        if key in DEFAULTS and key != "sheets":
            cfg[key] = value
    return save_config(cfg)


def build_sheet_payloads(cfg: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Return lightweight sheet descriptors with local Anki media URLs."""
    conf = cfg if cfg is not None else load_config()
    pkg = urllib.parse.quote(_addon_package_name())
    items: List[Dict[str, Any]] = []

    for index, sheet in enumerate(conf.get("sheets", [])):
        path = resolve_sheet_path(sheet)
        if not path or not os.path.isfile(path):
            continue
        try:
            st = os.stat(path)
            mtime = int(st.st_mtime)
            size_bytes = int(st.st_size)
        except OSError:
            mtime = int(time.time())
            size_bytes = 0

        encoded_name = urllib.parse.quote(sheet["filename"])
        if sheet["source"] == "legacy":
            url = f"/_addons/{pkg}/{encoded_name}?v={mtime}"
        else:
            url = f"/_addons/{pkg}/user_files/sheets/{encoded_name}?v={mtime}"

        ext = os.path.splitext(sheet["filename"])[1].lstrip(".").upper()
        items.append({
            "id": sheet["id"],
            "index": index,
            "slot": index + 1,
            "title": sheet["title"],
            "filename": sheet["filename"],
            "source": sheet["source"],
            "ext": ext or "IMG",
            "sizeBytes": size_bytes,
            "url": url,
        })

    return items


def _unique_filename(original_name: str, fallback_ext: str = ".png") -> str:
    stem, ext = os.path.splitext(os.path.basename(original_name or "sheet"))
    ext = ext.lower() if ext.lower() in ALLOWED_EXTENSIONS else fallback_ext
    safe_stem = re.sub(r"[^a-zA-Z0-9._-]+", "-", stem).strip("-._")[:36] or "sheet"
    short_id = uuid.uuid4().hex[:8]
    return f"{safe_stem}-{short_id}{ext}"


def add_sheets_from_paths(paths: List[str]) -> Tuple[Dict[str, Any], List[str]]:
    """Copy local image files into user_files/sheets/ and append to sheet list."""
    ensure_dirs()
    cfg = load_config()
    sheets = list(cfg.get("sheets", []))
    added_titles: List[str] = []

    for src in paths:
        if not src or not os.path.isfile(src):
            continue
        ext = os.path.splitext(src)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            continue
        dest_name = _unique_filename(os.path.basename(src), ext)
        dest_path = os.path.join(SHEETS_DIR, dest_name)
        shutil.copy2(src, dest_path)
        title = _prettify_title(os.path.basename(src))
        sheets.append({
            "id": f"sheet:{dest_name}",
            "filename": dest_name,
            "title": title,
            "source": "user_files",
        })
        added_titles.append(title)

    cfg["sheets"] = sheets
    return save_config(cfg), added_titles


def add_sheet_from_data_url(filename: str, data_url: str) -> Tuple[Dict[str, Any], Optional[str], Optional[str]]:
    """Save a dropped image from a WebView data URL safely to disk."""
    ensure_dirs()
    if not isinstance(data_url, str) or ";base64," not in data_url:
        return load_config(), None, "Unsupported file payload."

    header, b64_data = data_url.split(";base64,", 1)
    mime = header[5:].lower().strip() if header.startswith("data:") else ""
    ext = _MIME_TO_EXT.get(mime) or os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return load_config(), None, "Only PNG, JPG, WebP, GIF, or SVG images are supported."

    # Check approximate decoded size before decoding
    if (len(b64_data) * 3) // 4 > MAX_DROP_BYTES:
        return load_config(), None, "Image exceeds the 25 MB limit."

    try:
        raw = base64.b64decode(b64_data, validate=True)
    except Exception:
        return load_config(), None, "Could not decode dropped image."

    if len(raw) > MAX_DROP_BYTES or len(raw) == 0:
        return load_config(), None, "Image is empty or exceeds the 25 MB limit."

    dest_name = _unique_filename(filename or f"sheet{ext}", ext)
    dest_path = os.path.join(SHEETS_DIR, dest_name)
    with open(dest_path, "wb") as handle:
        handle.write(raw)

    cfg = load_config()
    sheets = list(cfg.get("sheets", []))
    title = _prettify_title(filename or dest_name)
    sheets.append({
        "id": f"sheet:{dest_name}",
        "filename": dest_name,
        "title": title,
        "source": "user_files",
    })
    cfg["sheets"] = sheets
    return save_config(cfg), title, None


def rename_sheet(sheet_id: str, new_title: str) -> Tuple[Dict[str, Any], bool]:
    title = str(new_title or "").strip()[:64]
    if not title:
        return load_config(), False
    cfg = load_config()
    changed = False
    for sheet in cfg["sheets"]:
        if sheet["id"] == sheet_id:
            sheet["title"] = title
            changed = True
            break
    return (save_config(cfg) if changed else cfg), changed


def reorder_sheet(sheet_id: str, direction: int) -> Tuple[Dict[str, Any], bool]:
    cfg = load_config()
    sheets = list(cfg["sheets"])
    idx = next((i for i, s in enumerate(sheets) if s["id"] == sheet_id), -1)
    if idx < 0:
        return cfg, False
    target = idx + (-1 if direction < 0 else 1)
    if target < 0 or target >= len(sheets):
        return cfg, False
    sheets[idx], sheets[target] = sheets[target], sheets[idx]
    cfg["sheets"] = sheets
    return save_config(cfg), True


def delete_sheet(sheet_id: str) -> Tuple[Dict[str, Any], Optional[str]]:
    cfg = load_config()
    sheets = list(cfg["sheets"])
    target = next((s for s in sheets if s["id"] == sheet_id), None)
    if target is None:
        return cfg, None

    path = resolve_sheet_path(target)
    if path and os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass

    cfg["sheets"] = [s for s in sheets if s["id"] != sheet_id]
    if cfg.get("last_sheet_id") == sheet_id:
        cfg["last_sheet_id"] = ""
    return save_config(cfg), target["title"]
