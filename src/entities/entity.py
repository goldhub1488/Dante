"""
Base Entity — position, health, state machine, and resolve bar.
All game objects that can fight or be fought inherit from here.
"""

from __future__ import annotations
import math
from enum import Enum, auto
from typing import Optional, Callable

import pygame

from src.constants import TILE_SIZE
from src.systems.combat import ResolveBar, StaminaBar


class EntityState(Enum):
    IDLE          = auto()
    MOVING        = auto()
    SPRINTING     = auto()
    LIGHT_ATK     = auto()   # startup
    LIGHT_ACTIVE  = auto()   # hitbox live
    LIGHT_RECOV   = auto()   # recovery
    HEAVY_ATK     = auto()
    HEAVY_ACTIVE  = auto()
    HEAVY_RECOV   = auto()
    DODGING       = auto()
    PARRYING      = auto()
    PARRY_RECOV   = auto()
    GUARDING      = auto()   # hold-RMB block stance
    CASTING       = auto()
    FLINCH        = auto()
    STAGGER       = auto()
    KNOCKDOWN     = auto()
    LAUNCHED      = auto()
    DEAD          = auto()
    FINISHER_RECV = auto()   # receiving Contrapasso finisher (stunned)
    FINISHER_DO   = auto()   # executing Contrapasso finisher


class Entity:
    """Base class for all game entities."""

    # Subclasses override these
    SPRITE_COLOR = (128, 128, 128)
    WIDTH        = TILE_SIZE - 8
    HEIGHT       = TILE_SIZE - 8

    def __init__(
        self,
        x: float,
        y: float,
        max_hp: float,
        max_resolve: float = 100.0,
        resolve_regen_delay: int = 90,
        resolve_regen_rate: float = 0.5,
    ):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0

        self.max_hp = max_hp
        self.hp     = max_hp

        self.resolve = ResolveBar(max_resolve, resolve_regen_delay, resolve_regen_rate)

        self.state       = EntityState.IDLE
        self.state_timer = 0   # frames spent in current state
        self.facing      = 1  # +1 right, -1 left (used for sprite mirroring)
        self.facing_angle = 0.0  # radians; 0 = right, π/2 = down (mouse aim)

        self.poise       = 30.0
        self.alive       = True

        # Hitbox (relative to entity origin = top-left)
        self._hitbox = pygame.Rect(0, 0, self.WIDTH, self.HEIGHT)

        # Active attack hitbox (None when no attack is live)
        self.attack_rect: Optional[pygame.Rect] = None

        # Callbacks registered by the game layer
        self.on_death: Optional[Callable] = None
        self.on_hit:   Optional[Callable] = None

        # Invincibility frames (dodge i-frames, after hit, etc.)
        self.iframes      = 0
        self.hitstop_left = 0

        # Tags / metadata
        self.name      = "Entity"
        self.archetype = ""

    # ── Position helpers ─────────────────────────────────────────────────────

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT // 2),
            self.WIDTH, self.HEIGHT,
        )

    @property
    def center(self) -> tuple[float, float]:
        return self.x, self.y

    @property
    def feet(self) -> tuple[float, float]:
        return self.x, self.y + self.HEIGHT // 2

    def distance_to(self, other: "Entity") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def direction_to(self, other: "Entity") -> tuple[float, float]:
        dx = other.x - self.x
        dy = other.y - self.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            return 0.0, 0.0
        return dx / dist, dy / dist

    # ── Health ───────────────────────────────────────────────────────────────

    def take_damage(self, amount: float):
        if self.iframes > 0 or not self.alive:
            return
        self.hp = max(0.0, self.hp - amount)
        if self.hp <= 0:
            self._die()

    def heal(self, amount: float):
        self.hp = min(self.max_hp, self.hp + amount)

    def _die(self):
        self.alive = False
        self.state = EntityState.DEAD
        if self.on_death:
            self.on_death(self)

    @property
    def hp_fraction(self) -> float:
        return self.hp / self.max_hp if self.max_hp > 0 else 0.0

    @property
    def is_dead(self) -> bool:
        return not self.alive

    # ── State machine ────────────────────────────────────────────────────────

    def set_state(self, new_state: EntityState, timer: int = 0):
        self.state       = new_state
        self.state_timer = timer

    def tick_state(self) -> bool:
        """Returns True when the timer reaches 0 (state complete)."""
        if self.state_timer > 0:
            self.state_timer -= 1
            return self.state_timer == 0
        return False

    @property
    def is_actionable(self) -> bool:
        return self.state in (EntityState.IDLE, EntityState.MOVING,
                              EntityState.SPRINTING, EntityState.GUARDING)

    @property
    def is_attacking(self) -> bool:
        return self.state in (
            EntityState.LIGHT_ATK, EntityState.LIGHT_ACTIVE,
            EntityState.HEAVY_ATK, EntityState.HEAVY_ACTIVE,
        )

    @property
    def is_invulnerable(self) -> bool:
        return self.iframes > 0 or self.state == EntityState.DODGING

    # ── Physics ──────────────────────────────────────────────────────────────

    def apply_velocity(self, bounds: Optional[pygame.Rect] = None):
        self.x += self.vx
        self.y += self.vy
        if bounds:
            half_w = self.WIDTH // 2
            half_h = self.HEIGHT // 2
            self.x = max(bounds.left + half_w, min(bounds.right  - half_w, self.x))
            self.y = max(bounds.top  + half_h, min(bounds.bottom - half_h, self.y))

    def move_toward(self, tx: float, ty: float, speed: float):
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            self.vx = self.vy = 0.0
            return
        self.vx = dx / dist * speed
        self.vy = dy / dist * speed

    def stop(self):
        self.vx = self.vy = 0.0

    # ── Base update ──────────────────────────────────────────────────────────

    def update(self):
        if self.hitstop_left > 0:
            self.hitstop_left -= 1
            return  # entity is frozen during hitstop

        if self.iframes > 0:
            self.iframes -= 1

        self.resolve.update()
        self.tick_state()

    # ── Rendering (placeholder — subclasses provide sprites) ─────────────────

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int]):
        ox, oy = camera_offset
        r = pygame.Rect(
            int(self.x - self.WIDTH // 2) - ox,
            int(self.y - self.HEIGHT // 2) - oy,
            self.WIDTH, self.HEIGHT,
        )
        color = self.SPRITE_COLOR if self.alive else (60, 60, 60)
        pygame.draw.rect(surface, color, r)
        if not self.alive:
            return

        # Resolve crack indicator (red glow when near break)
        if self.resolve.fraction < 0.25 and not self.resolve.broken:
            pygame.draw.rect(surface, (200, 60, 20), r, 2)
        if self.resolve.broken:
            pygame.draw.rect(surface, (255, 180, 0), r, 3)

    def draw_health_bar(self, surface: pygame.Surface, cam: tuple[int, int]):
        if not self.alive:
            return
        ox, oy = cam
        bar_w = self.WIDTH
        bar_h = 4
        bx = int(self.x - bar_w // 2) - ox
        by = int(self.y - self.HEIGHT // 2) - oy - 10
        pygame.draw.rect(surface, (50, 10, 10), (bx, by, bar_w, bar_h))
        fill = max(0, int(bar_w * self.hp_fraction))
        pygame.draw.rect(surface, (180, 30, 30), (bx, by, fill, bar_h))
