from datetime import datetime
from typing import List, Optional, Tuple
from app.models.character import Character, Weapon, CharacterCreationConfig
from app.services.repository import BaseCharacterRepository
from app.services.rules_engine import RulesEngine
from app.services.character_creation_rules import CharacterCreationRules


MAX_ACTIVE_PCS = 6
MAX_ACTIVE_NPCS = 8
MAX_TOTAL_PARTY = 9


class CharacterManager:
    """High-level service coordinating character lifecycles, persistence, and rule enforcement."""

    def __init__(self, repository: BaseCharacterRepository):
        self.repository = repository

    def create_character_from_config(self, config: CharacterCreationConfig) -> Character:
        """Orchestrates secure character creation using RulesEngine and the repository."""
        existing = self.repository.get_by_name(config.name)
        if existing:
            raise ValueError(f"Character with name '{config.name}' already exists. Names must be unique.")

        CharacterCreationRules.validate_weapon_selection(config.class_type, config.selected_weapons)
        character = Character(
            name=config.name,
            class_type=config.class_type,
            created_date=datetime.now().strftime("%Y-%m-%d"),
            is_in_party=False,
        )

        RulesEngine.initialize_character_stats(character, config.class_type)

        character.weapons.extend(Weapon(name=w_type) for w_type in config.selected_weapons)
        if character.weapons:
            if config.equipped_weapon_index is not None and 0 <= config.equipped_weapon_index < len(character.weapons):
                character.equipped_weapon_index = config.equipped_weapon_index
            elif config.equipped_weapon is not None:
                for idx, weapon in enumerate(character.weapons):
                    if weapon.name == config.equipped_weapon:
                        character.equipped_weapon_index = idx
                        break

        RulesEngine.apply_starting_bonuses(character, config)

        if character.is_magic_user and config.primary_spell:
            if config.primary_spell not in character.spells:
                character.spells.append(config.primary_spell)

        all_chars = self.repository.list_all()
        active_pcs = [
            c for c in all_chars
            if c.is_in_party and not c.is_npc and c.is_alive and not c.is_retired
        ]
        active_total = [c for c in all_chars if getattr(c, "is_in_party", False)]

        if (
            not character.is_npc
            and len(active_pcs) < MAX_ACTIVE_PCS
            and len(active_total) < MAX_TOTAL_PARTY
        ):
            slot = self.find_next_open_slot(all_chars, exclude_name=character.name)
            if slot is not None:
                character.is_in_party = True
                character.combat_row, character.combat_col = slot

        self.repository.save(character)
        return character

    def get_character(self, name: str) -> Optional[Character]:
        return self.repository.get_by_name(name)

    def list_characters(self) -> List[Character]:
        return self.repository.list_all()

    def get_active_party(self) -> List[Character]:
        return [c for c in self.repository.list_all() if getattr(c, "is_in_party", False)]

    def find_next_open_slot(
        self,
        characters: Optional[List[Character]] = None,
        exclude_name: Optional[str] = None,
    ) -> Optional[Tuple[int, int]]:
        chars = characters if characters is not None else self.repository.list_all()
        occupied = {
            (c.combat_row, c.combat_col)
            for c in chars
            if getattr(c, "is_in_party", False)
            and c.name != exclude_name
            and 0 <= getattr(c, "combat_row", -1) < 3
            and 0 <= getattr(c, "combat_col", -1) < 3
        }
        for row in range(3):
            for col in range(3):
                if (row, col) not in occupied:
                    return (row, col)
        return None

    def ensure_valid_slot(self, char: Character, characters: Optional[List[Character]] = None) -> None:
        if not (0 <= getattr(char, "combat_row", -1) < 3 and 0 <= getattr(char, "combat_col", -1) < 3):
            slot = self.find_next_open_slot(characters, exclude_name=char.name)
            if slot is not None:
                char.combat_row, char.combat_col = slot

    def can_add_character_to_party(self, char: Character) -> Tuple[bool, str]:
        if getattr(char, "is_in_party", False):
            return True, ""

        active_party = self.get_active_party()
        if len(active_party) >= MAX_TOTAL_PARTY:
            return False, f"The party is full (maximum of {MAX_TOTAL_PARTY} total active party members)."

        if char.is_npc:
            active_npcs = [c for c in active_party if c.is_npc]
            if len(active_npcs) >= MAX_ACTIVE_NPCS:
                return False, f"Maximum of {MAX_ACTIVE_NPCS} charmed/NPC party members reached."
        else:
            active_pcs = [c for c in active_party if not c.is_npc]
            if len(active_pcs) >= MAX_ACTIVE_PCS:
                return False, f"Maximum of {MAX_ACTIVE_PCS} active player characters (PCs) reached."

        if self.find_next_open_slot(active_party, exclude_name=char.name) is None:
            return False, "No open tactical grid slots remain."

        return True, ""

    def add_to_party(self, name: str) -> None:
        """Recruits character into ACTIVE party while enforcing PC, NPC, total, and slot rules."""
        char = self.repository.get_by_name(name)
        if not char:
            raise ValueError(f"Character '{name}' not found.")

        allowed, reason = self.can_add_character_to_party(char)
        if not allowed:
            raise ValueError(reason)

        active_party = self.get_active_party()
        slot = self.find_next_open_slot(active_party, exclude_name=char.name)
        if slot is None:
            raise ValueError("No open tactical grid slots remain.")

        char.is_in_party = True
        char.combat_row, char.combat_col = slot
        self.repository.save(char)

    def add_charmed_npc(self, npc: Character) -> None:
        """Validates and saves a newly created charmed NPC into an open party slot."""
        allowed, reason = self.can_add_character_to_party(npc)
        if not allowed:
            raise ValueError(reason)

        active_party = self.get_active_party()
        slot = self.find_next_open_slot(active_party, exclude_name=npc.name)
        if slot is None:
            raise ValueError("No open tactical grid slots remain.")

        npc.is_npc = True
        npc.is_in_party = True
        npc.combat_row, npc.combat_col = slot
        self.repository.save(npc)

    def get_last_pc_dismissal_warning(self, char_name: str) -> Optional[str]:
        """Returns a warning message if moving `char_name` would remove the last active PC while NPCs are present."""
        char = self.repository.get_by_name(char_name)
        if not char or char.is_npc or not getattr(char, "is_in_party", False):
            return None

        active_party = self.get_active_party()
        remaining_pcs = [c for c in active_party if not c.is_npc and c.name != char.name]
        active_npcs = [c for c in active_party if c.is_npc]

        if len(remaining_pcs) == 0 and len(active_npcs) > 0:
            return (
                f"If {char.name} returns to the town, all charmed monsters will leave as well. "
                f"Do you still want {char.name} to return to town?"
            )
        return None

    def remove_from_party(self, name: str, *, dismiss_charmed_if_last_pc: bool = False) -> List[str]:
        """Returns character from ACTIVE party to TAVERN/TOWN. Returns names of any removed charmed NPCs."""
        char = self.repository.get_by_name(name)
        if not char:
            raise ValueError(f"Character '{name}' not found.")

        if getattr(char, "is_npc", False):
            raise ValueError("Charmed Monsters cannot be sent to Town.")

        removed_npc_names: List[str] = []
        if dismiss_charmed_if_last_pc:
            active_party = self.get_active_party()
            remaining_pcs = [c for c in active_party if not c.is_npc and c.name != char.name]
            if len(remaining_pcs) == 0:
                for npc in [c for c in active_party if c.is_npc]:
                    self.repository.delete(npc.name)
                    removed_npc_names.append(npc.name)

        char.is_in_party = False
        self.repository.save(char)
        return removed_npc_names

    def swap_positions(self, name_a: str, name_b: str) -> None:
        char_a = self.repository.get_by_name(name_a)
        char_b = self.repository.get_by_name(name_b)
        if not char_a or not char_b:
            return

        char_a.combat_row, char_a.combat_col, char_b.combat_row, char_b.combat_col = (
            char_b.combat_row,
            char_b.combat_col,
            char_a.combat_row,
            char_a.combat_col,
        )
        self.repository.save(char_a)
        self.repository.save(char_b)

    def move_to_slot(self, char_name: str, target_row: int, target_col: int) -> None:
        if not (0 <= target_row < 3 and 0 <= target_col < 3):
            return
        char = self.repository.get_by_name(char_name)
        if not char:
            return

        char.combat_row = target_row
        char.combat_col = target_col
        self.repository.save(char)

    def delete_character(self, name: str) -> bool:
        return self.repository.delete(name)