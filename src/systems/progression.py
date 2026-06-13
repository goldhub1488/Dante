"""
Progression — Ink (soul-equivalent), stat allocation, Beatrice's Locket.

Ink: distilled testimony of the damned. Dropped as a torn page on death
and recovered by touching the death-site. Spent at Waystones via Virgil.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, Optional

from src.constants import (
    STAT_NAMES, STAT_KEYS,
    INK_COST_BASE, INK_COST_EXP,
    LOCKET_MAX_CHARGES, LOCKET_HEAL_PERCENT,
    BASE_VIGOR, BASE_ENDURANCE, BASE_STRENGTH,
    BASE_DEXTERITY, BASE_ELOQUENCE, BASE_FAITH,
    max_hp, max_stamina, max_meter,
)


@dataclass
class Stats:
    vigor:     int = BASE_VIGOR
    endurance: int = BASE_ENDURANCE
    strength:  int = BASE_STRENGTH
    dexterity: int = BASE_DEXTERITY
    eloquence: int = BASE_ELOQUENCE
    faith:     int = BASE_FAITH

    @property
    def total_levels(self) -> int:
        base_sum = (BASE_VIGOR + BASE_ENDURANCE + BASE_STRENGTH +
                    BASE_DEXTERITY + BASE_ELOQUENCE + BASE_FAITH)
        return (self.vigor + self.endurance + self.strength +
                self.dexterity + self.eloquence + self.faith) - base_sum

    @property
    def max_hp(self)      -> float: return max_hp(self.vigor)
    @property
    def max_stamina(self) -> float: return max_stamina(self.endurance)
    @property
    def max_meter(self)   -> float: return max_meter(self.eloquence)

    @property
    def physical_attack(self) -> float:
        return 50.0 + (self.strength - 10) * 4.0 + (self.dexterity - 10) * 2.5

    @property
    def verse_power(self) -> float:
        return 1.0 + (self.eloquence - 10) * 0.06 + (self.faith - 10) * 0.04

    @property
    def poise(self) -> float:
        return 20.0 + (self.endurance - 10) * 1.5 + (self.strength - 10) * 0.5

    def level_up(self, stat_key: str) -> bool:
        if stat_key not in STAT_KEYS:
            return False
        setattr(self, stat_key, getattr(self, stat_key) + 1)
        return True

    def as_dict(self) -> Dict[str, int]:
        return {k: getattr(self, k) for k in STAT_KEYS}

    def describe(self) -> str:
        lines = []
        for name, key in zip(STAT_NAMES, STAT_KEYS):
            lines.append(f"  {name:<12} {getattr(self, key):>3}")
        lines.append(f"  {'':─<16}")
        lines.append(f"  HP:         {self.max_hp:.0f}")
        lines.append(f"  Stamina:    {self.max_stamina:.0f}")
        lines.append(f"  Meter:      {self.max_meter:.0f}")
        lines.append(f"  Atk:        {self.physical_attack:.0f}")
        lines.append(f"  Verse ×:    {self.verse_power:.2f}")
        return "\n".join(lines)


class InkWallet:
    """
    Tracks carried Ink, dropped pages, and level-up economics.
    """

    def __init__(self):
        self._carried:  float = 0.0
        self._page_pos: Optional[tuple] = None   # (x, y, amount) of dropped page
        self._page_ink: float = 0.0
        self._total_spent_levels: int = 0

    # ── Currency ─────────────────────────────────────────────────────────────

    def earn(self, amount: float):
        self._carried += amount

    def spend(self, amount: float) -> bool:
        if self._carried < amount:
            return False
        self._carried -= amount
        return True

    @property
    def carried(self) -> float:
        return self._carried

    # ── Death / recovery ─────────────────────────────────────────────────────

    def on_death(self, pos: tuple):
        """Called when Dante dies — drops carried Ink as a torn page."""
        self._page_pos = pos
        self._page_ink = self._carried
        self._carried  = 0.0

    def try_recover(self, pos: tuple, radius: float = 48.0) -> float:
        """
        Called when Dante moves near the death site.
        Returns amount recovered (0 if nothing, or Dante died again nearby).
        """
        if self._page_pos is None or self._page_ink <= 0:
            return 0.0
        dx = pos[0] - self._page_pos[0]
        dy = pos[1] - self._page_pos[1]
        if math.hypot(dx, dy) <= radius:
            amount          = self._page_ink
            self._carried  += amount
            self._page_ink  = 0.0
            self._page_pos  = None
            return amount
        return 0.0

    def on_second_death(self):
        """If Dante dies before recovering the page, the Ink is gone."""
        self._page_pos = None
        self._page_ink = 0.0

    @property
    def has_page(self) -> bool:
        return self._page_pos is not None and self._page_ink > 0

    @property
    def page_position(self) -> Optional[tuple]:
        return self._page_pos

    # ── Level-up cost ─────────────────────────────────────────────────────────

    def cost_for_next_level(self, total_levels_so_far: int) -> float:
        return math.floor(INK_COST_BASE * (INK_COST_EXP ** total_levels_so_far))

    def can_level_up(self, current_levels: int) -> bool:
        return self._carried >= self.cost_for_next_level(current_levels)


class BeatriceLocket:
    """
    Healing item — Dante's memory of Beatrice, given form.
    Refills at Waystones. Swig animation: he presses it to his lips.
    """

    def __init__(self):
        self.max_charges  = LOCKET_MAX_CHARGES
        self.charges      = LOCKET_MAX_CHARGES
        self.heal_percent = LOCKET_HEAL_PERCENT

    def use(self, current_hp: float, max_hp: float) -> float:
        """Returns HP healed. 0 if no charges or already full."""
        if self.charges <= 0 or current_hp >= max_hp:
            return 0.0
        self.charges -= 1
        healed = max_hp * self.heal_percent
        return healed

    def refill(self):
        self.charges = self.max_charges

    @property
    def empty(self) -> bool:
        return self.charges <= 0


class ProgressionManager:
    """
    Aggregates stats, ink wallet, and locket.
    The single source of truth for player progression.
    """

    def __init__(self):
        self.stats  = Stats()
        self.ink    = InkWallet()
        self.locket = BeatriceLocket()

        # Mercy / betrayal flags (drive ending logic)
        self.mercy_count:   int = 0
        self.betrayal_count: int = 0
        self.named_souls_spared: set[str] = set()

        # Questline flags
        self.virgil_trust:  int = 0   # 0–10; gates secret ending
        self.circles_cleared: set[int] = set()

    # ── Leveling up ──────────────────────────────────────────────────────────

    def attempt_level_up(self, stat_key: str) -> bool:
        cost = self.ink.cost_for_next_level(self.stats.total_levels)
        if not self.ink.spend(cost):
            return False
        return self.stats.level_up(stat_key)

    def ink_cost_display(self) -> str:
        cost = self.ink.cost_for_next_level(self.stats.total_levels)
        return f"{cost:.0f} Ink"

    # ── Narrative flags ───────────────────────────────────────────────────────

    def show_mercy(self, soul_name: str = ""):
        self.mercy_count += 1
        if soul_name:
            self.named_souls_spared.add(soul_name)

    def commit_betrayal(self):
        self.betrayal_count += 1

    def advance_virgil_trust(self, amount: int = 1):
        self.virgil_trust = min(10, self.virgil_trust + amount)

    def clear_circle(self, circle_id: int):
        self.circles_cleared.add(circle_id)

    # ── Ending eligibility ────────────────────────────────────────────────────

    def ending_eligibility(self) -> Dict[str, bool]:
        """
        Computes which endings are reachable from current flags.
        Not final — Lucifer's third-phase dialogue also feeds into this.
        """
        from src.systems.verse_system import DanteVerseBook   # avoid circular at top
        return {
            "morning_stars":  self.mercy_count >= 10 and self.betrayal_count == 0,
            "tenth_circle":   True,   # always available (the trap)
            "poet_crowned":   False,  # needs corruption >= 80, set externally
            "la_vita_nuova":  (
                self.virgil_trust >= 10
                and len(self.named_souls_spared) >= 8
            ),
        }

    def summary(self) -> str:
        lines = [
            f"Ink carried:   {self.ink.carried:.0f}",
            f"Locket:        {self.locket.charges}/{self.locket.max_charges}",
            f"Mercy:         {self.mercy_count}",
            f"Betrayals:     {self.betrayal_count}",
            f"Virgil trust:  {self.virgil_trust}/10",
            f"Circles clear: {sorted(self.circles_cleared)}",
            "",
            self.stats.describe(),
        ]
        return "\n".join(lines)
