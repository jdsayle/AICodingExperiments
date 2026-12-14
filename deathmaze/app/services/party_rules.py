from typing import Any, Iterable, List, Optional
from app.models.character import Character, Weapon
from app.models.enums import ClassType, ItemType, WeaponType

ALLOWED_GEM_VALUES: list[int] = [1, 5, 10, 15, 20, 25, 35, 50, 75, 100, 150]

class PartyRules:
    """Encapsulates active party composition, 3x3 grid slot assignment, Charmed NPCs, and Leave Maze rules."""

    MAX_PARTY_SIZE: int = 9
    CHARMED_ALLOWED_WEAPONS: tuple[WeaponType, ...] = (
        WeaponType.SWORD,
        WeaponType.DAGGER,
        WeaponType.BOW_AND_ARROWS,
    )

    @classmethod
    def get_first_open_party_slot(
        cls,
        party: Iterable[Character],
        exclude_name: Optional[str] = None,
    ) -> Optional[tuple[int, int]]:
        occupied = {
            (c.combat_row, c.combat_col)
            for c in party
            if getattr(c, "is_in_party", False)
            and 0 <= c.combat_row < 3
            and 0 <= c.combat_col < 3
            and (exclude_name is None or c.name != exclude_name)
        }
        for r in range(3):
            for c in range(3):
                if (r, c) not in occupied:
                    return (r, c)
        return None

    @classmethod
    def validate_add_charmed_npc(
        cls,
        party: Iterable[Character],
        name: str,
        current_hp: int,
        max_hp: int,
        combat_strength: int,
        weapons: Optional[List[Weapon]] = None,
    ) -> None:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Charmed NPC requires a name.")

        party_list = list(party)
        name_exists = any(
            getattr(c, "name", "").strip().lower() == clean_name.lower()
            for c in party_list
        )
        if name_exists:
            raise ValueError(f"A character named '{clean_name}' already exists.")
        if max_hp < 1:
            raise ValueError("Max HP must be at least 1.")
        if current_hp > max_hp:
            raise ValueError("Current HP cannot exceed Max HP.")
        if weapons and len(weapons) > 2:
            raise ValueError("A Charmed NPC can have at most 2 weapons.")
        for w in (weapons or []):
            if w.name not in cls.CHARMED_ALLOWED_WEAPONS:
                raise ValueError(f"Weapon '{w.name.name}' is not allowed for Charmed NPCs.")

        active_party = [c for c in party_list if getattr(c, "is_in_party", False)]
        if len(active_party) >= cls.MAX_PARTY_SIZE:
            raise ValueError(
                f"Party is full (maximum {cls.MAX_PARTY_SIZE} total party members between PCs and NPCs)."
            )

        active_pcs = [c for c in active_party if not getattr(c, "is_npc", False)]
        if len(active_pcs) < 1:
            raise ValueError(
                "At least one Player Character must be in the active party to add a Charmed NPC."
            )

    @classmethod
    def create_charmed_npc(
        cls,
        party: Iterable[Character],
        name: str,
        current_hp: int,
        max_hp: int,
        combat_strength: int,
        weapon_types: Optional[List[WeaponType]] = None,
    ) -> Character:
        party_list = list(party)
        selected_types = list(weapon_types or [])[:2]
        weapons = [Weapon(name=wt) for wt in selected_types]
        cls.validate_add_charmed_npc(
            party=party_list,
            name=name,
            current_hp=current_hp,
            max_hp=max_hp,
            combat_strength=combat_strength,
            weapons=weapons,
        )

        open_slot = cls.get_first_open_party_slot(party_list)
        if open_slot is None:
            raise ValueError(
                f"Party is full (maximum {cls.MAX_PARTY_SIZE} total party members between PCs and NPCs)."
            )
        slot_row, slot_col = open_slot

        return Character(
            name=name.strip(),
            class_type=ClassType.HERO,
            level=1,
            experience=0,
            max_hp=max_hp,
            current_hp=current_hp,
            combat_strength=combat_strength,
            weapons=weapons,
            equipped_weapon_index=0 if weapons else None,
            items=[],
            spells=[],
            bezants=0,
            gems=0,
            is_alive=True,
            is_retired=False,
            is_in_party=True,
            is_npc=True,
            combat_row=slot_row,
            combat_col=slot_col,
        )

    @classmethod
    def leave_maze(cls, party: Iterable[Character]) -> dict[str, List[Character]]:
        """
        Resets HP and magic_wounds and recharges Magic Rings for living active-party PCs,
        and identifies Charmed NPCs to remove from the party and delete.
        """
        reset_pcs: List[Character] = []
        removed_npcs: List[Character] = []

        for char in party:
            if getattr(char, "is_in_party", False) and getattr(char, "is_npc", False):
                char.is_in_party = False
                removed_npcs.append(char)
            elif getattr(char, "is_in_party", False) and getattr(char, "is_alive", False):
                char.current_hp = char.max_hp
                char.magic_wounds = 0
                for item in getattr(char, "items", []):
                    if item.item_type == ItemType.MAGIC_RING:
                        item.used_this_game = False
                        item.uses_remaining = 1
                reset_pcs.append(char)

        return {"reset": reset_pcs, "removed_npcs": removed_npcs}

    @staticmethod
    def validate_gem_value(value: int) -> int:
        if not isinstance(value, int) or isinstance(value, bool) or value not in ALLOWED_GEM_VALUES:
            raise ValueError(f"Invalid gem value {value}. Allowed values: {ALLOWED_GEM_VALUES}")
        return value

    @staticmethod
    def create_spoils_pool(bezants: int = 0, gems: Iterable[int] | None = None) -> dict[str, Any]:
        clean_bezants = max(0, int(bezants))
        clean_gems = [PartyRules.validate_gem_value(int(g)) for g in (gems or [])]
        return {"bezants": clean_bezants, "gems": clean_gems}

    @staticmethod
    def add_gem(pool: dict[str, Any], value: int) -> None:
        validated = PartyRules.validate_gem_value(int(value))
        pool.setdefault("gems", []).append(validated)

    @staticmethod
    def remove_gem(pool: dict[str, Any], value: int) -> None:
        validated = PartyRules.validate_gem_value(int(value))
        gems: list[int] = pool.setdefault("gems", [])
        if validated not in gems:
            raise ValueError(f"No gem of value {validated} in spoils pool.")
        gems.remove(validated)

    @staticmethod
    def gem_count(pool: dict[str, Any]) -> int:
        return len(pool.get("gems", []))

    @staticmethod
    def gem_total_value(pool: dict[str, Any]) -> int:
        return sum(int(g) for g in pool.get("gems", []))

    @staticmethod
    def total_spoils_value(pool: dict[str, Any]) -> int:
        return max(0, int(pool.get("bezants", 0))) + PartyRules.gem_total_value(pool)

    @staticmethod
    def living_active_pcs(characters: Iterable[Any]) -> list[Any]:
        return [
            c for c in characters
            if getattr(c, "is_in_party", False)
            and not getattr(c, "is_npc", False)
            and getattr(c, "is_alive", True)
            and getattr(c, "current_hp", 1) > 0
        ]

    @staticmethod
    def award_combat_xp(characters: Iterable[Any], total_xp: int) -> list[Any]:
        """Divides total_xp equally (rounded down) among living active PCs only."""
        xp_pool = max(0, int(total_xp))
        recipients = PartyRules.living_active_pcs(characters)
        if not recipients or xp_pool == 0:
            return recipients

        share = xp_pool // len(recipients)
        for pc in recipients:
            pc.combat_xp = getattr(pc, "combat_xp", 0) + share
        return recipients

    @staticmethod
    def leave_maze_with_spoils(characters: Iterable[Any], pool: dict[str, Any]) -> dict[str, int]:
        """
        Converts pooled Spoils (bezants + gem values) into equal shares of Fortune
        for surviving active PCs, resets HP/magic_wounds and recharges Magic Rings
        for surviving active PCs, banks each PC's combat_xp into experience,
        wipes dead PCs' fortune/experience/combat_xp, removes Charmed NPCs,
        and clears the spoils pool.
        """
        char_list = list(characters)
        survivors = PartyRules.living_active_pcs(char_list)
        total_value = PartyRules.total_spoils_value(pool)
        share = (total_value // len(survivors)) if survivors else 0

        for char in char_list:
            is_npc = getattr(char, "is_npc", False)
            is_alive = getattr(char, "is_alive", True) and getattr(char, "current_hp", 1) > 0

            if is_npc:
                if getattr(char, "is_in_party", False):
                    char.is_in_party = False
                continue

            if not is_alive:
                char.fortune = 0
                char.experience = 0
                char.combat_xp = 0
                continue

            if getattr(char, "is_in_party", False):
                char.fortune = getattr(char, "fortune", 0) + share
                char.current_hp = char.max_hp
                char.magic_wounds = 0
                for item in getattr(char, "items", []):
                    if item.item_type == ItemType.MAGIC_RING:
                        item.used_this_game = False
                        item.uses_remaining = 1

            char.experience = getattr(char, "experience", 0) + getattr(char, "combat_xp", 0)
            char.combat_xp = 0

        pool["bezants"] = 0
        pool["gems"] = []

        return {"total_value": total_value, "share_per_survivor": share, "survivor_count": len(survivors)}