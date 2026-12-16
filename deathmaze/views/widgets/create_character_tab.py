from collections import Counter

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.models.character import CharacterCreationConfig
from app.models.enums import ClassType, WeaponType
from app.services.character_creation_rules import CharacterCreationRules
from app.services.character_manager import CharacterManager
from views.widgets.create_character_pages import build_wizard_pages
from views.widgets.theme_helpers import WIZARD_DARK_STYLESHEET, style_sub_widgets


class CreateCharacterTab(QWidget):
    """Dedicated tab view for creating a character with dynamic steps, progress stepper, and centered card layout."""

    character_created = Signal(str)
    cancelled = Signal()

    def __init__(self, manager: CharacterManager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.setStyleSheet(WIZARD_DARK_STYLESHEET)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Top stepper
        self.stepper_container = QWidget()
        self.stepper_inner_layout = QHBoxLayout(self.stepper_container)
        self.stepper_inner_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.stepper_container)

        # Center scrollable card
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.NoFrame)
        scroll_area.setStyleSheet("background: transparent;")

        card_container = QWidget()
        card_layout = QVBoxLayout(card_container)
        card_layout.setAlignment(Qt.AlignCenter)

        self.card_frame = QFrame()
        self.card_frame.setObjectName("WizardCard")
        self.card_frame.setFixedWidth(540)

        self.stack = QStackedWidget()
        pages = build_wizard_pages()
        self.page1 = pages.page1
        self.name_input = pages.name_input
        self.error_label = pages.error_label
        self.class_combo = pages.class_combo

        self.page2 = pages.page2
        self.stats_label = pages.stats_label
        self.weapon_selector = pages.weapon_selector
        self.equipped_label = pages.equipped_label
        self.equipped_combo = pages.equipped_combo

        self.page3 = pages.page3
        self.spell_selector_1 = pages.spell_selector_1

        self.page_final = pages.page_final
        self.bonus_widget = pages.bonus_widget
        self.weapon_label_bonus_b = pages.weapon_label_bonus_b
        self.weapon_combo_bonus_b = pages.weapon_combo_bonus_b
        self.spell_label_2 = pages.spell_label_2
        self.spell_selector_2 = pages.spell_selector_2

        for page in (self.page1, self.page2, self.page3, self.page_final):
            self.stack.addWidget(page)

        QVBoxLayout(self.card_frame).addWidget(self.stack)
        card_layout.addWidget(self.card_frame)
        scroll_area.setWidget(card_container)
        main_layout.addWidget(scroll_area)

        # Divider & sticky action footer
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("background-color: #334155;")
        main_layout.addWidget(line)

        footer_layout = QHBoxLayout()
        self.btn_back = QPushButton("< Back")
        self.btn_cancel = QPushButton("Cancel / Discard")
        self.btn_next = QPushButton("Next >")
        self.btn_save = QPushButton("Save & Recruit")

        footer_layout.addWidget(self.btn_cancel)
        footer_layout.addStretch()
        footer_layout.addWidget(self.btn_back)
        footer_layout.addWidget(self.btn_next)
        footer_layout.addWidget(self.btn_save)
        main_layout.addLayout(footer_layout)

        # Wire signals
        self.name_input.textChanged.connect(self._validate_step1)
        self.class_combo.currentIndexChanged.connect(self._validate_step1)
        self.bonus_widget.bonus_changed.connect(self._on_bonus_changed)
        self.btn_back.clicked.connect(self._on_back_clicked)
        self.btn_cancel.clicked.connect(self._on_cancel_clicked)
        self.btn_next.clicked.connect(self._on_next_clicked)
        self.btn_save.clicked.connect(self._on_save_clicked)
        self.weapon_selector.selection_changed.connect(self._on_weapon_selection_changed)

        self._set_step(self.page1, 0)
        self._validate_step1()

    @staticmethod
    def _populate_weapon_combo(combo: QComboBox, weapons: list[WeaponType]) -> None:
        combo.clear()
        totals = Counter(weapons)
        seen: Counter[WeaponType] = Counter()
        for w_type in weapons:
            display_name = w_type.name.replace("_", " ").title() if isinstance(w_type, WeaponType) else str(w_type)
            seen[w_type] += 1
            if totals[w_type] > 1:
                display_name += f" {seen[w_type]}"
            combo.addItem(display_name, w_type)

    def _current_class(self) -> ClassType:
        return self.class_combo.currentData()

    def _is_magic_user(self) -> bool:
        ct = self._current_class()
        return isinstance(ct, ClassType) and CharacterCreationRules.is_magic_user_class(ct)

    def _get_total_steps(self) -> int:
        return 4 if self._is_magic_user() else 3

    def _update_stepper_indicators(self, current_step_idx: int) -> None:
        while self.stepper_inner_layout.count():
            item = self.stepper_inner_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        total = self._get_total_steps()
        step_names = ["Identity & Class", "Weapon & Gear"]
        if total == 4:
            step_names.append("Spell Selection")
        step_names.append("Starting Bonuses")

        for i, name in enumerate(step_names):
            lbl_text = f"<b>{i + 1}. {name}</b>" if i == current_step_idx else f"{i + 1}. {name}"
            lbl = QLabel(lbl_text)
            lbl.setStyleSheet("color: #38bdf8; font-weight: bold;" if i == current_step_idx else "color: #64748b;")
            self.stepper_inner_layout.addWidget(lbl)

            if i < total - 1:
                arrow = QLabel(">")
                arrow.setStyleSheet("color: #64748b;")
                self.stepper_inner_layout.addWidget(arrow)

        self.stepper_inner_layout.addStretch()

    def _set_step(self, page: QWidget, step_index: int) -> None:
        self.stack.setCurrentWidget(page)
        self._update_stepper_indicators(step_index)

        is_final_step = page == self.page_final
        self.btn_back.setVisible(page != self.page1)
        self.btn_next.setVisible(not is_final_step)
        self.btn_save.setVisible(is_final_step)

    def _validate_step1(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            self.error_label.setText("Character name is required.")
            self.btn_next.setEnabled(False)
            return

        if self.manager.get_character(name):
            self.error_label.setText("Name already claimed. Please choose a unique name.")
            self.btn_next.setEnabled(False)
            return

        self.error_label.setText("")
        self.btn_next.setEnabled(True)

    def _on_weapon_selection_changed(self) -> None:
        class_type = self._current_class()
        if not isinstance(class_type, ClassType) or not CharacterCreationRules.uses_weapon_selection(class_type):
            self.equipped_label.setVisible(False)
            self.equipped_combo.setVisible(False)
            self.btn_next.setEnabled(True)
            return

        selected_weapons = self.weapon_selector.get_selected_weapons()
        self._populate_weapon_combo(self.equipped_combo, selected_weapons)
        has_weapons = bool(selected_weapons)
        self.equipped_label.setVisible(has_weapons)
        self.equipped_combo.setVisible(has_weapons)
        self.btn_next.setEnabled(has_weapons)

    def _on_next_clicked(self) -> None:
        name = self.name_input.text().strip()
        if not name or self.manager.get_character(name):
            return

        current_widget = self.stack.currentWidget()
        class_type = self._current_class()
        is_magic = self._is_magic_user()

        if current_widget == self.page1:
            base_stats = CharacterCreationRules.BASE_STATS.get(class_type, {"hp": 6, "mr": 1, "detrap": 0})
            self.stats_label.setText(
                f"<b>Base Stats:</b> HP: {base_stats['hp']} | "
                f"Magic Resistance: {base_stats['mr']} | "
                f"Detrap Skill: {base_stats['detrap']}"
            )

            uses_weapons = isinstance(class_type, ClassType) and CharacterCreationRules.uses_weapon_selection(class_type)
            self.weapon_selector.setVisible(uses_weapons)
            if uses_weapons:
                self.weapon_selector.set_class(class_type)
            self._on_weapon_selection_changed()

            self._set_step(self.page2, 1)

        elif current_widget == self.page2:
            if is_magic:
                self.spell_selector_1.set_class(class_type)
                style_sub_widgets(self.spell_selector_1)
                self._set_step(self.page3, 2)
            else:
                self._enter_final_step(step_index=2)

        elif current_widget == self.page3 and is_magic:
            self._enter_final_step(step_index=3)

    def _enter_final_step(self, step_index: int) -> None:
        class_type = self._current_class()
        self.bonus_widget.configure_for_class(class_type)
        style_sub_widgets(self.bonus_widget)
        self._on_bonus_changed(self.bonus_widget.get_selected_bonus())
        self._set_step(self.page_final, step_index)

    def _on_back_clicked(self) -> None:
        current_widget = self.stack.currentWidget()

        if current_widget == self.page_final:
            if self._is_magic_user():
                self._set_step(self.page3, 2)
            else:
                self._set_step(self.page2, 1)
                self._on_weapon_selection_changed()
        elif current_widget == self.page3:
            self._set_step(self.page2, 1)
            self._on_weapon_selection_changed()
        elif current_widget == self.page2:
            self._set_step(self.page1, 0)
            self.btn_next.setEnabled(True)

    def _on_bonus_changed(self, bonus_key: str) -> None:
        class_type = self._current_class()
        weapons_list = (
            CharacterCreationRules.get_effective_weapons(class_type, self.weapon_selector.get_selected_weapons())
            if isinstance(class_type, ClassType)
            else []
        )

        show_bonus_b = CharacterCreationRules.requires_bonus_b_weapon_choice(bonus_key, weapons_list)
        if show_bonus_b:
            self._populate_weapon_combo(self.weapon_combo_bonus_b, weapons_list)
        self.weapon_label_bonus_b.setVisible(show_bonus_b)
        self.weapon_combo_bonus_b.setVisible(show_bonus_b)

        needs_secondary_spell = (
            isinstance(class_type, ClassType)
            and CharacterCreationRules.requires_secondary_spell(class_type, bonus_key)
        )
        if needs_secondary_spell:
            self.spell_selector_2.set_class(class_type)
            style_sub_widgets(self.spell_selector_2)
        self.spell_selector_2.setVisible(needs_secondary_spell)
        self.spell_label_2.setVisible(needs_secondary_spell)

    def _on_cancel_clicked(self) -> None:
        reply = QMessageBox.question(
            self,
            "Discard Changes",
            "Are you sure you want to discard your unsaved character creation changes?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.cancelled.emit()

    def _on_save_clicked(self) -> None:
        name = self.name_input.text().strip()
        class_type = self._current_class()

        if self.manager.get_character(name):
            QMessageBox.warning(self, "Name Conflict", f"A character named '{name}' already exists.")
            return

        selected_weapons = (
            CharacterCreationRules.get_effective_weapons(class_type, self.weapon_selector.get_selected_weapons())
            if isinstance(class_type, ClassType)
            else []
        )
        equipped_weapon_index = (
            self.equipped_combo.currentIndex()
            if selected_weapons and self.equipped_combo.isVisible()
            else None
        )
        equipped_weapon = (
            selected_weapons[equipped_weapon_index]
            if equipped_weapon_index is not None and 0 <= equipped_weapon_index < len(selected_weapons)
            else None
        )
        primary_spell = self.spell_selector_1.get_selected_spell() if self._is_magic_user() else None

        bonus = self.bonus_widget.get_selected_bonus()
        secondary_spell = (
            self.spell_selector_2.get_selected_spell()
            if isinstance(class_type, ClassType)
            and CharacterCreationRules.requires_secondary_spell(class_type, bonus)
            else None
        )
        bonus_weapon_index = (
            self.weapon_combo_bonus_b.currentIndex()
            if CharacterCreationRules.requires_bonus_b_weapon_choice(bonus, selected_weapons)
            else None
        )
        bonus_weapon_target = (
            selected_weapons[bonus_weapon_index]
            if bonus_weapon_index is not None and 0 <= bonus_weapon_index < len(selected_weapons)
            else None
        )

        config = CharacterCreationConfig(
            name=name,
            class_type=class_type,
            selected_weapons=selected_weapons,
            equipped_weapon=equipped_weapon,
            equipped_weapon_index=equipped_weapon_index,
            primary_spell=primary_spell,
            secondary_spell=secondary_spell,
            bonus_option=bonus,
            bonus_weapon_target=bonus_weapon_target,
            bonus_weapon_index=bonus_weapon_index,
        )

        try:
            char = self.manager.create_character_from_config(config)
            self.character_created.emit(char.name)
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Could not save character: {str(e)}")