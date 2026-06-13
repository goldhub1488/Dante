"""
Waystone — broken roadside shrines Dante consecrates with verse.
Equivalent to bonfires/Sites of Grace.

- Restores health and Locket charges
- Level-up menu (Virgil as the vessel)
- Refills active enemy spawns on rest
- Infinite Ink recovery (but enemies respawn)

Limbo Waystones never fully restore health — the absence of hope made mechanic.
"""

from __future__ import annotations
from enum import Enum, auto
from typing import Optional

import pygame

from src.constants import (
    GOLD, GOLD_DIM, PARCHMENT, INK_DARK,
    TILE_SIZE, BEATRICE_GOLD,
)


class WaystoneState(Enum):
    UNLIT    = auto()
    LIGHTING = auto()
    LIT      = auto()


class Waystone:
    """A consecrated waystone in the world."""

    SIZE       = 28
    GLOW_RADIUS = 60
    INTERACT_RADIUS = 50

    def __init__(self, x: float, y: float, label: str = "Waystone"):
        self.x      = x
        self.y      = y
        self.label  = label
        self.state  = WaystoneState.UNLIT
        self._light_timer  = 0
        self._pulse_timer  = 0
        self._lit_by_dante = False

    # ── Interaction ──────────────────────────────────────────────────────────

    def can_interact(self, dante_x: float, dante_y: float) -> bool:
        import math
        dist = math.hypot(self.x - dante_x, self.y - dante_y)
        return dist <= self.INTERACT_RADIUS

    def rest(self, dante, in_limbo: bool = False):
        """
        Dante rests at the Waystone.
        - Fully restores HP (except in Limbo where hope is absent).
        - Refills Locket.
        - Respawns enemies in the room (handled by caller).
        """
        if self.state == WaystoneState.UNLIT:
            self.state         = WaystoneState.LIGHTING
            self._light_timer  = 45
            return

        restore_frac = 0.6 if in_limbo else 1.0
        dante.hp = min(dante.max_hp, dante.hp + dante.max_hp * restore_frac)
        dante.progression.locket.refill()
        dante.stamina.current = dante.stamina.max
        dante.meter.current   = 0.0   # meter resets to 0 (rhythm lost after rest)

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self):
        if self.state == WaystoneState.LIGHTING:
            self._light_timer -= 1
            if self._light_timer <= 0:
                self.state = WaystoneState.LIT
        self._pulse_timer += 1

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface, cam: tuple[int, int]):
        ox, oy = cam
        cx = int(self.x) - ox
        cy = int(self.y) - oy

        # Stone base
        base_col = {
            WaystoneState.UNLIT:    (55, 50, 45),
            WaystoneState.LIGHTING: (100, 90, 50),
            WaystoneState.LIT:      (160, 140, 60),
        }[self.state]

        pygame.draw.rect(
            surface, base_col,
            (cx - self.SIZE // 2, cy - self.SIZE, self.SIZE, self.SIZE * 2),
        )

        if self.state == WaystoneState.LIT:
            # Animated gold flame atop the stone
            pulse = abs(math.sin(self._pulse_timer * 0.06)) if _math_imported() else 0.5
            flame_h = int(16 + pulse * 8)
            flame_w = 12
            pygame.draw.ellipse(
                surface, GOLD,
                (cx - flame_w // 2, cy - self.SIZE - flame_h, flame_w, flame_h),
            )
            # Soft glow around it
            glow = pygame.Surface((self.GLOW_RADIUS * 2, self.GLOW_RADIUS * 2), pygame.SRCALPHA)
            alpha = int(40 + pulse * 20)
            pygame.draw.circle(
                glow,
                (BEATRICE_GOLD[0], BEATRICE_GOLD[1], BEATRICE_GOLD[2], alpha),
                (self.GLOW_RADIUS, self.GLOW_RADIUS),
                self.GLOW_RADIUS,
            )
            surface.blit(glow, (cx - self.GLOW_RADIUS, cy - self.GLOW_RADIUS))

        # Interaction prompt (when player is close and stone is unlit)
        if self.state != WaystoneState.LIT:
            # Drawn by HUD layer via Waystone.can_interact check
            pass


def _math_imported():
    try:
        import math as _m
        return True
    except ImportError:
        return False

# Patch after definition — math is always available in Python
import math


# ── Virgil NPC (at every Waystone) ──────────────────────────────────────────

class VirgilLine:
    """A single piece of guidance from Virgil."""
    def __init__(self, text: str, circle_id: int = -1, unlocked: bool = True):
        self.text      = text
        self.circle_id = circle_id
        self.unlocked  = unlocked


VIRGIL_LINES: list[VirgilLine] = [
    VirgilLine("\"You carry your flesh into a realm of spirit, Florentine."
               " Here, that makes you the abomination.\""),
    VirgilLine("\"Those who chose nothing in life run here forever."
               " Even Hell requires commitment.\"", 0),
    VirgilLine("\"The gates of Dis are guarded by fallen angels."
               " Their swordsmanship is older than yours — and they know it.\"", 5),
    VirgilLine("\"Limbo's sorrow is the sorrow of unanswered questions."
               " Even I live here.\"", 1),
    VirgilLine("\"The storm that drives the lustful is their own desire, freed."
               " Do not let it sweep you.\"", 2),
    VirgilLine("\"The frozen lake at the bottom holds nothing but weight."
               " Every sin you carry will feel heavier there.\"", 9),
    VirgilLine("\"She left a trail of light for you. Follow it."
               " Or don't. But know that she chose this direction for a reason.\""),
    VirgilLine("\"Ink is testimony. When you spend it, you are paying the dead"
               " for the right to become stronger in their midst.\""),
    VirgilLine("\"The forbidden verses are powerful. Everything"
               " worth having in Hell is.\""),
    VirgilLine("\"I cannot enter the lowest circles with you."
               " My virtue opens many doors — just not the ones faith must open.\"", 6),
]


class VirgilPresence:
    """
    Virgil appears at Waystones to speak and level Dante up.
    His trust questline gates the secret ending.
    """

    def __init__(self):
        self._shown: set[int] = set()
        self._current_line: Optional[VirgilLine] = None

    def get_line_for_circle(self, circle_id: int) -> Optional[VirgilLine]:
        candidates = [
            l for l in VIRGIL_LINES
            if l.circle_id in (-1, circle_id) and id(l) not in self._shown
        ]
        if not candidates:
            return None
        line = candidates[0]
        self._shown.add(id(line))
        return line

    def level_up_prompt(self) -> str:
        return (
            "\"Spend your Ink, and you grow stronger.\"\n"
            "\"But the dead gave their testimony for something.\"\n"
            "\"Do not waste it.\""
        )
