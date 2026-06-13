"""
Circle — the game's zone structure.
Each Circle is an open zone with distinct biome, enemy ecology, environmental
hazards, and a Warden (boss) guarding the descent gate.

The world is vertical — every zone is literally below the last.
Level design constricts as Hell does.
"""

from __future__ import annotations
import random
import math
from dataclasses import dataclass, field
from typing import Optional, List

import pygame

from src.constants import (
    TILE_SIZE, CIRCLE_DATA, GOLD, ASH_GREY, FROST_BLUE,
    HELLFIRE, BEATRICE_GOLD,
)
from src.entities.enemy import Enemy, spawn_enemy
from src.entities.boss import Boss, create_boss
from src.world.waystone import Waystone


@dataclass
class EnvironmentalHazard:
    """Recurring area-effect hazard native to a Circle."""
    name:        str
    description: str
    damage_per_sec: float = 0.0
    slow_factor: float = 1.0     # movement multiplier while inside
    stamina_drain: float = 0.0   # extra per frame
    debuff_name: Optional[str] = None


CIRCLE_HAZARDS: dict[int, EnvironmentalHazard] = {
    0:  EnvironmentalHazard("Stampede",
            "Neutral souls stampede — being caught deals trampling damage",
            damage_per_sec=20.0, slow_factor=0.6),
    2:  EnvironmentalHazard("Hurricane Gale",
            "Persistent wind alters movement and projectile arcs",
            slow_factor=0.8, stamina_drain=0.1),
    3:  EnvironmentalHazard("Freezing Slurry",
            "Waist-deep foul flood slows movement and muffles audio",
            slow_factor=0.55, stamina_drain=0.15),
    4:  EnvironmentalHazard("Gilded Curse",
            "Touching hoard-gold applies Gilded debuff — slowly stones Dante's limbs",
            debuff_name="Gilded"),
    5:  EnvironmentalHazard("Styx Murk",
            "The Sullen lie submerged — bubbles mark grabbers below",
            damage_per_sec=15.0),
    7:  EnvironmentalHazard("Falling Fire",
            "Slow-falling flakes of fire; shade and verse-shields are survival tools",
            damage_per_sec=8.0),
    9:  EnvironmentalHazard("Cocytus Cold",
            "Glacial temperature drains stamina regeneration; warmth-verses counter",
            stamina_drain=0.25),
}


class Room:
    """
    A rectangular zone in the circle's layout. Rooms connect via gates.
    Contains enemies, loot markers, and waystones.
    """

    def __init__(
        self,
        rect:      pygame.Rect,
        circle_id: int,
        room_id:   int,
        is_boss_room: bool = False,
    ):
        self.rect         = rect
        self.circle_id    = circle_id
        self.room_id      = room_id
        self.is_boss_room = is_boss_room

        self.enemies:  List[Enemy]    = []
        self.boss:     Optional[Boss] = None
        self.waystone: Optional[Waystone] = None
        self.loot_positions: List[tuple[float, float]] = []
        self.exit_gate: Optional[pygame.Rect] = None
        self.gate_locked: bool = True   # locked until warden defeated

        self._hazard  = CIRCLE_HAZARDS.get(circle_id)
        self._cleared = False

        self._populate()

    def _populate(self):
        """Scatter enemies and a Waystone."""
        r = self.rect
        if not self.is_boss_room:
            enemy_count = 2 + self.circle_id
            for _ in range(min(enemy_count, 6)):
                ex = random.randint(r.left + TILE_SIZE, r.right  - TILE_SIZE)
                ey = random.randint(r.top  + TILE_SIZE, r.bottom - TILE_SIZE)
                self.enemies.append(spawn_enemy(self.circle_id, ex, ey))
            # Waystone near centre
            wx = r.centerx + random.randint(-40, 40)
            wy = r.centery + random.randint(-40, 40)
            self.waystone = Waystone(wx, wy, f"Circle {self.circle_id} — Room {self.room_id}")
        else:
            # Boss room: boss at far end, no enemies, no waystone (placed at entrance)
            self.boss = create_boss(self.circle_id, r.centerx, r.top + self.rect.height // 3)
            self.exit_gate = pygame.Rect(r.centerx - 48, r.bottom - TILE_SIZE, 96, TILE_SIZE)

    @property
    def cleared(self) -> bool:
        return self._cleared

    def check_cleared(self):
        if self._cleared:
            return
        if self.is_boss_room:
            if self.boss and self.boss.is_dead:
                self._cleared    = True
                self.gate_locked = False
        else:
            if all(e.is_dead for e in self.enemies):
                self._cleared = True

    def update(self, dante):
        self.check_cleared()
        for e in self.enemies:
            e.update(dante)
        if self.boss:
            self.boss.update(dante)
        if self.waystone:
            self.waystone.update()

    def draw(self, surface: pygame.Surface, cam: tuple[int, int]):
        ox, oy = cam
        # Floor
        floor_col = CIRCLE_DATA[min(self.circle_id, len(CIRCLE_DATA)-1)]["color"]
        draw_r    = pygame.Rect(
            self.rect.x - ox, self.rect.y - oy,
            self.rect.width, self.rect.height,
        )
        pygame.draw.rect(surface, floor_col, draw_r)
        pygame.draw.rect(surface, (20, 15, 10), draw_r, 3)

        # Exit gate
        if self.exit_gate:
            eg = pygame.Rect(
                self.exit_gate.x - ox, self.exit_gate.y - oy,
                self.exit_gate.width, self.exit_gate.height,
            )
            col = ASH_GREY if self.gate_locked else GOLD
            pygame.draw.rect(surface, col, eg)
            pygame.draw.rect(surface, (10, 8, 6), eg, 2)

        # Enemies
        for e in self.enemies:
            if not e.is_dead:
                e.draw(surface, cam)

        # Boss
        if self.boss and not self.boss.is_dead:
            self.boss.draw(surface, cam)

        # Waystone
        if self.waystone:
            self.waystone.draw(surface, cam)

        # Hazard overlay (tint)
        if self._hazard and self._hazard.slow_factor < 1.0:
            tint = pygame.Surface((draw_r.width, draw_r.height), pygame.SRCALPHA)
            tint.fill((30, 40, 60, 30))
            surface.blit(tint, draw_r.topleft)


class Circle:
    """
    A full Circle — contains rooms, handles transitions, tracks circle state.
    """

    ROOM_W = 1200
    ROOM_H = 800

    def __init__(self, circle_id: int):
        data          = CIRCLE_DATA[min(circle_id, len(CIRCLE_DATA) - 1)]
        self.id       = circle_id
        self.name     = data["name"]
        self.subtitle = data["subtitle"]
        self.warden   = data["warden"]
        self.light    = data["light"]

        self.rooms:        List[Room]  = self._build_rooms()
        self.active_room_idx: int      = 0
        self.cleared:      bool        = False

        # Beatrice trail — brief golden particle positions in this circle
        self._trail_points: List[tuple[float, float, int]] = []  # x, y, lifetime
        self._trail_timer   = 0

    def _build_rooms(self) -> List[Room]:
        rooms = []
        # Three combat rooms → one boss room
        for i in range(3):
            r = pygame.Rect(
                100 + i * (self.ROOM_W + 200),
                100,
                self.ROOM_W, self.ROOM_H,
            )
            rooms.append(Room(r, self.id, i))
        # Boss room
        boss_r = pygame.Rect(
            100 + 3 * (self.ROOM_W + 200),
            100,
            self.ROOM_W, self.ROOM_H,
        )
        rooms.append(Room(boss_r, self.id, 3, is_boss_room=True))
        return rooms

    @property
    def active_room(self) -> Room:
        return self.rooms[self.active_room_idx]

    def advance_room(self) -> bool:
        """Move to next room. Returns True if entering boss room."""
        if self.active_room_idx + 1 < len(self.rooms):
            self.active_room_idx += 1
            return self.active_room_idx == len(self.rooms) - 1
        return False

    def check_cleared(self):
        if all(r.cleared for r in self.rooms):
            self.cleared = True

    def update(self, dante):
        self.active_room.update(dante)
        self.check_cleared()

        # Beatrice trail: emit near critical-path exits
        self._trail_timer += 1
        if self._trail_timer % 30 == 0 and not self.cleared:
            room = self.active_room
            x = room.rect.centerx + random.randint(-20, 20)
            y = room.rect.centery + random.randint(-20, 20)
            self._trail_points.append((x, y, 60))

        self._trail_points = [(x, y, lt - 1) for x, y, lt in self._trail_points if lt > 1]

    def draw(self, surface: pygame.Surface, cam: tuple[int, int]):
        self.active_room.draw(surface, cam)
        self._draw_trail(surface, cam)

    def _draw_trail(self, surface: pygame.Surface, cam: tuple[int, int]):
        ox, oy = cam
        for x, y, lt in self._trail_points:
            alpha = int(200 * (lt / 60))
            r_px  = max(2, int(6 * (lt / 60)))
            glow  = pygame.Surface((r_px * 2, r_px * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                glow, (BEATRICE_GOLD[0], BEATRICE_GOLD[1], BEATRICE_GOLD[2], alpha),
                (r_px, r_px), r_px,
            )
            surface.blit(glow, (int(x) - ox - r_px, int(y) - oy - r_px))

    def get_hazard(self) -> Optional[EnvironmentalHazard]:
        return CIRCLE_HAZARDS.get(self.id)

    def describe(self) -> str:
        data = CIRCLE_DATA[min(self.id, len(CIRCLE_DATA)-1)]
        lines = [
            f"━━ {data['name']} ━━",
            f"   {data['subtitle']}",
        ]
        if data["warden"]:
            lines.append(f"   Warden: {data['warden']}")
        if self.id in CIRCLE_HAZARDS:
            h = CIRCLE_HAZARDS[self.id]
            lines.append(f"   Hazard: {h.name} — {h.description}")
        return "\n".join(lines)
