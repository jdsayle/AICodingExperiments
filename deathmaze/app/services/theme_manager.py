import json
from pathlib import Path
from PySide6.QtWidgets import QApplication
from qt_material import apply_stylesheet


class ThemeManager:
    """Manages application styling via qt-material and persists user preferences."""

    DEFAULT_THEME = "dark_amber.xml"

    def __init__(self, settings_path: str | Path = "data/settings.json"):
        self.settings_path = Path(settings_path)
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)

    def load_theme(self) -> str:
        """Loads saved theme preference from JSON settings or returns default."""
        if not self.settings_path.exists():
            return self.DEFAULT_THEME
        try:
            with open(self.settings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("theme", self.DEFAULT_THEME)
        except (json.JSONDecodeError, OSError):
            return self.DEFAULT_THEME

    def save_theme(self, theme_name: str) -> None:
        """Saves active theme preference to JSON settings file."""
        data = {"theme": theme_name}
        with open(self.settings_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def apply_theme(self, app: QApplication, theme_name: str | None = None) -> str:
        """Applies qt-material stylesheet to the application instance."""
        target_theme = theme_name or self.load_theme()
        try:
            # Sets the size of the font used in the app :)
            apply_stylesheet(app, theme=target_theme, extra={"font_size": "14px"})
            self.save_theme(target_theme)
        except Exception:
            # Fall back to default theme if specified theme file fails
            apply_stylesheet(app, theme=self.DEFAULT_THEME)
            self.save_theme(self.DEFAULT_THEME)
            target_theme = self.DEFAULT_THEME
        app.setStyleSheet(app.styleSheet() + """
            QLineEdit,
            QSpinBox,
            QDoubleSpinBox,
            QComboBox,
            QSpinBox QLineEdit,
            QDoubleSpinBox QLineEdit,
            QComboBox QLineEdit,
            QInputDialog QLineEdit,
            QInputDialog QSpinBox,
            QInputDialog QSpinBox QLineEdit {
                selection-background-color: #56677e;
                selection-color: #f8fafc;
            }
            QComboBox QAbstractItemView {
                selection-background-color: #56677e;
                selection-color: #f8fafc;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #56677e;
                color: #f8fafc;
            }
        """)
        return target_theme