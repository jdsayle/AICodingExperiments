from app.models.enums import ClassType
from app.services.character_manager import CharacterManager
from app.services.repository import JsonCharacterRepository
from views.main_window import MainWindow, PartyTreasureAndXpStrip


def test_gem_dropdown_uses_high_contrast_popup_styles(qtbot):
    strip = PartyTreasureAndXpStrip()
    qtbot.addWidget(strip)

    popup_stylesheet = strip.gem_value_combo.view().styleSheet()
    assert "selection-background-color: #56677e;" in popup_stylesheet
    assert "selection-color: #f8fafc;" in popup_stylesheet


def test_inspector_updates_when_clicking_another_active_party_member(qtbot, tmp_path):
    """Clicking another active PC or Charmed NPC while on Detailed Inspector updates the sheet."""
    from app.models.character import Character, Item
    from app.models.enums import ItemType
    from app.services.party_rules import PartyRules

    repo = JsonCharacterRepository(storage_dir=tmp_path / "chars")
    mgr = CharacterManager(repo)

    conan = Character(name="Conan", class_type=ClassType.HERO)
    conan.max_hp = 8
    conan.current_hp = 8
    conan.is_in_party = True
    conan.items = [Item(name="Healing", item_type=ItemType.POTION, effect="Heals 1d6", uses_remaining=1)]
    repo.save(conan)

    valeria = Character(name="Valeria", class_type=ClassType.THIEF)
    valeria.max_hp = 6
    valeria.current_hp = 6
    valeria.is_in_party = True
    valeria.items = [Item(name="Mustard", item_type=ItemType.SPICE, effect="Distracts", uses_remaining=2)]
    repo.save(valeria)

    npc = PartyRules.create_charmed_npc(
        mgr.list_characters(),
        name="Charmed Goblin",
        current_hp=4,
        max_hp=4,
        combat_strength=2,
        weapon_types=[],
    )
    repo.save(npc)

    window = MainWindow(mgr)
    qtbot.addWidget(window)
    window.show()

    # Open Detailed Inspector for Conan
    window._inspect_character_by_name("Conan")
    assert window.tabs.currentIndex() == 1
    assert window.inspector_widget.current_character is not None
    assert window.inspector_widget.current_character.name == "Conan"

    # Click Valeria in active_list -> inspector updates to Valeria
    for row in range(window.sidebar.active_list.count()):
        item = window.sidebar.active_list.item(row)
        if item.data(256) == "Valeria":  # Qt.UserRole == 256
            window.sidebar.active_list.itemClicked.emit(item)
            break

    assert window.tabs.currentIndex() == 1
    assert window.inspector_widget.current_character is not None
    assert window.inspector_widget.current_character.name == "Valeria"

    # Click Charmed Goblin in active_list -> inspector updates to Charmed Goblin
    for row in range(window.sidebar.active_list.count()):
        item = window.sidebar.active_list.item(row)
        if item.data(256) == "Charmed Goblin":
            window.sidebar.active_list.itemClicked.emit(item)
            break

    assert window.tabs.currentIndex() == 1
    assert window.inspector_widget.current_character is not None
    assert window.inspector_widget.current_character.name == "Charmed Goblin"


def test_inspector_clicking_already_inspected_character_keeps_current(qtbot, tmp_path, monkeypatch):
    """Clicking the character already displayed in Detailed Inspector keeps them without resetting."""
    from PySide6.QtCore import Qt
    from app.models.character import Character

    repo = JsonCharacterRepository(storage_dir=tmp_path / "chars")
    mgr = CharacterManager(repo)

    conan = Character(name="Conan", class_type=ClassType.HERO)
    conan.max_hp = 8
    conan.current_hp = 8
    conan.is_in_party = True
    repo.save(conan)

    window = MainWindow(mgr)
    qtbot.addWidget(window)
    window.show()

    window._inspect_character_by_name("Conan")
    assert window.tabs.currentIndex() == 1
    assert window.inspector_widget.current_character is not None
    assert window.inspector_widget.current_character.name == "Conan"

    set_char_calls = []
    orig_set_char = window.inspector_widget.set_character

    def _wrapped_set_char(char):
        set_char_calls.append(getattr(char, "name", None))
        return orig_set_char(char)

    monkeypatch.setattr(window.inspector_widget, "set_character", _wrapped_set_char)

    for row in range(window.sidebar.active_list.count()):
        item = window.sidebar.active_list.item(row)
        if item.data(Qt.UserRole) == "Conan":
            window.sidebar.active_list.itemClicked.emit(item)
            break

    assert set_char_calls == []
    assert window.inspector_widget.current_character is not None
    assert window.inspector_widget.current_character.name == "Conan"
    assert window.tabs.currentIndex() == 1