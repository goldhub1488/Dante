"""
Enemy entities — patrol/aggro AI, sin-behaviour patterns.

Each Circle's enemies move in the rhythm of their sin:
  Lustful  → wind-dragged, swept arcs, never planted
  Gluttons → total-commitment lunges, long recovery
  Avaricious → fight one-handed around hoarded burden (built-in weak side)
  Wrathful   → animation-cancel aggressively, flail past self-harm point
  Traitors   → stiff frost-locked joints, shatter free mid-combo (phase 2 tell)
"""

from __future__ import annotations
import math
import random
from enum import Enum, auto
from typing import Optional

import pygame

from src.constants import (
    ARCHETYPE_NEUTRAL, ARCHETYPE_LUSTFUL, ARCHETYPE_GLUTTON,
    ARCHETYPE_AVARICIOUS, ARCHETYPE_WRATHFUL, ARCHETYPE_HERETIC,
    ARCHETYPE_VIOLENT, ARCHETYPE_FRAUDSTER, ARCHETYPE_TRAITOR, ARCHETYPE_DEMON,
    CONTRAPASSO, ASH_GREY, HELLFIRE, FROST_BLUE, GOLD_DIM,
    LIGHT_ATTACK_ACTIVE, LIGHT_ATTACK_STARTUP, LIGHT_ATTACK_RECOVERY,
    HEAVY_ATTACK_STARTUP, HEAVY_ATTACK_ACTIVE, HEAVY_ATTACK_RECOVERY,
)
from src.entities.entity import Entity, EntityState
from src.systems.combat import StaminaBar, HitType


class AIState(Enum):
    PATROL  = auto()
    ALERT   = auto()   # heard something
    AGGRO   = auto()   # chasing
    ATTACK  = auto()
    RETREAT = auto()
    STUNNED = auto()
    DEAD    = auto()


ARCHETYPE_COLOR = {
    ARCHETYPE_NEUTRAL:    (90, 88, 84),
    ARCHETYPE_LUSTFUL:    (110, 80, 130),
    ARCHETYPE_GLUTTON:    (80, 100, 70),
    ARCHETYPE_AVARICIOUS: (130, 110, 30),
    ARCHETYPE_WRATHFUL:   (140, 40, 30),
    ARCHETYPE_HERETIC:    (160, 80, 20),
    ARCHETYPE_VIOLENT:    (100, 30, 20),
    ARCHETYPE_FRAUDSTER:  (70, 90, 80),
    ARCHETYPE_TRAITOR:    (80, 100, 130),
    ARCHETYPE_DEMON:      (60, 20, 80),
}


class EnemyAI:
    """
    Behaviour tree–like AI controller wired to an Enemy entity.
    Each archetype overrides _decide_action for sin-specific patterns.
    """

    AGGRO_RANGE  = 280.0
    ATTACK_RANGE = 72.0
    PATROL_SPEED = 1.0
    CHASE_SPEED  = 2.2

    def __init__(self, enemy: "Enemy"):
        self.enemy    = enemy
        self.ai_state = AIState.PATROL
        self._timer   = 0
        self._patrol_target: tuple[float, float] = (enemy.x, enemy.y)
        self._patrol_home   = (enemy.x, enemy.y)
        self._patrol_radius = 120.0
        self._attack_cooldown = 0

    def update(self, target: Optional[Entity]):
        e = self.enemy
        if not e.alive:
            self.ai_state = AIState.DEAD
            return

        self._timer            -= 1
        self._attack_cooldown  -= 1

        if self.ai_state == AIState.PATROL:
            self._do_patrol()
            if target and e.distance_to(target) < self.AGGRO_RANGE:
                self.ai_state = AIState.AGGRO

        elif self.ai_state == AIState.AGGRO:
            if target is None or not target.alive:
                self.ai_state = AIState.PATROL
                return
            dist = e.distance_to(target)
            if dist < self.ATTACK_RANGE and self._attack_cooldown <= 0:
                self.ai_state = AIState.ATTACK
                self._decide_action(target)
            else:
                e.move_toward(target.x, target.y, self.CHASE_SPEED)
                e.facing = 1 if target.x > e.x else -1

        elif self.ai_state == AIState.ATTACK:
            if e.is_actionable:
                self.ai_state = AIState.AGGRO
                self._attack_cooldown = self._base_attack_cooldown()

        elif self.ai_state == AIState.STUNNED:
            if self._timer <= 0:
                self.ai_state = AIState.AGGRO

    def _do_patrol(self):
        e = self.enemy
        if self._timer <= 0:
            angle = random.uniform(0, 2 * math.pi)
            r     = random.uniform(40, self._patrol_radius)
            self._patrol_target = (
                self._patrol_home[0] + math.cos(angle) * r,
                self._patrol_home[1] + math.sin(angle) * r,
            )
            self._timer = random.randint(80, 180)
        dist = math.hypot(
            self._patrol_target[0] - e.x,
            self._patrol_target[1] - e.y,
        )
        if dist > 8:
            e.move_toward(self._patrol_target[0], self._patrol_target[1],
                          self.PATROL_SPEED)
        else:
            e.stop()
            e.set_state(EntityState.IDLE)

    def _decide_action(self, target: Entity):
        """Default: choose light or heavy based on enemy HP."""
        e = self.enemy
        e.facing = 1 if target.x > e.x else -1
        if e.hp_fraction < 0.4 and random.random() < 0.4:
            e.set_state(EntityState.HEAVY_ATK, HEAVY_ATTACK_STARTUP)
            e._pending_hit_type = HitType.HEAVY
        else:
            e.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP)
            e._pending_hit_type = HitType.LIGHT

    def _base_attack_cooldown(self) -> int:
        return 60

    def on_stun(self, frames: int):
        self.ai_state = AIState.STUNNED
        self._timer   = frames


class LustfulAI(EnemyAI):
    """Wind-dragged, never planted — attacks in swept arcs, hard to track."""
    AGGRO_RANGE  = 320.0
    CHASE_SPEED  = 3.0

    def _decide_action(self, target: Entity):
        e = self.enemy
        e.facing = 1 if target.x > e.x else -1
        # Wind-swept arc: dash past the target while attacking
        overshoot = 30 * e.facing
        e.vx = overshoot * 0.15
        e.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP)
        e._pending_hit_type = HitType.LIGHT


class GluttonAI(EnemyAI):
    """Total-commitment lunge — long helpless recovery. Wide vulnerable window."""
    ATTACK_RANGE = 100.0

    def _decide_action(self, target: Entity):
        e = self.enemy
        # Full-body lunge: big vx, always heavy
        e.facing = 1 if target.x > e.x else -1
        e.vx     = e.facing * 5.0
        e.set_state(EntityState.HEAVY_ATK, HEAVY_ATTACK_STARTUP)
        e._pending_hit_type = HitType.HEAVY

    def _base_attack_cooldown(self) -> int:
        return 110   # long recovery


class AvariciousAI(EnemyAI):
    """Fights with one hand (burden in the other) — clear weak side."""
    WEAK_SIDE = -1   # always attack from left; right side is unguarded

    def _decide_action(self, target: Entity):
        e = self.enemy
        # Always approach from the weighted side; weak side has no guard
        e.facing = self.WEAK_SIDE
        e.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP)
        e._pending_hit_type = HitType.LIGHT


class WrathfulAI(EnemyAI):
    """Aggressive cancel — rapid chains, flails past its own swing to self-harm."""
    AGGRO_RANGE   = 340.0
    ATTACK_RANGE  = 80.0
    _cancel_window = 0

    def _decide_action(self, target: Entity):
        e = self.enemy
        e.facing = 1 if target.x > e.x else -1
        e.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP - 4)  # faster startup
        e._pending_hit_type = HitType.LIGHT
        self._cancel_window  = 10

    def update(self, target):
        super().update(target)
        # Aggressive cancel: can chain into another attack before full recovery
        e = self.enemy
        if (e.state == EntityState.LIGHT_RECOV
                and self._cancel_window > 0
                and target and e.distance_to(target) < self.ATTACK_RANGE
                and self._attack_cooldown <= 0):
            self._cancel_window  = 0
            self._decide_action(target)
            self._attack_cooldown = 40


class TraitorAI(EnemyAI):
    """
    Frost-locked joints — stiff, predictable.
    Phase 2 tell: joints 'shatter' free → becomes faster and erratic.
    """
    _phase2 = False

    def update(self, target):
        e = self.enemy
        if not self._phase2 and e.hp_fraction < 0.5:
            self._phase2     = True
            self.CHASE_SPEED = 3.5   # shatters free → fast
            e._frost_shatter  = True  # visual cue

        super().update(target)

    def _decide_action(self, target: Entity):
        e = self.enemy
        e.facing = 1 if target.x > e.x else -1
        if self._phase2:
            # Shattered: rapid combo
            e.set_state(EntityState.LIGHT_ATK, max(4, LIGHT_ATTACK_STARTUP - 6))
            e._pending_hit_type = HitType.LIGHT
        else:
            # Stiff: slow predictable heavy (minimum 28 startup frames → very readable)
            e.set_state(EntityState.HEAVY_ATK, HEAVY_ATTACK_STARTUP + 8)
            e._pending_hit_type = HitType.HEAVY

    def _base_attack_cooldown(self) -> int:
        return 45 if self._phase2 else 90


AI_CLASS = {
    ARCHETYPE_LUSTFUL:    LustfulAI,
    ARCHETYPE_GLUTTON:    GluttonAI,
    ARCHETYPE_AVARICIOUS: AvariciousAI,
    ARCHETYPE_WRATHFUL:   WrathfulAI,
    ARCHETYPE_TRAITOR:    TraitorAI,
}


class Enemy(Entity):
    """Base enemy entity."""

    WIDTH  = 36
    HEIGHT = 44

    def __init__(
        self,
        x: float, y: float,
        archetype: str = ARCHETYPE_NEUTRAL,
        max_hp: float = 120.0,
        max_resolve: float = 80.0,
        damage: float = 25.0,
        ink_drop: float = 80.0,
        name: str = "",
    ):
        super().__init__(x, y, max_hp, max_resolve,
                         resolve_regen_delay=90, resolve_regen_rate=0.4)
        self.archetype  = archetype
        self.damage     = damage
        self.ink_drop   = ink_drop
        self.name       = name or archetype.capitalize()

        ai_cls       = AI_CLASS.get(archetype, EnemyAI)
        self.ai      = ai_cls(self)

        self.SPRITE_COLOR = ARCHETYPE_COLOR.get(archetype, ASH_GREY)

        self._pending_hit_type: Optional[HitType] = None
        self._frost_shatter = False   # Traitor phase-2 visual

    # ── Attack hitbox ────────────────────────────────────────────────────────

    def get_attack_hitbox(self) -> Optional[pygame.Rect]:
        if self.state not in (EntityState.LIGHT_ACTIVE, EntityState.HEAVY_ACTIVE):
            return None
        reach = 55 if self.state == EntityState.HEAVY_ACTIVE else 45
        if self.facing == 1:
            return pygame.Rect(int(self.x), int(self.y - 14), reach, 28)
        else:
            return pygame.Rect(int(self.x - reach), int(self.y - 14), reach, 28)

    def get_pending_hit_type(self) -> Optional[HitType]:
        return self._pending_hit_type

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self, target: Optional[Entity] = None):
        super().update()
        if not self.alive:
            return

        if target:
            self.ai.update(target)

        self._update_state_machine()
        self.apply_velocity()

    def _update_state_machine(self):
        if self.state == EntityState.LIGHT_ATK:
            if self.state_timer == 0:
                self.set_state(EntityState.LIGHT_ACTIVE, LIGHT_ATTACK_ACTIVE)
        elif self.state == EntityState.LIGHT_ACTIVE:
            if self.state_timer == 0:
                self._pending_hit_type = None
                self.set_state(EntityState.LIGHT_RECOV, LIGHT_ATTACK_RECOVERY)
        elif self.state == EntityState.LIGHT_RECOV:
            if self.state_timer == 0:
                self.set_state(EntityState.IDLE)
                self.vx = self.vy = 0.0

        elif self.state == EntityState.HEAVY_ATK:
            if self.state_timer == 0:
                self.set_state(EntityState.HEAVY_ACTIVE, HEAVY_ATTACK_ACTIVE)
        elif self.state == EntityState.HEAVY_ACTIVE:
            if self.state_timer == 0:
                self._pending_hit_type = None
                self.set_state(EntityState.HEAVY_RECOV, HEAVY_ATTACK_RECOVERY)
        elif self.state == EntityState.HEAVY_RECOV:
            if self.state_timer == 0:
                self.set_state(EntityState.IDLE)
                self.vx = self.vy = 0.0

        elif self.state in (EntityState.FLINCH, EntityState.STAGGER):
            if self.state_timer == 0:
                self.set_state(EntityState.IDLE)
                self.vx = self.vy = 0.0

    def receive_hit(self, raw_damage: float, hit_type: HitType) -> bool:
        if self.is_invulnerable or not self.alive:
            return False
        self.take_damage(raw_damage)
        self.resolve.damage(
            {HitType.LIGHT: 10, HitType.HEAVY: 30, HitType.VERSE: 15}
            .get(hit_type, 10)
        )
        reaction_frames = 20 if hit_type == HitType.HEAVY else 10
        self.set_state(EntityState.FLINCH, reaction_frames)
        self.iframes = 8
        return False

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int]):
        super().draw(surface, camera_offset)
        if not self.alive:
            return
        ox, oy = camera_offset

        # Frost-shatter shimmer for traitors in phase 2
        if self._frost_shatter:
            r = pygame.Rect(
                int(self.x - self.WIDTH // 2) - ox,
                int(self.y - self.HEIGHT // 2) - oy,
                self.WIDTH, self.HEIGHT,
            )
            pygame.draw.rect(surface, FROST_BLUE, r, 2)

        # Wind-drift overlay for lustful (horizontal stretch)
        if self.archetype == ARCHETYPE_LUSTFUL and self.ai.ai_state == AIState.AGGRO:
            r = pygame.Rect(
                int(self.x - self.WIDTH // 2 - 4) - ox,
                int(self.y - self.HEIGHT // 2) - oy,
                self.WIDTH + 8, self.HEIGHT,
            )
            pygame.draw.rect(surface, ARCHETYPE_COLOR[ARCHETYPE_LUSTFUL], r, 1)

        self.draw_health_bar(surface, camera_offset)

        # Resolve bar (wax seal crack — drawn as thin bar below health)
        if not self.resolve.broken:
            bar_w = self.WIDTH
            bx    = int(self.x - bar_w // 2) - ox
            by    = int(self.y - self.HEIGHT // 2) - oy - 16
            pygame.draw.rect(surface, (40, 30, 10), (bx, by, bar_w, 3))
            fill = max(0, int(bar_w * self.resolve.fraction))
            pygame.draw.rect(surface, (160, 120, 20), (bx, by, fill, 3))


def spawn_enemy(circle_id: int, x: float, y: float) -> Enemy:
    """Factory: return an appropriate enemy for the given circle."""
    mapping = {
        0:  (ARCHETYPE_NEUTRAL,    80,  60,  20, "Neutral Shade"),
        1:  (ARCHETYPE_NEUTRAL,    90,  70,  30, "Limbo Wanderer"),
        2:  (ARCHETYPE_LUSTFUL,   110,  80,  40, "Storm-Wraith"),
        3:  (ARCHETYPE_GLUTTON,   130, 100,  55, "Rain-Soaked Shade"),
        4:  (ARCHETYPE_AVARICIOUS,120,  90,  50, "Hoarder Brute"),
        5:  (ARCHETYPE_WRATHFUL,  115,  85,  45, "Marsh-Fury"),
        6:  (ARCHETYPE_HERETIC,   140, 110,  60, "Tomb-Risen"),
        7:  (ARCHETYPE_VIOLENT,   150, 120,  70, "Blood-Wader"),
        8:  (ARCHETYPE_FRAUDSTER, 160, 130,  80, "Trench-Crawler"),
        9:  (ARCHETYPE_TRAITOR,   180, 150,  90, "Ice-Locked Soul"),
        10: (ARCHETYPE_TRAITOR,   200, 160, 100, "Deep Traitor"),
    }
    arch, hp, resolve, damage, name = mapping.get(circle_id, mapping[0])
    return Enemy(x, y, arch, hp, resolve, damage,
                 ink_drop=50 + circle_id * 20, name=name)
