from typing import Iterable, List, Optional

from app.models.character import Character, CharacterCreationConfig, MAX_CARRIED_WEAPONS
from app.models.enums import ClassType, WeaponType
from app.services.combat_and_spell_rules import CombatAndSpellRules


class CharacterCreationRules:
    """Encapsulates class base stats, magic-user classification, weapon/bonus rules, and starting bonuses."""

    DUPLICABLE_WEAPON_TYPES: frozenset[WeaponType] = frozenset({
        WeaponType.THROWING_DAGGER,
    })

    BASE_STATS: dict[ClassType, dict[str, int]] = {
        ClassType.HERO: {"hp": 8, "mr": 1, "detrap": 0},
        ClassType.THIEF: {"hp": 6, "mr": 1, "detrap": 1},
        ClassType.WIZARD: {"hp": 4, "mr": 2, "detrap": 0},
        ClassType.WITCH_HUNTER: {"hp": 7, "mr": 2, "detrap": 0},
        ClassType.HEALER: {"hp": 4, "mr": 1, "detrap": 0},
        ClassType.PEACE_MAKER: {"hp": 6, "mr": 1, "detrap": 0},
    }

    WEAPONLESS_CLASSES: frozenset[ClassType] = frozenset({
        ClassType.PEACE_MAKER,
    })

    @classmethod
    def is_magic_user_class(cls, class_type: ClassType) -> bool:
        return class_type in Character.MAGIC_USER_CLASSES

    @classmethod
    def uses_weapon_selection(cls, class_type: ClassType) -> bool:
        """Returns False for classes that cannot select weapons."""
        return class_type not in cls.WEAPONLESS_CLASSES

    @classmethod
    def validate_weapon_selection(cls, class_type: ClassType, weapons: Iterable[WeaponType]) -> None:
        selected = list(weapons)
        if len(selected) > MAX_CARRIED_WEAPONS:
            raise ValueError(f"Characters may carry at most {MAX_CARRIED_WEAPONS} weapons.")

        allowed_weapons = CombatAndSpellRules.CLASS_WEAPON_RESTRICTIONS.get(class_type, set())
        if any(weapon not in allowed_weapons for weapon in selected):
            raise ValueError(f"{class_type.name.replace('_', ' ').title()} cannot select one or more of these weapons.")

        if any(
            weapon not in cls.DUPLICABLE_WEAPON_TYPES and selected.count(weapon) > 1
            for weapon in set(selected)
        ):
            raise ValueError("Only Throwing Daggers may be selected more than once.")

    @classmethod
    def get_effective_weapons(
        cls,
        class_type: ClassType,
        selected_weapons: Optional[Iterable[WeaponType]] = None,
    ) -> List[WeaponType]:
        """Returns a new list of effective starting weapons for the given class."""
        if class_type == ClassType.PEACE_MAKER:
            return []
        return list(selected_weapons or [])

    @classmethod
    def requires_bonus_b_weapon_choice(
        cls,
        bonus_key: Optional[str],
        effective_weapons: Iterable[WeaponType],
    ) -> bool:
        """Returns True when Option B requires picking among multiple effective weapons."""
        bonus = (bonus_key or "").lower()
        return bonus == "b" and len(list(effective_weapons)) > 1

    @classmethod
    def requires_secondary_spell(cls, class_type: ClassType, bonus_key: Optional[str]) -> bool:
        """Returns True when a magic user selects Option D, or Option C as a Peace Maker."""
        if not cls.is_magic_user_class(class_type):
            return False
        bonus = (bonus_key or "").lower()
        return bonus == "d" or (class_type == ClassType.PEACE_MAKER and bonus == "c")

    @classmethod
    def initialize_character_stats(cls, character: Character, class_type: ClassType) -> None:
        stats = cls.BASE_STATS.get(class_type, {"hp": 6, "mr": 1, "detrap": 0})
        character.max_hp = stats["hp"]
        character.current_hp = stats["hp"]
        character.magic_resistance = stats["mr"]
        character.detrap_skill = stats["detrap"]

    @classmethod
    def apply_starting_bonuses(cls, character: Character, config: CharacterCreationConfig) -> None:
        bonus = config.bonus_option.lower()

        if bonus == "a":
            character.max_hp += 1
            character.current_hp += 1
        elif bonus == "b":
            if character.class_type == ClassType.PEACE_MAKER:
                character.magic_resistance += 1
            elif (
                config.bonus_weapon_index is not None
                and 0 <= config.bonus_weapon_index < len(character.weapons)
            ):
                character.weapons[config.bonus_weapon_index].skill_bonus += 1
            elif len(character.weapons) == 1:
                character.weapons[0].skill_bonus += 1
            elif len(character.weapons) > 1 and config.bonus_weapon_target:
                matched = False
                for w in character.weapons:
                    if w.name == config.bonus_weapon_target:
                        w.skill_bonus += 1
                        matched = True
                        break
                if not matched and character.weapons:
                    character.weapons[0].skill_bonus += 1
            elif character.weapons:
                character.weapons[0].skill_bonus += 1
        elif bonus == "c":
            if character.class_type in {ClassType.HERO, ClassType.WITCH_HUNTER, ClassType.HEALER}:
                character.magic_resistance += 1
            elif character.class_type == ClassType.THIEF:
                character.detrap_skill += 1
            elif character.class_type == ClassType.WIZARD:
                character.magic_resistance += 1
            elif character.class_type == ClassType.PEACE_MAKER and config.secondary_spell:
                if config.secondary_spell not in character.spells:
                    character.spells.append(config.secondary_spell)
        elif bonus == "d":
            if character.is_magic_user and config.secondary_spell:
                if config.secondary_spell not in character.spells:
                    character.spells.append(config.secondary_spell)