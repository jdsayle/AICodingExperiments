from dataclasses import dataclass

from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from app.models.enums import ClassType
from views.widgets.spell_selector import SpellSelectorWidget
from views.widgets.starting_bonus import StartingBonusWidget
from views.widgets.theme_helpers import apply_dark_dropdown_fix, style_sub_widgets
from views.widgets.weapon_selector import WeaponSelectorWidget


@dataclass
class WizardPages:
    page1: QWidget
    name_input: QLineEdit
    error_label: QLabel
    class_combo: QComboBox

    page2: QWidget
    stats_label: QLabel
    weapon_selector: WeaponSelectorWidget
    equipped_label: QLabel
    equipped_combo: QComboBox

    page3: QWidget
    spell_selector_1: SpellSelectorWidget

    page_final: QWidget
    bonus_widget: StartingBonusWidget
    weapon_label_bonus_b: QLabel
    weapon_combo_bonus_b: QComboBox
    spell_label_2: QLabel
    spell_selector_2: SpellSelectorWidget


def build_wizard_pages() -> WizardPages:
    """Constructs and returns all four wizard pages and their child widgets."""
    # --- PAGE 1: Identity & Class ---
    page1 = QWidget()
    p1_layout = QVBoxLayout(page1)
    p1_layout.addWidget(QLabel("<h2>Step 1: Identity & Class</h2>"))
    p1_layout.addWidget(QLabel("<font color='#94a3b8'>Choose a unique name and profession for your adventurer.</font>"))
    p1_layout.addSpacing(10)

    p1_layout.addWidget(QLabel("<b>Character Name:</b>"))
    name_input = QLineEdit()
    name_input.setPlaceholderText("Enter a unique character name")
    p1_layout.addWidget(name_input)

    error_label = QLabel()
    error_label.setStyleSheet("color: #f87171; font-weight: bold;")
    p1_layout.addWidget(error_label)

    p1_layout.addSpacing(10)
    p1_layout.addWidget(QLabel("<b>Character Class:</b>"))
    class_combo = QComboBox()
    apply_dark_dropdown_fix(class_combo)
    for ct in ClassType:
        class_combo.addItem(ct.name.replace("_", " ").title(), ct)
    p1_layout.addWidget(class_combo)
    p1_layout.addStretch()

    # --- PAGE 2: Weapon Selection & Equipment ---
    page2 = QWidget()
    p2_layout = QVBoxLayout(page2)
    p2_layout.addWidget(QLabel("<h2>Step 2: Weapon & Combat Gear</h2>"))
    p2_layout.addWidget(QLabel("<font color='#94a3b8'>Select starting weapons and choose your equipped weapon.</font>"))
    p2_layout.addSpacing(10)

    stats_label = QLabel()
    p2_layout.addWidget(stats_label)

    weapon_selector = WeaponSelectorWidget()
    p2_layout.addWidget(weapon_selector)

    equipped_label = QLabel("<b>Equip Weapon (Required):</b>")
    equipped_combo = QComboBox()
    apply_dark_dropdown_fix(equipped_combo)
    equipped_label.setVisible(False)
    equipped_combo.setVisible(False)
    p2_layout.addWidget(equipped_label)
    p2_layout.addWidget(equipped_combo)
    p2_layout.addStretch()

    # --- PAGE 3 (Magic Users Only): Spell Selection ---
    page3 = QWidget()
    p3_layout = QVBoxLayout(page3)
    p3_layout.addWidget(QLabel("<h2>Spell Selection</h2>"))
    p3_layout.addWidget(QLabel("<font color='#94a3b8'>Select your starting magical spells.</font>"))
    p3_layout.addSpacing(10)

    spell_selector_1 = SpellSelectorWidget()
    style_sub_widgets(spell_selector_1)
    p3_layout.addWidget(QLabel("<b>Primary Spell:</b>"))
    p3_layout.addWidget(spell_selector_1)
    p3_layout.addStretch()

    # --- FINAL PAGE: Starting Bonuses ---
    page_final = QWidget()
    p_final_layout = QVBoxLayout(page_final)
    p_final_layout.addWidget(QLabel("<h2>Starting Bonuses</h2>"))
    p_final_layout.addWidget(QLabel("<font color='#94a3b8'>Choose your starting advantage or bonus feature.</font>"))
    p_final_layout.addSpacing(10)

    bonus_widget = StartingBonusWidget()
    style_sub_widgets(bonus_widget)
    p_final_layout.addWidget(bonus_widget)

    weapon_label_bonus_b = QLabel("<b>Weapon for Skill Bonus (+1):</b>")
    weapon_combo_bonus_b = QComboBox()
    apply_dark_dropdown_fix(weapon_combo_bonus_b)
    weapon_label_bonus_b.setVisible(False)
    weapon_combo_bonus_b.setVisible(False)
    p_final_layout.addWidget(weapon_label_bonus_b)
    p_final_layout.addWidget(weapon_combo_bonus_b)

    spell_selector_2 = SpellSelectorWidget()
    style_sub_widgets(spell_selector_2)
    spell_selector_2.setVisible(False)
    spell_label_2 = QLabel("<b>Secondary Spell (Bonus Option D / C):</b>")
    spell_label_2.setVisible(False)
    p_final_layout.addWidget(spell_label_2)
    p_final_layout.addWidget(spell_selector_2)
    p_final_layout.addStretch()

    return WizardPages(
        page1=page1,
        name_input=name_input,
        error_label=error_label,
        class_combo=class_combo,
        page2=page2,
        stats_label=stats_label,
        weapon_selector=weapon_selector,
        equipped_label=equipped_label,
        equipped_combo=equipped_combo,
        page3=page3,
        spell_selector_1=spell_selector_1,
        page_final=page_final,
        bonus_widget=bonus_widget,
        weapon_label_bonus_b=weapon_label_bonus_b,
        weapon_combo_bonus_b=weapon_combo_bonus_b,
        spell_label_2=spell_label_2,
        spell_selector_2=spell_selector_2,
    )