"""
Combat system — stamina, posture/Resolve, parry, hitstop, Contrapasso finishers.

The loop: Meter fills from well-timed actions → powers verse-casting.
Every swing has commitment; every parry is a small act of faith.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.entities.entity import Entity

from src.constants import (
    HITSTOP_LIGHT, HITSTOP_HEAVY, HITSTOP_FINISHER,
    METER_ON_PARRY_PERFECT, METER_ON_PARRY, METER_ON_LIGHT_HIT,
    METER_ON_HEAVY_HIT, METER_ON_FINISHER, METER_ON_DODGE_PERFECT,
    METER_DECAY_RATE, PARRY_WINDOW, IFRAMES_DODGE, CONTRAPASSO,
    CAESURA_WINDOW,
)


class HitType(Enum):
    LIGHT   = auto()
    HEAVY   = auto()
    VERSE   = auto()
    FINISHER = auto()
    ENVIRON = auto()   # environmental damage


class ReactionType(Enum):
    FLINCH     = auto()
    STAGGER    = auto()
    KNOCKDOWN  = auto()
    LAUNCH     = auto()
    NONE       = auto()


@dataclass
class HitEvent:
    attacker:    "Entity"
    defender:    "Entity"
    hit_type:    HitType
    raw_damage:  float
    is_parried:  bool   = False
    is_perfect:  bool   = False   # perfect parry / perfect dodge
    caesura:     bool   = False   # cast while being hit (time-slow reward)

    @property
    def final_damage(self) -> float:
        if self.is_parried:
            return 0.0
        multiplier = 1.0
        if self.hit_type == HitType.HEAVY:
            multiplier = 1.4
        elif self.hit_type == HitType.FINISHER:
            multiplier = 2.5
        return self.raw_damage * multiplier

    @property
    def hitstop_frames(self) -> int:
        if self.is_parried:
            return 5
        return {
            HitType.LIGHT:    HITSTOP_LIGHT,
            HitType.HEAVY:    HITSTOP_HEAVY,
            HitType.FINISHER: HITSTOP_FINISHER,
            HitType.VERSE:    HITSTOP_LIGHT,
            HitType.ENVIRON:  2,
        }.get(self.hit_type, HITSTOP_LIGHT)

    @property
    def posture_damage(self) -> float:
        base = {
            HitType.LIGHT:   10.0,
            HitType.HEAVY:   30.0,
            HitType.FINISHER: 0.0,
            HitType.VERSE:   15.0,
            HitType.ENVIRON:  5.0,
        }.get(self.hit_type, 10.0)
        return 0.0 if self.is_parried else base


class ResolveBar:
    """Posture/Resolve — broken by aggression, opens Contrapasso window."""

    def __init__(self, max_resolve: float, regen_delay: int, regen_rate: float):
        self.max      = max_resolve
        self.current  = max_resolve
        self._regen_delay  = regen_delay
        self._regen_rate   = regen_rate
        self._regen_timer  = 0
        self.broken        = False
        self._broken_timer = 0
        self.BROKEN_STUN   = 90  # frames the enemy is open for finisher

    def damage(self, amount: float):
        self.current      = max(0.0, self.current - amount)
        self._regen_timer = 0
        if self.current == 0 and not self.broken:
            self.broken        = True
            self._broken_timer = self.BROKEN_STUN

    def restore(self, amount: float):
        self.current = min(self.max, self.current + amount)

    def update(self):
        if self.broken:
            self._broken_timer -= 1
            if self._broken_timer <= 0:
                self.broken  = False
                self.current = self.max * 0.3
            return
        self._regen_timer += 1
        if self._regen_timer >= self._regen_delay:
            self.current = min(self.max, self.current + self._regen_rate)

    @property
    def fraction(self) -> float:
        return self.current / self.max if self.max > 0 else 0.0


class CombatEngine:
    """
    Stateless resolver — takes HitEvents and returns structured results.
    Owns hitstop queue and Caesura timer.
    """

    def __init__(self):
        self.hitstop_queue: list[int]  = []   # pending hitstop frames
        self.hitstop_remaining: int    = 0
        self.caesura_timer: int        = 0    # counts down time-slow frames

    # ── Core resolution ──────────────────────────────────────────────────────

    def resolve_hit(self, event: HitEvent) -> dict:
        """
        Apply damage + posture to defender, compute reaction, award Meter.
        Returns a result dict consumed by the game loop.
        """
        result = {
            "damage_dealt":   0.0,
            "posture_dealt":  0.0,
            "reaction":       ReactionType.NONE,
            "meter_gained":   0.0,
            "finisher_open":  False,
            "contrapasso":    None,
            "hitstop":        event.hitstop_frames,
            "caesura":        event.caesura,
        }

        if event.is_parried:
            # Parry: no damage but attacker posture bruised
            result["meter_gained"] = (
                METER_ON_PARRY_PERFECT if event.is_perfect else METER_ON_PARRY
            )
            event.attacker.resolve.damage(20.0)
            self._queue_hitstop(5)
            return result

        # Deal damage
        dmg = event.final_damage
        event.defender.take_damage(dmg)
        result["damage_dealt"] = dmg

        # Deal posture damage
        pdmg = event.posture_damage
        event.defender.resolve.damage(pdmg)
        result["posture_dealt"] = pdmg

        # Reaction tier (poise vs weapon mass — deterministic, never random)
        result["reaction"] = self._reaction_tier(event)

        # Finisher window
        if event.defender.resolve.broken:
            result["finisher_open"] = True
            result["contrapasso"]   = CONTRAPASSO.get(
                getattr(event.defender, "archetype", ""), None
            )

        # Meter award to attacker
        result["meter_gained"] = self._meter_award(event)

        # Hitstop
        self._queue_hitstop(event.hitstop_frames)

        # Caesura
        if event.caesura:
            self.caesura_timer = CAESURA_WINDOW

        return result

    def execute_finisher(self, attacker: "Entity", defender: "Entity") -> dict:
        """Contrapasso finisher — consumes broken-Resolve window."""
        if not defender.resolve.broken:
            return {"success": False}
        name = CONTRAPASSO.get(getattr(defender, "archetype", ""), "Finisher")
        final_hp = defender.hp * 0.5   # finishers deal 50% of remaining HP
        defender.take_damage(final_hp)
        defender.resolve.current = defender.resolve.max  # resolve resets on finisher
        defender.resolve.broken  = False
        attacker.meter           = min(
            attacker.max_meter,
            attacker.meter + METER_ON_FINISHER,
        )
        self._queue_hitstop(HITSTOP_FINISHER)
        return {
            "success":     True,
            "damage":      final_hp,
            "name":        name,
            "meter_gained": METER_ON_FINISHER,
            "hitstop":     HITSTOP_FINISHER,
        }

    # ── Per-frame update ─────────────────────────────────────────────────────

    def update(self) -> bool:
        """Returns True while hitstop is active (callers should freeze entities)."""
        if self.caesura_timer > 0:
            self.caesura_timer -= 1

        if self.hitstop_remaining > 0:
            self.hitstop_remaining -= 1
            return True

        if self.hitstop_queue:
            self.hitstop_remaining = self.hitstop_queue.pop(0)
            return True

        return False

    @property
    def in_caesura(self) -> bool:
        return self.caesura_timer > 0

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _queue_hitstop(self, frames: int):
        self.hitstop_queue.append(frames)

    def _reaction_tier(self, event: HitEvent) -> ReactionType:
        """Poise vs weapon mass — strictly tiered, never random."""
        poise   = getattr(event.defender, "poise", 30)
        w_mass  = {
            HitType.LIGHT:   10,
            HitType.HEAVY:   30,
            HitType.VERSE:   15,
            HitType.FINISHER: 0,
            HitType.ENVIRON: 5,
        }.get(event.hit_type, 10)

        if w_mass >= poise * 2.5:
            return ReactionType.LAUNCH
        if w_mass >= poise * 1.5:
            return ReactionType.KNOCKDOWN
        if w_mass >= poise:
            return ReactionType.STAGGER
        return ReactionType.FLINCH

    def _meter_award(self, event: HitEvent) -> float:
        if event.hit_type == HitType.FINISHER:
            return METER_ON_FINISHER
        if event.hit_type == HitType.HEAVY:
            return METER_ON_HEAVY_HIT
        if event.hit_type == HitType.VERSE:
            return METER_ON_LIGHT_HIT * 1.5
        return METER_ON_LIGHT_HIT


class StaminaBar:
    """Stamina — shared resource for movement, attack, dodge, parry."""

    def __init__(self, maximum: float):
        self.max      = maximum
        self.current  = maximum
        self._timer   = 0
        self._delay   = 45   # frames before regen after last drain
        self._rate    = 0.35

    def drain(self, amount: float) -> bool:
        """Returns False if insufficient stamina."""
        if self.current < amount:
            return False
        self.current  = max(0.0, self.current - amount)
        self._timer   = 0
        return True

    def restore(self, amount: float):
        self.current = min(self.max, self.current + amount)

    def update(self, in_combat: bool = True):
        rate = self._rate if not in_combat else self._rate * 0.8
        self._timer += 1
        if self._timer >= self._delay:
            self.current = min(self.max, self.current + rate)

    @property
    def fraction(self) -> float:
        return self.current / self.max if self.max > 0 else 0.0

    @property
    def exhausted(self) -> bool:
        return self.current < 1.0


class MeterBar:
    """
    Meter — rhythm resource. Fills from well-timed combat; powers verse-casting.
    Decays slowly during combat, holds outside it.
    """

    def __init__(self, maximum: float):
        self.max      = maximum
        self.current  = 0.0
        self._in_combat_decay = METER_DECAY_RATE
        self._combat_flag     = False

    def add(self, amount: float):
        self.current = min(self.max, self.current + amount)

    def spend(self, amount: float) -> bool:
        if self.current < amount:
            return False
        self.current = max(0.0, self.current - amount)
        return True

    def update(self, in_combat: bool):
        self._combat_flag = in_combat
        if in_combat and self.current > 0:
            self.current = max(0.0, self.current - self._in_combat_decay)

    @property
    def fraction(self) -> float:
        return self.current / self.max if self.max > 0 else 0.0

    @property
    def full(self) -> bool:
        return self.current >= self.max
