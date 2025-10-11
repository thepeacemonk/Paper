import os
import json
import shutil
import webbrowser

from aqt import mw
from aqt.qt import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDialogButtonBox, QFileDialog, QFont, Qt, QColor, QPixmap, QGridLayout,
    QScrollArea
)

# --- Constants ---
ALLOWED_HOTKEYS = ["W", "X", "Z"]

# --- Helper Functions ---

def get_hotkey():
    """Reads the current hotkey from the config file."""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            key = config.get("hotkey", "W")
            if key in ALLOWED_HOTKEYS:
                return key
    except Exception:
        pass
    return "W"

def set_hotkey(new_key: str):
    """Saves the new hotkey to the config file."""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception:
        config = {}
    config["hotkey"] = new_key
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

def reload_hotkey():
    """Placeholder function, can be used to trigger hotkey reloads in the main addon."""
    pass

def next_sheet_number(addon_folder):
    """Finds the next available number for a new sheet file."""
    existing = []
    for fname in os.listdir(addon_folder):
        if fname.startswith("sheet-") and fname.endswith(".png"):
            try:
                num = int(fname[len("sheet-"):-len(".png")])
                existing.append(num)
            except ValueError:
                continue
    n = 1
    while n in existing:
        n += 1
    return n

def list_sheet_files(addon_folder):
    """Returns a sorted list of sheet-.png files in the addon folder."""
    files = []
    for fname in sorted(os.listdir(addon_folder)):
        if fname.startswith("sheet-") and fname.endswith(".png"):
            files.append(fname)
    return files

def get_anki_palette_colors():
    """Gets current Anki theme colors for styling UI elements."""
    palette = mw.app.palette()
    bg = palette.window().color().name()
    fg = palette.windowText().color().name()
    btn_bg = palette.button().color().name()
    btn_fg = palette.buttonText().color().name()
    return bg, fg, btn_bg, btn_fg

# --- Custom Widgets ---

class ClickableLogo(QLabel):
    """A QLabel that opens a URL when clicked."""
    def __init__(self, image_path, url, parent=None):
        super().__init__(parent)
        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            self.setPixmap(pixmap.scaled(192, 192, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.url = url
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setToolTip("Support Paper on Buy Me A Coffee!")

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.url:
            webbrowser.open(self.url)

class ImageThumbnail(QLabel):
    """A clickable QLabel to show a sheet thumbnail that adapts to themes."""
    def __init__(self, dialog, filename, filepath, parent=None):
        super().__init__(parent)
        self.dialog = dialog
        self.filename = filename
        self.filepath = filepath
        self.is_dark_mode = mw.app.palette().window().color().lightness() < 128
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(140, 90)
        self._update_style(selected=False)

        pixmap = QPixmap(filepath)
        if not pixmap.isNull():
            scaled_pixmap = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.setPixmap(scaled_pixmap)
        
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def _update_style(self, selected):
        """Sets the stylesheet based on theme and selection state."""
        bg_color = "#3a3a3a" if self.is_dark_mode else "#f0f0f0"
        border_color = "#007aff" if selected else "transparent"
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                border: 2px solid {border_color};
                border-radius: 8px;
            }}
        """)

    def set_selected(self, selected):
        self._update_style(selected=selected)

    def mousePressEvent(self, event):
        self.dialog.on_thumbnail_selected(self.filename)

# --- Main Settings Dialog ---

class SettingsDialog(QDialog):
    """The main settings dialog for the addon."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Paper Settings")
        self.setMinimumWidth(480)
        self.selected_sheet = None
        self.gallery_widgets = []
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)

        self._setup_ui(layout)
        self.refresh_sheet_list()

    def _setup_ui(self, layout):
        """Initializes all the UI components."""
        # --- Theme Detection ---
        is_dark_mode = mw.app.palette().window().color().lightness() < 128

        # Logo and info labels
        logo_filename = "Paper_logo.png"
        logo_path = os.path.join(os.path.dirname(__file__), logo_filename)
        if os.path.exists(logo_path):
            logo_container = QVBoxLayout()
            logo = ClickableLogo(logo_path, "https://buymeacoffee.com/peacemonk")
            logo_container.addWidget(logo)
            logo_container.addSpacing(12)

            warning_label = QLabel("Add images that are max size of 700px wide.")
            warning_label.setStyleSheet("color: #C2CBCA; font-weight: bold; font-size: 13px;")
            warning_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_container.addWidget(warning_label)

            info_label = QLabel("Changes will take effect after you restart Anki.")
            info_label.setStyleSheet("color: #888; font-size: 12px;")
            info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_container.addWidget(info_label)
            logo_container.addSpacing(12)
            layout.addLayout(logo_container)

        # Hotkey selection
        layout.addWidget(QLabel("Select the hotkey letter to open the cheat sheet:"))
        hotkey_btn_layout = QHBoxLayout()
        self.hotkey_buttons = {}
        current_hotkey = get_hotkey()

        for key in ALLOWED_HOTKEYS:
            btn = QPushButton(key)
            btn.setCheckable(True)
            btn.setChecked(key == current_hotkey)
            btn.setStyleSheet("""
                QPushButton { background-color: #C2CBCA; color: white; font-weight: bold; border: none; border-radius: 8px; padding: 10px 22px; font-size: 16px; }
                QPushButton:checked { background-color: #B2BDBC; }
                QPushButton:hover { background-color: #BDC7C6; }
            """)
            btn.clicked.connect(self.on_hotkey_selected)
            self.hotkey_buttons[key] = btn
            hotkey_btn_layout.addWidget(btn)
        layout.addLayout(hotkey_btn_layout)
        layout.addSpacing(15)

        # Gallery for sheet images
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setMinimumHeight(120)
        bg, _, _, _ = get_anki_palette_colors()
        scroll_area_border_color = "#555" if is_dark_mode else "#ccc"
        self.scroll_area.setStyleSheet(f"QScrollArea {{ border: 1.5px solid {scroll_area_border_color}; border-radius: 8px; background-color: {bg}; }}")

        self.gallery_container = QWidget()
        self.gallery_layout = QGridLayout(self.gallery_container)
        self.gallery_layout.setSpacing(10)
        self.gallery_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.scroll_area.setWidget(self.gallery_container)
        layout.addWidget(QLabel("Your Sheets:"))
        layout.addWidget(self.scroll_area)
        
        # Selected file info and controls
        selected_file_layout = QHBoxLayout()
        selected_file_layout.setContentsMargins(0, 10, 0, 5)
        self.selected_file_label = QLabel("No item selected")

        # Style for selected file label based on theme
        if is_dark_mode:
            selected_file_bg_color = "#4a4a4a"
            selected_file_border_color = "#555"
            selected_file_text_color = "white"
        else:
            selected_file_bg_color = "#f0f0f0"
            selected_file_border_color = "#ccc"
            selected_file_text_color = "black"

        self.selected_file_label.setStyleSheet(f"""
            QLabel {{
                border: 1px solid {selected_file_border_color};
                border-radius: 4px;
                padding: 5px;
                background-color: {selected_file_bg_color};
                color: {selected_file_text_color};
            }}
        """)
        selected_file_layout.addWidget(QLabel("Selected File:"))
        selected_file_layout.addWidget(self.selected_file_label, 1)
        layout.addLayout(selected_file_layout)

        # Action buttons
        button_style = """
            QPushButton { background-color: #C2CBCA; color: white; font-weight: bold; border: none; border-radius: 8px; padding: 8px 18px; font-size: 14px; }
            QPushButton:hover { background-color: #BDC7C6; }
            QPushButton:pressed { background-color: #B2BDBC; }
            QPushButton:disabled { background-color: #e0e0e0; }
        """
        action_buttons_layout = QHBoxLayout()
        self.add_sheet_btn = QPushButton("Add Image")
        self.add_sheet_btn.clicked.connect(self.add_sheet_image)
        self.add_sheet_btn.setStyleSheet(button_style)
        
        self.delete_sheet_btn = QPushButton("Delete Selected")
        self.delete_sheet_btn.clicked.connect(self.delete_selected_sheet)
        self.delete_sheet_btn.setEnabled(False)
        self.delete_sheet_btn.setStyleSheet(button_style)
        
        action_buttons_layout.addWidget(self.add_sheet_btn)
        action_buttons_layout.addWidget(self.delete_sheet_btn)
        layout.addLayout(action_buttons_layout)

        # Status label
        self.status = QLabel()
        self.status.setStyleSheet("font-size:11px; padding-top:2px;")
        layout.addWidget(self.status)

        # Dialog buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.save)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def on_hotkey_selected(self):
        """Ensures only one hotkey button can be checked at a time."""
        sender = self.sender()
        for key, btn in self.hotkey_buttons.items():
            if btn is not sender:
                btn.setChecked(False)

    def refresh_sheet_list(self):
        """Reloads the sheet thumbnails in the gallery view."""
        for i in reversed(range(self.gallery_layout.count())): 
            widget_to_remove = self.gallery_layout.itemAt(i).widget()
            widget_to_remove.setParent(None)
        self.gallery_widgets = []

        addon_folder = os.path.dirname(__file__)
        files = list_sheet_files(addon_folder)
        
        cols = max(1, self.gallery_container.width() // 150)
        row, col = 0, 0
        for fname in files:
            filepath = os.path.join(addon_folder, fname)
            thumbnail = ImageThumbnail(self, fname, filepath)
            self.gallery_layout.addWidget(thumbnail, row, col)
            self.gallery_widgets.append(thumbnail)
            
            col = (col + 1) % cols
            if col == 0:
                row += 1

        if self.selected_sheet and self.selected_sheet not in files:
            self.on_thumbnail_selected(None)

    def on_thumbnail_selected(self, filename):
        """Handles thumbnail selection."""
        self.selected_sheet = filename
        for thumb in self.gallery_widgets:
            thumb.set_selected(thumb.filename == filename)
            
        if filename:
            self.selected_file_label.setText(filename)
            self.delete_sheet_btn.setEnabled(True)
        else:
            self.selected_file_label.setText("No item selected")
            self.delete_sheet_btn.setEnabled(False)

    def delete_selected_sheet(self):
        """Deletes the currently selected sheet file."""
        if not self.selected_sheet:
            return
            
        addon_folder = os.path.dirname(__file__)
        file_path = os.path.join(addon_folder, self.selected_sheet)
        
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                self.show_status(f"Deleted {self.selected_sheet}", is_error=False)
                self.selected_sheet = None
                self.refresh_sheet_list()
                self.on_thumbnail_selected(None)
            except Exception as e:
                self.show_status(f"Error deleting {self.selected_sheet}: {e}", is_error=True)

    def add_sheet_image(self):
        """Opens a file dialog to add a new sheet image."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select sheet Image", "", "PNG Files (*.png)")
        if file_path:
            try:
                addon_folder = os.path.dirname(__file__)
                n = next_sheet_number(addon_folder)
                dest_path = os.path.join(addon_folder, f"sheet-{n}.png")
                shutil.copy(file_path, dest_path)
                self.show_status(f"Added as sheet-{n}.png!", is_error=False)
                self.refresh_sheet_list()
            except Exception as e:
                self.show_status(f"Error copying file: {e}", is_error=True)

    def save(self):
        """Saves the selected hotkey and closes the dialog."""
        selected_key = None
        for key, btn in self.hotkey_buttons.items():
            if btn.isChecked():
                selected_key = key
                break
        if selected_key is None:
            self.show_status("Please select a hotkey.", is_error=True)
            return
            
        set_hotkey(selected_key)
        reload_hotkey()
        self.accept()

    def show_status(self, text, is_error=False):
        """Displays a status message to the user."""
        is_dark_mode = mw.app.palette().window().color().lightness() < 128
        color = "#ff3333" if is_error else ("#6fff9f" if is_dark_mode else "#006400")
        self.status.setStyleSheet(f"font-size:11px; color:{color}; padding-top:2px;")
        self.status.setText(text)

# --- Entry Point Function ---

def open_settings_dialog():
    """Creates and shows the settings dialog."""
    dlg = SettingsDialog(mw)
    dlg.exec()

open_hotkey_dialog = open_settings_dialog
