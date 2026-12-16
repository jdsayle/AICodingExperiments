from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox
import pytest

from app.models.enums import ClassType, WeaponType
from app.services.character_creation_rules import CharacterCreationRules
from app.services.character_manager import CharacterManager
from app.services.repository import JsonCharacterRepository
from views.widgets.create_character_tab import CreateCharacterTab
from views.widgets.weapon_selector import WeaponSelectorWidget


@pytest.fixture
def character_tab(qtbot, tmp_path):
    repo = JsonCharacterRepository(storage_dir=tmp_path / "chars")
    manager = CharacterManager(repo)
    tab = CreateCharacterTab(manager)
    qtbot.addWidget(tab)
    tab.show()
    return tab, manager


def test_weapon_selector_offers_two_throwing_daggers_except_for_peace_maker(qtbot):
    selector = WeaponSelectorWidget()
    qtbot.addWidget(selector)

    for class_type in ClassType:
        selector.set_class(class_type)
        throwing_dagger_options = [
            checkbox.text()
            for checkbox in selector.checkboxes
            if checkbox.property("weapon_type") == WeaponType.THROWING_DAGGER
        ]
        if class_type == ClassType.PEACE_MAKER:
            assert throwing_dagger_options == []
        else:
            assert throwing_dagger_options == ["Throwing Dagger 1", "Throwing Dagger 2"]


def test_weapon_selector_allows_two_throwing_daggers_but_caps_selection_at_two(qtbot):
    selector = WeaponSelectorWidget()
    qtbot.addWidget(selector)
    selector.set_class(ClassType.HERO)

    dagger_options = [
        checkbox for checkbox in selector.checkboxes
        if checkbox.property("weapon_type") == WeaponType.THROWING_DAGGER
    ]
    other_option = next(
        checkbox for checkbox in selector.checkboxes
        if checkbox.property("weapon_type") == WeaponType.DAGGER
    )

    dagger_options[0].setChecked(True)
    dagger_options[1].setChecked(True)

    assert selector.get_selected_weapons() == [
        WeaponType.THROWING_DAGGER,
        WeaponType.THROWING_DAGGER,
    ]
    assert not other_option.isEnabled()


def test_duplicate_weapon_combo_entries_are_numbered():
    combo = QComboBox()

    CreateCharacterTab._populate_weapon_combo(
        combo,
        [WeaponType.THROWING_DAGGER, WeaponType.THROWING_DAGGER],
    )

    assert [combo.itemText(index) for index in range(combo.count())] == [
        "Throwing Dagger 1",
        "Throwing Dagger 2",
    ]


def test_step2_displays_base_stats_from_character_creation_rules(qtbot, character_tab):
    """Verify advancing to Step 2 shows base stats matching CharacterCreationRules."""
    tab, _ = character_tab

    qtbot.keyClicks(tab.name_input, "Lyra")
    thief_idx = tab.class_combo.findData(ClassType.THIEF)
    tab.class_combo.setCurrentIndex(thief_idx)

    qtbot.mouseClick(tab.btn_next, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page2

    expected = CharacterCreationRules.BASE_STATS[ClassType.THIEF]
    stats_text = tab.stats_label.text()
    assert f"HP: {expected['hp']}" in stats_text
    assert f"Magic Resistance: {expected['mr']}" in stats_text
    assert f"Detrap Skill: {expected['detrap']}" in stats_text


def test_step_navigation_keeps_footer_controls_in_sync(qtbot, character_tab):
    tab, _ = character_tab

    qtbot.keyClicks(tab.name_input, "Gideon")
    hero_index = tab.class_combo.findData(ClassType.HERO)
    tab.class_combo.setCurrentIndex(hero_index)

    assert not tab.btn_back.isVisible()
    assert tab.btn_next.isVisible()
    assert not tab.btn_save.isVisible()

    qtbot.mouseClick(tab.btn_next, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page2
    assert tab.btn_back.isVisible()
    assert tab.btn_next.isVisible()
    assert not tab.btn_save.isVisible()

    for checkbox in tab.weapon_selector.findChildren(QCheckBox):
        if checkbox.text().lower() == "sword":
            checkbox.setChecked(True)
            break
    assert tab.btn_next.isEnabled()

    qtbot.mouseClick(tab.btn_next, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page_final
    assert tab.btn_back.isVisible()
    assert not tab.btn_next.isVisible()
    assert tab.btn_save.isVisible()

    qtbot.mouseClick(tab.btn_back, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page2
    assert tab.btn_back.isVisible()
    assert tab.btn_next.isVisible()
    assert not tab.btn_save.isVisible()

    qtbot.mouseClick(tab.btn_back, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page1
    assert not tab.btn_back.isVisible()
    assert tab.btn_next.isVisible()
    assert not tab.btn_save.isVisible()


def test_full_character_creation_wizard_flow(qtbot, character_tab):
    """Simulate a complete multi-step wizard walkthrough and verify character creation."""
    tab, manager = character_tab

    # --- STEP 1: Identity & Class ---
    qtbot.keyClicks(tab.name_input, "Gideon")
    hero_index = tab.class_combo.findData(ClassType.HERO)
    tab.class_combo.setCurrentIndex(hero_index)

    qtbot.mouseClick(tab.btn_next, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page2

    # --- STEP 2: Weapons & Equipment ---
    for chk in tab.weapon_selector.findChildren(QCheckBox):
        if chk.text().lower() == "sword":
            chk.setChecked(True)
            break

    tab._on_weapon_selection_changed()
    assert tab.btn_next.isEnabled()

    qtbot.mouseClick(tab.btn_next, Qt.LeftButton)
    assert tab.stack.currentWidget() == tab.page_final

    # --- FINAL STEP: Save & Recruit ---
    created_names = []
    tab.character_created.connect(lambda name: created_names.append(name))

    qtbot.mouseClick(tab.btn_save, Qt.LeftButton)

    assert "Gideon" in created_names
    saved_char = manager.get_character("Gideon")
    assert saved_char is not None
    assert saved_char.class_type == ClassType.HERO
    # Base Hero HP + default Option A (+1)
    assert saved_char.max_hp == CharacterCreationRules.BASE_STATS[ClassType.HERO]["hp"] + 1