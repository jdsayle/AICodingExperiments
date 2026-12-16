from pathlib import Path
import pytest

from app.models.character import Character, CharacterCreationConfig, Spell, Weapon
from app.models.enums import ClassType, WeaponType
from app.services.character_creation_rules import CharacterCreationRules
from app.services.character_manager import CharacterManager
from app.services.repository import JsonCharacterRepository


@pytest.fixture
def manager(tmp_path: Path) -> CharacterManager:
    repo = JsonCharacterRepository(storage_dir=tmp_path)
    return CharacterManager(repo)


def test_base_stats_and_magic_user_classification():
    """Verify CharacterCreationRules base stats lookup and magic-user class checks."""
    assert CharacterCreationRules.BASE_STATS[ClassType.HERO]["hp"] == 8
    assert CharacterCreationRules.BASE_STATS[ClassType.THIEF]["detrap"] == 1
    assert CharacterCreationRules.BASE_STATS[ClassType.WIZARD]["mr"] == 2

    assert CharacterCreationRules.is_magic_user_class(ClassType.WIZARD) is True
    assert CharacterCreationRules.is_magic_user_class(ClassType.PEACE_MAKER) is True
    assert CharacterCreationRules.is_magic_user_class(ClassType.HERO) is False
    assert CharacterCreationRules.is_magic_user_class(ClassType.THIEF) is False


def test_weapon_and_bonus_rule_helpers():
    """Verify weapon selection, effective weapon lists, Option B choice, and secondary spell rules."""
    assert CharacterCreationRules.uses_weapon_selection(ClassType.HERO) is True
    assert CharacterCreationRules.uses_weapon_selection(ClassType.HEALER) is True
    assert CharacterCreationRules.uses_weapon_selection(ClassType.PEACE_MAKER) is False

    raw_weapons = [WeaponType.SWORD, WeaponType.AXE]
    hero_weapons = CharacterCreationRules.get_effective_weapons(ClassType.HERO, raw_weapons)
    assert hero_weapons == [WeaponType.SWORD, WeaponType.AXE]
    assert hero_weapons is not raw_weapons
    hero_weapons.append(WeaponType.DAGGER)
    assert raw_weapons == [WeaponType.SWORD, WeaponType.AXE]

    healer_weapons = [WeaponType.DAGGER, WeaponType.THROWING_DAGGER]
    assert CharacterCreationRules.get_effective_weapons(ClassType.HEALER, healer_weapons) == healer_weapons
    assert CharacterCreationRules.get_effective_weapons(ClassType.PEACE_MAKER, raw_weapons) == []

    assert CharacterCreationRules.requires_bonus_b_weapon_choice("b", [WeaponType.SWORD, WeaponType.AXE]) is True
    assert CharacterCreationRules.requires_bonus_b_weapon_choice("b", [WeaponType.SWORD]) is False
    assert CharacterCreationRules.requires_bonus_b_weapon_choice("a", [WeaponType.SWORD, WeaponType.AXE]) is False

    assert CharacterCreationRules.requires_secondary_spell(ClassType.WIZARD, "d") is True
    assert CharacterCreationRules.requires_secondary_spell(ClassType.WIZARD, "c") is False
    assert CharacterCreationRules.requires_secondary_spell(ClassType.PEACE_MAKER, "c") is True
    assert CharacterCreationRules.requires_secondary_spell(ClassType.PEACE_MAKER, "d") is True
    assert CharacterCreationRules.requires_secondary_spell(ClassType.HERO, "d") is False


def test_initialize_stats_and_starting_bonuses_directly():
    """Verify CharacterCreationRules stat initialization and bonus options."""
    fighter = Character(name="Boros", class_type=ClassType.HERO)
    fighter.weapons = [
        Weapon(name=WeaponType.SWORD),
        Weapon(name=WeaponType.AXE),
    ]
    CharacterCreationRules.initialize_character_stats(fighter, ClassType.HERO)
    assert fighter.max_hp == 8
    assert fighter.current_hp == 8

    bonus_b_cfg = CharacterCreationConfig(
        name="Boros",
        class_type=ClassType.HERO,
        bonus_option="b",
        bonus_weapon_target=WeaponType.AXE,
    )
    CharacterCreationRules.apply_starting_bonuses(fighter, bonus_b_cfg)
    assert fighter.weapons[1].skill_bonus == 1
    assert fighter.weapons[0].skill_bonus == 0


def test_starting_bonus_targets_second_duplicate_weapon_instance():
    character = Character(
        name="Twin Daggers",
        class_type=ClassType.HERO,
        weapons=[
            Weapon(name=WeaponType.THROWING_DAGGER),
            Weapon(name=WeaponType.THROWING_DAGGER),
        ],
    )
    config = CharacterCreationConfig(
        name=character.name,
        class_type=character.class_type,
        selected_weapons=[WeaponType.THROWING_DAGGER, WeaponType.THROWING_DAGGER],
        bonus_option="b",
        bonus_weapon_target=WeaponType.THROWING_DAGGER,
        bonus_weapon_index=1,
    )

    CharacterCreationRules.apply_starting_bonuses(character, config)

    assert [weapon.skill_bonus for weapon in character.weapons] == [0, 1]


def test_create_hero_with_bonus_a(manager: CharacterManager):
    """Verify Hero creation with Option A (+1 HP) using configuration object."""
    config = CharacterCreationConfig(
        name="Sir Boros",
        class_type=ClassType.HERO,
        selected_weapons=[WeaponType.SWORD],
        equipped_weapon=WeaponType.SWORD,
        bonus_option="a",
    )

    char = manager.create_character_from_config(config)

    assert char.name == "Sir Boros"
    assert char.class_type == ClassType.HERO
    assert char.max_hp == CharacterCreationRules.BASE_STATS[ClassType.HERO]["hp"] + 1
    assert char.current_hp == char.max_hp
    assert len(char.weapons) == 1
    assert char.weapons[0].name == WeaponType.SWORD


def test_create_wizard_with_spells_and_bonus(manager: CharacterManager):
    """Verify Wizard creation with primary/secondary spells and bonus option D."""
    primary = Spell(
        name="Blast",
        cost=1,
        is_combat_spell=True,
        description="Test",
        allowed_classes=[ClassType.WIZARD],
    )
    secondary = Spell(
        name="Heal",
        cost=2,
        is_combat_spell=False,
        description="Test",
        allowed_classes=[ClassType.WIZARD],
    )

    config = CharacterCreationConfig(
        name="Elminster",
        class_type=ClassType.WIZARD,
        selected_weapons=[WeaponType.DAGGER],
        equipped_weapon=WeaponType.DAGGER,
        primary_spell=primary,
        secondary_spell=secondary,
        bonus_option="d",
    )

    char = manager.create_character_from_config(config)

    assert char.name == "Elminster"
    assert char.class_type == ClassType.WIZARD
    assert char.max_hp == CharacterCreationRules.BASE_STATS[ClassType.WIZARD]["hp"]
    assert primary in char.spells
    assert secondary in char.spells