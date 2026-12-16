from PySide6.QtWidgets import QWidget, QVBoxLayout, QCheckBox, QLabel, QGroupBox
from PySide6.QtCore import Signal
from typing import List
from app.models.character import MAX_CARRIED_WEAPONS
from app.models.enums import ClassType, WeaponType
from app.services.rules_engine import RulesEngine
from app.services.character_creation_rules import CharacterCreationRules


class WeaponSelectorWidget(QWidget):
    """Custom widget enforcing class-based weapon count and type restrictions."""
    selection_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.class_type: ClassType = ClassType.HERO
        self.checkboxes: List[QCheckBox] = []
        
        self.layout = QVBoxLayout(self)
        self.group_box = QGroupBox("Starting Weapons")
        self.group_layout = QVBoxLayout(self.group_box)
        self.info_label = QLabel()
        self.group_layout.addWidget(self.info_label)
        self.layout.addWidget(self.group_box)

    def set_class(self, class_type: ClassType) -> None:
        """Rebuilds available weapon options based on class restrictions."""
        self.class_type = class_type
        for cb in self.checkboxes:
            self.group_layout.removeWidget(cb)
            cb.deleteLater()
        self.checkboxes.clear()

        if self.class_type == ClassType.PEACE_MAKER:
            self.info_label.setText("Peace Makers cannot equip any weapons.")
            return

        self.info_label.setText(f"Select up to {MAX_CARRIED_WEAPONS} weapon(s):")

        allowed_weapons = RulesEngine.CLASS_WEAPON_RESTRICTIONS.get(self.class_type, set())
        for w_type in WeaponType:
            if w_type in allowed_weapons:
                copies = 2 if w_type in CharacterCreationRules.DUPLICABLE_WEAPON_TYPES else 1
                label = w_type.name.replace('_', ' ').title()
                for copy_number in range(1, copies + 1):
                    option_label = f"{label} {copy_number}" if copies > 1 else label
                    cb = QCheckBox(option_label)
                    cb.setProperty("weapon_type", w_type)
                    cb.stateChanged.connect(self._on_check_changed)
                    self.group_layout.addWidget(cb)
                    self.checkboxes.append(cb)

    def _on_check_changed(self) -> None:
        max_allowed = MAX_CARRIED_WEAPONS
        selected = self.get_selected_weapons()
        
        if len(selected) >= max_allowed:
            for cb in self.checkboxes:
                if not cb.isChecked():
                    cb.setEnabled(False)
        else:
            for cb in self.checkboxes:
                cb.setEnabled(True)

        self.selection_changed.emit()

    def get_selected_weapons(self) -> List[WeaponType]:
        return [cb.property("weapon_type") for cb in self.checkboxes if cb.isChecked()]