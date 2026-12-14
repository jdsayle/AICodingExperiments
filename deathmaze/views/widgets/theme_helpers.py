from PySide6.QtWidgets import QComboBox, QListView, QWidget

WIZARD_DARK_STYLESHEET = """
    QWidget {
        color: #f8fafc;
    }
    QFrame#WizardCard {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 20px;
    }
    QLabel {
        color: #f8fafc;
    }
    QLineEdit, QComboBox {
        background-color: #0f172a;
        color: #f8fafc;
        border: 1px solid #475569;
        border-radius: 4px;
        padding: 6px;
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 20px;
        border-left-width: 1px;
        border-left-color: #475569;
        border-left-style: solid;
        border-top-right-radius: 4px;
        border-bottom-right-radius: 4px;
    }
    QComboBox QAbstractItemView {
        background-color: #0f172a;
        color: #f8fafc;
        selection-background-color: #56677e;
        selection-color: #f8fafc;
        border: 1px solid #475569;
    }
    QComboBox QAbstractItemView::item:selected {
        background-color: #56677e;
        color: #f8fafc;
    }
    QPushButton {
        background-color: #334155;
        color: #f8fafc;
        border: 1px solid #475569;
        border-radius: 4px;
        padding: 6px 14px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: #475569;
    }
    QPushButton:disabled {
        background-color: #1e293b;
        color: #64748b;
        border: 1px solid #1e293b;
    }
"""

COMBO_POPUP_STYLESHEET = """
    QListView {
        background-color: #0f172a;
        color: #f8fafc;
        selection-background-color: #56677e;
        selection-color: #f8fafc;
        border: 1px solid #475569;
    }
    QListView::item:selected {
        background-color: #56677e;
        color: #f8fafc;
    }
"""


def apply_dark_dropdown_fix(combo: QComboBox) -> None:
    """Forces QComboBox popup view to use dark theme colors, bypassing native OS overrides."""
    view = QListView(combo)
    combo.setView(view)
    view.setStyleSheet(COMBO_POPUP_STYLESHEET)


def style_sub_widgets(widget: QWidget) -> None:
    """Applies the dark dropdown fix to all QComboBox descendants inside a widget."""
    for combo in widget.findChildren(QComboBox):
        apply_dark_dropdown_fix(combo)