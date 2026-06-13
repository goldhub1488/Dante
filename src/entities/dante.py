"""
Dante — the player character.

A poet who learned to fight: movement is upright, off-hand often holds
a small book. Early-game animations carry strain; late-game shows mastery.
Animation sets upgrade subtly with stat thresholds (handled in progression).
"""

from __future__ import annotations
import math
from enum import Enum, auto
from typing import Optional

import pygame

from src.constants import (
    LIGHT_ATTACK_STARTUP, LIGHT_ATTACK_ACTIVE, LIGHT_ATTACK_RECOVERY,
    HEAVY_ATTACK_STARTUP, HEAVY_ATTACK_ACTIVE, HEAVY_ATTACK_RECOVERY,
    PARRY_WINDOW, PARRY_RECOVERY,
    IFRAMES_DODGE, DODGE_RECOVERY,
    LIGHT_ATTACK_COST, HEAVY_ATTACK_COST, DODGE_COST, PARRY_COST,
    METER_ON_DODGE_PERFECT,
    CAESURA_WINDOW, GOLD, CRIMSON, DANTE_BLOOD, BEATRICE_GOLD,
    LOCKET_MAX_CHARGES,
)
from src.entities.entity import Entity, EntityState
from src.systems.combat import StaminaBar, MeterBar, HitType, HitEvent
from src.systems.verse_system import VerseCaster, DanteVerseBook
from src.systems.progression import ProgressionManager


MOVE_SPEED   = 3.2
DODGE_SPEED  = 7.0
ATTACK_REACH = 60   # pixels, for the generated attack hitbox


class DanteController:
    """
    Translates raw input into Dante's state transitions.
    Called by the game loop with discrete action requests.
    """

    def __init__(self, dante: "Dante"):
        self.dante = dante
        self._attack_queue: Optional[str] = None   # "light" | "heavy" | None

    # ── Actions ──────────────────────────────────────────────────────────────

    def request_move(self, dx: float, dy: float):
        d = self.dante
        if not d.is_actionable or d.stamina.exhausted:
            return
        dist = math.hypot(dx, dy)
        if dist > 0:
            d.vx = dx / dist * MOVE_SPEED
            d.vy = dy / dist * MOVE_SPEED
            d.facing = 1 if dx >= 0 else -1
            d.set_state(EntityState.MOVING)
        else:
            d.vx = d.vy = 0.0
            if d.state == EntityState.MOVING:
                d.set_state(EntityState.IDLE)

    def request_light_attack(self):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(LIGHT_ATTACK_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP)
        d._arm_attack(HitType.LIGHT)

    def request_heavy_attack(self):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(HEAVY_ATTACK_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.HEAVY_ATK, HEAVY_ATTACK_STARTUP)
        d._arm_attack(HitType.HEAVY)

    def request_dodge(self, dx: float, dy: float):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(DODGE_COST):
            return
        dist = math.hypot(dx, dy)
        if dist > 0:
            d.vx = dx / dist * DODGE_SPEED
            d.vy = dy / dist * DODGE_SPEED
        else:
            d.vx = d.facing * DODGE_SPEED
            d.vy = 0.0
        d.set_state(EntityState.DODGING, IFRAMES_DODGE + DODGE_RECOVERY)
        d.iframes = IFRAMES_DODGE

    def request_parry(self):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(PARRY_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.PARRYING, PARRY_WINDOW)
        d._parry_active = True

    def request_cast(self) -> bool:
        d = self.dante
        if d.verse_book.active_verse is None:
            return False
        if not d.is_actionable:
            return False
        verse = d.verse_book.active_verse
        if not d.caster.begin_cast(verse, d.meter.current):
            return False
        d.set_state(EntityState.CASTING, verse.cast_frames)
        d.meter.spend(verse.meter_cost)
        return True

    def request_locket(self):
        d = self.dante
        healed = d.progression.locket.use(d.hp, d.max_hp)
        if healed > 0:
            d.heal(healed)
            d._locket_anim_timer = 40

    def request_cycle_verse(self, direction: int = 1):
        book = self.dante.verse_book
        book.active_slot = (book.active_slot + direction) % book.MAX_HOTKEYS


class Dante(Entity):
    """
    The player entity. Fencer-scholar body language.
    The only living (bleeding red) thing in Hell.
    """

    SPRITE_COLOR = (200, 185, 155)
    WIDTH        = 32
    HEIGHT       = 44

    def __init__(self, x: float, y: float):
        self.progression = ProgressionManager()
        st = self.progression.stats

        super().__init__(
            x, y,
            max_hp=st.max_hp,
            max_resolve=150.0,
            resolve_regen_delay=60,
            resolve_regen_rate=0.8,
        )

        self.name      = "Dante"
        self.archetype = ""

        self.stamina = StaminaBar(st.max_stamina)
        self.meter   = MeterBar(st.max_meter)

        self.verse_book = DanteVerseBook()
        self.caster     = VerseCaster()

        self.controller = DanteController(self)

        # Attack data
        self._pending_hit_type: Optional[HitType] = None
        self._parry_active = False

        # Visual timers
        self._locket_anim_timer = 0
        self._finisher_name: Optional[str] = None
        self._finisher_timer  = 0

        # Ink page marker (drawn in world)
        self.death_pos: Optional[tuple] = None

        # Track in-combat for resource decay
        self._in_combat_timer = 0

    # ── Stat sync ────────────────────────────────────────────────────────────

    def sync_stats(self):
        """Call after leveling up to resize max bars."""
        st = self.progression.stats
        self.max_hp          = st.max_hp
        self.stamina.max     = st.max_stamina
        self.meter.max       = st.max_meter

    # ── Combat entry points ──────────────────────────────────────────────────

    def _arm_attack(self, hit_type: HitType):
        self._pending_hit_type = hit_type

    def get_attack_hitbox(self) -> Optional[pygame.Rect]:
        """Returns the live attack rect when in ACTIVE frames, else None."""
        if self.state not in (EntityState.LIGHT_ACTIVE, EntityState.HEAVY_ACTIVE):
            return None
        reach = ATTACK_REACH if self.state == EntityState.HEAVY_ACTIVE else ATTACK_REACH - 10
        if self.facing == 1:
            return pygame.Rect(int(self.x), int(self.y - 16), reach, 32)
        else:
            return pygame.Rect(int(self.x - reach), int(self.y - 16), reach, 32)

    def get_pending_hit_type(self) -> Optional[HitType]:
        return self._pending_hit_type

    def is_parrying_now(self) -> bool:
        return self._parry_active and self.state == EntityState.PARRYING

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self):
        super().update()
        if not self.alive:
            return

        st   = self.progression.stats
        in_c = self._in_combat_timer > 0

        self.stamina.update(in_c)
        self.meter.update(in_c)

        if self._in_combat_timer > 0:
            self._in_combat_timer -= 1

        self._update_state_machine()

        if self._locket_anim_timer > 0:
            self._locket_anim_timer -= 1

        if self._finisher_timer > 0:
            self._finisher_timer -= 1
        else:
            self._finisher_name = None

        # Advance cast
        if self.state == EntityState.CASTING:
            completed = self.caster.update()
            if completed:
                self._fire_verse(completed)
                self.set_state(EntityState.IDLE)

    def _update_state_machine(self):
        """Advance timed states through their phases."""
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

        elif self.state == EntityState.PARRYING:
            if self.state_timer == 0:
                self._parry_active = False
                self.set_state(EntityState.PARRY_RECOV, PARRY_RECOVERY)
        elif self.state == EntityState.PARRY_RECOV:
            if self.state_timer == 0:
                self.set_state(EntityState.IDLE)

        elif self.state == EntityState.DODGING:
            if self.state_timer == 0:
                self.vx = self.vy = 0.0
                self.set_state(EntityState.IDLE)

        elif self.state in (EntityState.FLINCH, EntityState.STAGGER):
            if self.state_timer == 0:
                self.set_state(EntityState.IDLE)
                self.vx = self.vy = 0.0

    def _fire_verse(self, verse):
        """Apply verse effect — placeholder for spell system integration."""
        if verse.is_forbidden:
            self.verse_book.apply_corruption(verse.corruption_gain)
        self._active_verse_fx = (verse, 60)   # drawn by game layer for 60 frames

    def receive_hit(self, raw_damage: float, hit_type: HitType, attacker: Entity) -> bool:
        """
        Called by combat engine with incoming damage.
        Returns True if parried.
        """
        self._in_combat_timer = 180
        if self.is_invulnerable:
            return False

        parried = False
        perfect = False

        if self.is_parrying_now():
            parried = True
            perfect = self.state_timer >= PARRY_WINDOW - 3   # last 3 frames = perfect
            self._parry_active = False
            self.meter.add(METER_ON_DODGE_PERFECT if perfect else 10.0)
        else:
            self.take_damage(raw_damage)
            if self.caster.is_casting:
                self.caster.interrupt(was_being_attacked=True)
                if self.caster.caesura_pending:
                    self.meter.add(20.0)  # Caesura reward

            self.iframes = 12
            reaction_dur = 18 if hit_type == HitType.HEAVY else 10
            self.set_state(EntityState.FLINCH, reaction_dur)
            self.vx = (self.x - attacker.x) * 0.05
            self.vy = (self.y - attacker.y) * 0.05

        return parried

    def on_death_hook(self):
        self.death_pos = (self.x, self.y)
        self.progression.ink.on_death(self.death_pos)

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int]):
        if not self.alive:
            return
        ox, oy = camera_offset
        r = pygame.Rect(
            int(self.x - self.WIDTH // 2) - ox,
            int(self.y - self.HEIGHT // 2) - oy,
            self.WIDTH, self.HEIGHT,
        )
        # Base colour shifts with corruption tier
        tier = self.verse_book.corruption_tier
        base_col = list(self.SPRITE_COLOR)
        if tier >= 1:
            base_col[2] = max(80, base_col[2] - tier * 20)
        pygame.draw.rect(surface, tuple(base_col), r)

        # Locket glow
        if self._locket_anim_timer > 0:
            alpha = int(200 * self._locket_anim_timer / 40)
            glow  = pygame.Surface((self.WIDTH + 8, self.HEIGHT + 8), pygame.SRCALPHA)
            glow.fill((BEATRICE_GOLD[0], BEATRICE_GOLD[1], BEATRICE_GOLD[2], alpha))
            surface.blit(glow, (r.x - 4, r.y - 4))

        # Parry flash
        if self.is_parrying_now():
            pygame.draw.rect(surface, (220, 220, 255), r, 3)

        # Corruption glyph (black text marks)
        if tier >= 2:
            pygame.draw.rect(surface, (20, 5, 30), r, 2)

        # Facing indicator (dot at front)
        cx = r.centerx + (8 if self.facing == 1 else -8)
        cy = r.centery
        pygame.draw.circle(surface, (240, 240, 200), (cx, cy), 3)

        # Attack arc visualisation (debug-style hitbox in gold)
        ahb = self.get_attack_hitbox()
        if ahb:
            draw_r = pygame.Rect(ahb.x - ox, ahb.y - oy, ahb.width, ahb.height)
            pygame.draw.rect(surface, GOLD, draw_r, 1)

    def draw_death_page(self, surface: pygame.Surface, cam: tuple[int, int]):
        """Draws the torn-page Ink marker at the death site."""
        if self.death_pos is None or not self.progression.ink.has_page:
            return
        ox, oy = cam
        px = int(self.death_pos[0]) - ox
        py = int(self.death_pos[1]) - oy
        pygame.draw.rect(surface, (220, 210, 180), (px - 10, py - 14, 20, 28), 0)
        pygame.draw.rect(surface, (100, 80, 50), (px - 10, py - 14, 20, 28), 1)
