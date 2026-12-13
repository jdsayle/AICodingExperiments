from typing import Callable, Iterable, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLabel
)
from PySide6.QtCore import Qt
from app.models.character import Character


class PartySidebar(QWidget):
    """Left sidebar displaying Active Party and Tavern/Town lists and party actions."""

    def __init__(
        self,
        *,
        on_select_active_character: Callable[[str], None],
        on_select_tavern_character: Callable[[str], None],
        on_move_to_tavern: Callable[[str], None],
        on_move_to_active: Callable[[str], None],
        on_add_charmed: Callable[[], None],
        on_leave_maze: Callable[[], None],
        on_create_character: Callable[[], None],
        on_delete_character: Callable[[str], None],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._on_select_active_character = on_select_active_character
        self._on_select_tavern_character = on_select_tavern_character
        self._on_move_to_tavern = on_move_to_tavern
        self._on_move_to_active = on_move_to_active
        self._on_add_charmed = on_add_charmed
        self._on_leave_maze = on_leave_maze
        self._on_create_character = on_create_character
        self._on_delete_character = on_delete_character

        self.setFixedWidth(280)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("<b>ACTIVE PARTY</b>"))
        self.active_list = QListWidget()
        self.active_list.itemClicked.connect(self._handle_active_item_clicked)
        layout.addWidget(self.active_list)

        self.toggle_to_tavern_btn = QPushButton("↓ Move to Tavern / Town")
        self.toggle_to_tavern_btn.clicked.connect(self._handle_move_to_tavern)
        layout.addWidget(self.toggle_to_tavern_btn)

        self.add_charmed_btn = QPushButton("+ Add Charmed")
        self.add_charmed_btn.clicked.connect(self._on_add_charmed)
        layout.addWidget(self.add_charmed_btn)

        self.leave_maze_btn = QPushButton("Leave Maze")
        self.leave_maze_btn.clicked.connect(self._on_leave_maze)
        layout.addWidget(self.leave_maze_btn)

        layout.addWidget(QLabel("<b>TAVERN / TOWN</b>"))
        self.tavern_list = QListWidget()
        self.tavern_list.itemClicked.connect(self._handle_tavern_item_clicked)
        layout.addWidget(self.tavern_list)

        self.toggle_to_active_btn = QPushButton("↑ Recruit to Active Party")
        self.toggle_to_active_btn.clicked.connect(self._handle_move_to_active)
        layout.addWidget(self.toggle_to_active_btn)

        btn_row = QHBoxLayout()
        self.create_btn = QPushButton("+ Create")
        self.delete_btn = QPushButton("- Delete")
        self.create_btn.clicked.connect(self._on_create_character)
        self.delete_btn.clicked.connect(self._handle_delete)
        btn_row.addWidget(self.create_btn)
        btn_row.addWidget(self.delete_btn)
        layout.addLayout(btn_row)

    def refresh(self, characters: Iterable[Character]) -> None:
        self.active_list.clear()
        self.tavern_list.clear()

        for char in characters:
            role_tag = "[NPC]" if char.is_npc else "[PC]"
            label = f"{role_tag} {char.name} ({char.class_type.name.replace('_', ' ').title()})"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, char.name)
            if getattr(char, "is_in_party", False):
                self.active_list.addItem(item)
            else:
                self.tavern_list.addItem(item)

    def _selected_name(self, list_widget: QListWidget) -> Optional[str]:
        item = list_widget.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _handle_active_item_clicked(self, item: QListWidgetItem) -> None:
        name = item.data(Qt.UserRole)
        if name:
            self._on_select_active_character(name)

    def _handle_tavern_item_clicked(self, item: QListWidgetItem) -> None:
        name = item.data(Qt.UserRole)
        if name:
            self._on_select_tavern_character(name)

    def _handle_move_to_tavern(self) -> None:
        name = self._selected_name(self.active_list)
        if name:
            self._on_move_to_tavern(name)

    def _handle_move_to_active(self) -> None:
        name = self._selected_name(self.tavern_list)
        if name:
            self._on_move_to_active(name)

    def _handle_delete(self) -> None:
        selected = self.active_list.currentItem() or self.tavern_list.currentItem()
        if selected:
            name = selected.data(Qt.UserRole)
            if name:
                self._on_delete_character(name)