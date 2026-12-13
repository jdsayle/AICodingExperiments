from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QTabWidget,
    QScrollArea, QMessageBox, QDialog
)
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import Qt, QTimer
from app.services.character_manager import CharacterManager
from app.services.rules_engine import RulesEngine
from views.widgets.party_sidebar import PartySidebar
from views.widgets.grid_dashboard import ActivePartyDashboardGrid
from views.widgets.create_character_tab import CreateCharacterTab
from views.widgets.character_inspector import CharacterInspectorWidget
from views.widgets.item_picker_dialog import AddItemDialog
from views.widgets.add_charmed_dialog import AddCharmedDialog


class MainWindow(QMainWindow):
    """Main window coordinating sidebar, 3x3 tactical dashboard, inspector, and character creation."""

    def __init__(self, manager: CharacterManager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.setWindowTitle("DeathMaze Deluxe - Desktop Manager")
        self.resize(1150, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        self.sidebar = PartySidebar(
            on_select_active_character=self._on_active_character_clicked,
            on_select_tavern_character=self._inspect_character_by_name,
            on_move_to_tavern=self._move_to_tavern,
            on_move_to_active=self._move_to_active,
            on_add_charmed=self._on_add_charmed_clicked,
            on_leave_maze=self._on_leave_maze_clicked,
            on_create_character=self.open_create_character_tab,
            on_delete_character=self._delete_character_by_name,
            parent=self,
        )

        main_layout.addWidget(self.sidebar)

        self.tabs = QTabWidget()

        self.dashboard_tab = QWidget()
        self.dashboard_scroll = QScrollArea()
        self.dashboard_scroll.setWidgetResizable(True)

        self.dashboard_grid_widget = ActivePartyDashboardGrid(
            on_swap_positions=self.swap_character_positions,
            on_move_to_slot=self.move_character_to_slot,
            on_inspect_character=self._inspect_character_by_name,
            on_add_item=self._on_card_add_item_requested,
            on_charm_broken=self._on_charm_broken_requested,
            parent=self,
        )
        self.dashboard_scroll.setWidget(self.dashboard_grid_widget)

        dash_layout = QVBoxLayout(self.dashboard_tab)
        dash_layout.addWidget(self.dashboard_scroll)
        self.tabs.addTab(self.dashboard_tab, "Active Party Dashboard")

        self.inspector_tab = QWidget()
        self.inspector_layout = QVBoxLayout(self.inspector_tab)
        self.inspector_widget = CharacterInspectorWidget(self.manager)
        self.inspector_layout.addWidget(self.inspector_widget)
        self.tabs.addTab(self.inspector_tab, "Detailed Inspector")

        main_layout.addWidget(self.tabs)

        self.refresh_ui()
        self.showNormal()

    def _clear_inspector_if_missing(self, char_name: str) -> None:
        current = self.inspector_widget.current_character
        if current is None or current.name == char_name:
            refreshed = self.manager.get_character(char_name) if current and current.name == char_name else None
            if refreshed is None or not getattr(refreshed, "is_in_party", False):
                if current is not None and current.name == char_name:
                    self.inspector_widget.clear()

    def refresh_ui(self) -> None:
        characters = self.manager.list_characters()
        self.sidebar.refresh(characters)

        active_characters = [c for c in characters if getattr(c, "is_in_party", False)]
        self.dashboard_grid_widget.populate(active_characters)

        current = self.inspector_widget.current_character
        if current is not None:
            refreshed = self.manager.get_character(current.name)
            if refreshed is None or not getattr(refreshed, "is_in_party", False):
                self.inspector_widget.clear()
            else:
                self.inspector_widget.set_character(refreshed)

    def _on_add_charmed_clicked(self) -> None:
        all_chars = self.manager.list_characters()
        active_party = [c for c in all_chars if getattr(c, "is_in_party", False)]
        if len(active_party) >= 9:
            QMessageBox.warning(
                self,
                "Party Full",
                "The party is full (maximum of 9 total party members between PCs and NPCs).",
            )
            return

        dialog = AddCharmedDialog(all_chars, parent=self)
        if dialog.exec() == QDialog.Accepted and dialog.created_npc is not None:
            try:
                self.manager.add_charmed_npc(dialog.created_npc)
            except ValueError as e:
                QMessageBox.warning(self, "Cannot Add Charmed", str(e))
                return
            self.refresh_ui()

    def _on_charm_broken_requested(self, npc_name: str) -> None:
        self.manager.delete_character(npc_name)
        self._clear_inspector_if_missing(npc_name)
        self.refresh_ui()

    def _on_leave_maze_clicked(self) -> None:
        all_chars = self.manager.list_characters()
        outcome = RulesEngine.leave_maze(all_chars)
        for char in outcome["reset"]:
            self.manager.repository.save(char)
        for npc in outcome["removed_npcs"]:
            self.manager.delete_character(npc.name)
        self.refresh_ui()

    def _on_card_add_item_requested(self, char_name: str) -> None:
        char = self.manager.get_character(char_name)
        if not char:
            QMessageBox.warning(self, "Character Not Found", f"Could not find character '{char_name}'.")
            return

        party = self.manager.get_active_party()
        dialog = AddItemDialog(char, party=party, parent=self)
        if dialog.exec() == QDialog.Accepted and dialog.selected_definition is not None:
            try:
                RulesEngine.grant_item(char, dialog.selected_definition, party=party)
                self.manager.repository.save(char)
            except ValueError as e:
                QMessageBox.warning(self, "Cannot Add Item", str(e))
                return
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Failed to save '{char.name}' after granting item: {e}")
                return

            QTimer.singleShot(0, self.refresh_ui)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
            event.accept()
            return
        super().keyPressEvent(event)

    def swap_character_positions(self, name_a: str, name_b: str) -> None:
        self.manager.swap_positions(name_a, name_b)
        self.refresh_ui()

    def move_character_to_slot(self, char_name: str, target_row: int, target_col: int) -> None:
        self.manager.move_to_slot(char_name, target_row, target_col)
        self.refresh_ui()

    def open_create_character_tab(self) -> None:
        for index in range(self.tabs.count()):
            if isinstance(self.tabs.widget(index), CreateCharacterTab):
                self.tabs.setCurrentIndex(index)
                return

        create_tab = CreateCharacterTab(self.manager, self)
        create_tab.character_created.connect(self.handle_character_created)
        create_tab.cancelled.connect(self.close_create_character_tab)

        tab_index = self.tabs.addTab(create_tab, "+ Create Character")
        self.tabs.setCurrentIndex(tab_index)

    def close_create_character_tab(self) -> None:
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CreateCharacterTab):
                self.tabs.removeTab(index)
                widget.deleteLater()
                break

        self.tabs.setCurrentIndex(0)

    def handle_character_created(self, char_name: str) -> None:
        char = self.manager.get_character(char_name)
        if char and getattr(char, "is_in_party", False):
            self.manager.ensure_valid_slot(char)
            self.manager.repository.save(char)

        self.close_create_character_tab()
        self.refresh_ui()

    def _delete_character_by_name(self, char_name: str) -> None:
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Are you sure you want to permanently delete '{char_name}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.manager.delete_character(char_name)
            self._clear_inspector_if_missing(char_name)
            self.refresh_ui()

    def _move_to_active(self, char_name: str) -> None:
        try:
            self.manager.add_to_party(char_name)
            self.refresh_ui()
            self.tabs.setCurrentIndex(0)
        except ValueError as e:
            QMessageBox.warning(self, "Cannot Recruit", str(e))

    def _move_to_tavern(self, char_name: str) -> None:
        char = self.manager.get_character(char_name)
        if not char:
            return

        if getattr(char, "is_npc", False):
            QMessageBox.warning(
                self,
                "Cannot Send to Town",
                "Charmed Monsters cannot be sent to Town.",
            )
            return

        warning = self.manager.get_last_pc_dismissal_warning(char_name)
        dismiss_charmed = False
        if warning is not None:
            reply = QMessageBox.warning(
                self,
                "Last Active PC Returning to Town",
                warning,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return
            dismiss_charmed = True

        try:
            self.manager.remove_from_party(char_name, dismiss_charmed_if_last_pc=dismiss_charmed)
        except ValueError as e:
            QMessageBox.warning(self, "Cannot Send to Town", str(e))
            return

        self._clear_inspector_if_missing(char_name)
        self.refresh_ui()

    def _inspect_character_by_name(self, name: str) -> None:
        char = self.manager.get_character(name)
        if not char:
            return

        self.inspector_widget.set_character(char)
        self.tabs.setCurrentIndex(1)

    def _on_active_character_clicked(self, char_name: str) -> None:
        # Only update the Detailed Inspector when already viewing the Detailed Inspector tab (index 1)
        if self.tabs.currentIndex() != 1:
            return

        current_char = getattr(self.inspector_widget, "current_character", None)
        if current_char is not None and getattr(current_char, "name", None) == char_name:
            return

        self._inspect_character_by_name(char_name)