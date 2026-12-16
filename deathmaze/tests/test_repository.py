import json
import pytest
from pathlib import Path
from app.models.character import Character, CharacterCreationConfig, Weapon
from app.models.enums import ClassType, WeaponType, WeaponType
from app.services.repository import JsonCharacterRepository
from app.services.character_manager import CharacterManager


def test_json_repository_crud(tmp_path: Path):
    """Test saving, retrieving, listing, and deleting characters via JsonCharacterRepository."""
    repo = JsonCharacterRepository(storage_dir=tmp_path)
    manager = CharacterManager(repo)

    # Create character via config
    config = CharacterCreationConfig(
        name="Valeria",
        class_type=ClassType.THIEF,
        selected_weapons=[WeaponType.SWORD],
        equipped_weapon=WeaponType.SWORD
    )
    hero = manager.create_character_from_config(config)
    assert manager.get_character("Valeria") is not None

    # Retrieve and check attributes
    fetched = repo.get_by_name("Valeria")
    assert fetched.name == "Valeria"
    assert fetched.class_type == ClassType.THIEF
    assert fetched.max_hp == 7 # base class HP and +1 Max HP health addition from option (a)

    # List all
    all_chars = repo.list_all()
    assert len(all_chars) == 1
    assert all_chars[0].name == "Valeria"

    # Delete
    success = repo.delete("Valeria")
    assert success is True
    assert repo.get_by_name("Valeria") is None
    assert len(repo.list_all()) == 0


def test_repository_migrates_legacy_characters_to_two_weapons(tmp_path: Path):
    repo = JsonCharacterRepository(storage_dir=tmp_path)
    path = tmp_path / "LegacyWizard.json"
    path.write_text(
        json.dumps(
            {
                "name": "LegacyWizard",
                "class_type": "WIZARD",
                "weapons": [
                    {"name": "DAGGER"},
                    {"name": "THROWING_DAGGER"},
                    {"name": "THROWING_DAGGER"},
                ],
                "equipped_weapon_index": 2,
            }
        ),
        encoding="utf-8",
    )

    character = repo.get_by_name("LegacyWizard")

    assert [weapon.name for weapon in character.weapons] == [
        WeaponType.DAGGER,
        WeaponType.THROWING_DAGGER,
    ]
    assert character.equipped_weapon_index == 0
    with path.open(encoding="utf-8") as file:
        saved = json.load(file)
    assert len(saved["weapons"]) == 2
    assert saved["equipped_weapon_index"] == 0


def test_repository_rejects_saving_more_than_two_weapons(tmp_path: Path):
    repo = JsonCharacterRepository(storage_dir=tmp_path)
    character = Character(
        name="Overloaded",
        class_type=ClassType.HERO,
        weapons=[
            Weapon(name=WeaponType.DAGGER),
            Weapon(name=WeaponType.THROWING_DAGGER),
            Weapon(name=WeaponType.THROWING_DAGGER),
        ],
    )

    with pytest.raises(ValueError, match="at most 2 weapons"):
        repo.save(character)