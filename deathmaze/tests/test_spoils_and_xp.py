import pytest
from PySide6.QtWidgets import QPushButton, QLabel
from app.models.character import Character, Item
from app.models.enums import ClassType, ItemType
from app.services.character_manager import CharacterManager
from app.services.party_rules import PartyRules
from app.services.repository import JsonCharacterRepository
from views.main_window import MainWindow
from views.widgets.character_card import CharacterCardWidget
from views.widgets.character_inspector import CharacterInspectorWidget

ALLOWED_GEM_VALUES = [1, 5, 10, 15, 20, 25, 35, 50, 75, 100, 150]


def make_pc(
    name: str,
    class_type: ClassType = ClassType.HERO,
    hp: int = 8,
    current_hp: int | None = None,
    magic_wounds: int = 0,
    level: int = 1,
    in_party: bool = True,
    alive: bool = True,
    fortune: int = 0,
    experience: int = 0,
    combat_xp: int = 0,
    items: list[Item] | None = None,
) -> Character:
    c = Character(name=name, class_type=class_type)
    c.level = level
    c.max_hp = hp
    c.current_hp = hp if current_hp is None else current_hp
    c.magic_wounds = magic_wounds
    c.is_in_party = in_party
    c.is_alive = alive
    c.fortune = fortune
    c.experience = experience
    c.combat_xp = combat_xp
    c.items = list(items) if items is not None else []
    c.is_npc = False
    return c


def test_allowed_gem_values_and_decrement_before_leaving_maze():
    assert ALLOWED_GEM_VALUES == [1, 5, 10, 15, 20, 25, 35, 50, 75, 100, 150]

    # Invalid gem value should be rejected
    with pytest.raises(ValueError):
        PartyRules.validate_gem_value(42)

    # Add valid gems and bezants to party spoils
    spoils = PartyRules.create_spoils_pool(bezants=30, gems=[25, 100, 25])
    assert PartyRules.gem_count(spoils) == 3
    assert PartyRules.total_spoils_value(spoils) == 180  # 30 + (25 + 100 + 25)

    # Decrement/remove a 25-bezant gem during gameplay before leaving the maze
    PartyRules.remove_gem(spoils, 25)
    assert PartyRules.gem_count(spoils) == 2
    assert PartyRules.total_spoils_value(spoils) == 155  # 30 + (100 + 25)


def test_combat_xp_splits_rounded_down_among_living_active_pcs_only():
    alive_pc_1 = make_pc("Conan", ClassType.HERO, hp=8, current_hp=5, in_party=True, alive=True, combat_xp=10)
    alive_pc_2 = make_pc("Valeria", ClassType.THIEF, hp=6, current_hp=6, in_party=True, alive=True, combat_xp=0)
    dead_pc = make_pc("Fallen", ClassType.HERO, hp=8, current_hp=0, in_party=True, alive=False, combat_xp=5)
    tavern_pc = make_pc("Aldric", ClassType.WIZARD, hp=6, current_hp=6, in_party=False, alive=True, combat_xp=0)
    charmed_npc = PartyRules.create_charmed_npc([alive_pc_1], "Charmed Goblin", 3, 3, 1, [])

    recipients = PartyRules.award_combat_xp(
        [alive_pc_1, alive_pc_2, dead_pc, tavern_pc, charmed_npc],
        total_xp=25,  # 25 // 2 = 12 each among the 2 living active PCs
    )

    assert [c.name for c in recipients] == ["Conan", "Valeria"]
    assert alive_pc_1.combat_xp == 22  # 10 + 12
    assert alive_pc_2.combat_xp == 12  # 0 + 12
    assert dead_pc.combat_xp == 5
    assert tavern_pc.combat_xp == 0
    assert charmed_npc.combat_xp == 0


def test_leave_maze_converts_spoils_to_fortune_saves_xp_resets_hp_rings_and_wipes_dead_pc():
    spent_ring = Item(
        name="Sleep Ring",
        item_type=ItemType.MAGIC_RING,
        effect="Remove Monster",
        uses_remaining=0,
        used_this_game=True,
    )
    conan = make_pc(
        "Conan",
        ClassType.WIZARD,
        hp=8,
        current_hp=4,
        magic_wounds=2,
        in_party=True,
        alive=True,
        fortune=50,
        experience=100,
        combat_xp=30,
        items=[spent_ring],
    )
    valeria = make_pc(
        "Valeria",
        ClassType.THIEF,
        hp=6,
        current_hp=3,
        magic_wounds=0,
        in_party=True,
        alive=True,
        fortune=20,
        experience=40,
        combat_xp=25,
    )
    dead_hero = make_pc(
        "Bran",
        ClassType.HERO,
        hp=8,
        current_hp=0,
        magic_wounds=0,
        in_party=True,
        alive=False,
        fortune=300,
        experience=500,
        combat_xp=40,
    )
    npc = PartyRules.create_charmed_npc([conan], "Charmed Orc", 4, 4, 2, [])

    # Total spoils = 25 + (50 + 75) = 150 -> divided among 2 surviving PCs = 75 each
    spoils = PartyRules.create_spoils_pool(bezants=25, gems=[50, 75])

    PartyRules.leave_maze_with_spoils([conan, valeria, dead_hero, npc], spoils)

    # Surviving PCs: Fortune gets equal share of spoils; Experience gets combat_xp; combat_xp resets
    assert conan.fortune == 125  # 50 + 75
    assert conan.experience == 130  # 100 + 30
    assert conan.combat_xp == 0
    assert conan.current_hp == conan.max_hp
    assert conan.magic_wounds == 0
    assert spent_ring.used_this_game is False
    assert spent_ring.uses_remaining == 1

    assert valeria.fortune == 95  # 20 + 75
    assert valeria.experience == 65  # 40 + 25
    assert valeria.combat_xp == 0
    assert valeria.current_hp == valeria.max_hp
    assert valeria.magic_wounds == 0

    # Dead PC loses all Fortune, Experience, and Combat XP
    assert dead_hero.fortune == 0
    assert dead_hero.experience == 0
    assert dead_hero.combat_xp == 0

    # Charmed NPC removed as usual
    assert npc.is_in_party is False

    # Spoils pool cleared after cashing in
    assert spoils["bezants"] == 0
    assert spoils["gems"] == []


def test_repository_persists_fortune_experience_combat_xp_and_is_alive(tmp_path):
    repo = JsonCharacterRepository(storage_dir=tmp_path / "chars")
    pc = make_pc(
        "Conan",
        ClassType.HERO,
        hp=8,
        current_hp=6,
        in_party=True,
        alive=True,
        fortune=140,
        experience=95,
        combat_xp=35,
    )
    repo.save(pc)

    loaded = repo.get_by_name("Conan")
    assert loaded is not None
    assert loaded.fortune == 140
    assert loaded.experience == 95
    assert loaded.combat_xp == 35
    assert loaded.is_alive is True


def test_dashboard_treasure_xp_button_card_labels_and_inspector_labels(qtbot, tmp_path):
    repo = JsonCharacterRepository(storage_dir=tmp_path / "chars")
    manager = CharacterManager(repo)

    pc = make_pc(
        "Conan",
        ClassType.HERO,
        hp=8,
        current_hp=8,
        level=2,
        in_party=True,
        alive=True,
        fortune=120,
        experience=85,
        combat_xp=15,
    )
    repo.save(pc)

    win = MainWindow(manager)
    qtbot.addWidget(win)
    win.show()

    # Dashboard top bar/summary strip exposes "Treasure" and an "XP" button
    all_labels = [lbl.text() for lbl in win.findChildren(QLabel)]
    assert any("Treasure" in text for text in all_labels)

    xp_btns = [btn for btn in win.findChildren(QPushButton) if btn.text() == "XP"]
    assert len(xp_btns) == 1

    # Character Card shows Combat XP, Fortune, and Level, replacing placeholder XP
    card = CharacterCardWidget(pc)
    qtbot.addWidget(card)
    card_texts = [lbl.text() for lbl in card.findChildren(QLabel)]
    combined_card_text = " ".join(card_texts)
    assert "Level" in combined_card_text
    assert "Combat XP" in combined_card_text
    ### There's no need to record the players FORTUNE on the basic Active Party card. 
    ### Players FORTUNE is accumulated welath and therefore needs to be on Detailed Character Sheet.
    
    # assert "Fortune" in combined_card_text
    assert not any(">XP:<" in text or "<b>XP:</b>" in text for text in card_texts)

    # Detailed Inspector shows Fortune, Experience, and Combat XP
    inspector = CharacterInspectorWidget(manager)
    qtbot.addWidget(inspector)
    inspector.set_character(pc)

    inspector_texts = [lbl.text() for lbl in inspector.findChildren(QLabel)]
    assert any("Fortune" in text for text in inspector_texts)
    assert any("Experience" in text for text in inspector_texts)
    assert any("Combat XP" in text for text in inspector_texts)