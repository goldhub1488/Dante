"""
Dante — the player character.

PC control scheme (keyboard + mouse, Elden Ring layout):
  Move          WASD
  Sprint        Hold Shift + WASD
  Light attack  LMB
  Heavy attack  Shift + LMB
  Parry/Guard   RMB  (tap = parry window, hold = guard stance)
  Dodge/Roll    Space  (WASD direction; backstep if no movement)
  Cast verse    F / Middle Mouse
  Lock-on       Middle Mouse click / Z
  Cycle verse   Mouse wheel / Q (prev)
  Use Locket    R
  Interact      E
  Open Codex    Tab

Mouse position always drives facing_angle (where Dante looks and attacks),
overridden by lock-on target when locked.
"""

from __future__ import annotations
import math
from typing import Optional, TYPE_CHECKING

import pygame

from src.constants import (
    LIGHT_ATTACK_STARTUP, LIGHT_ATTACK_ACTIVE, LIGHT_ATTACK_RECOVERY,
    HEAVY_ATTACK_STARTUP, HEAVY_ATTACK_ACTIVE, HEAVY_ATTACK_RECOVERY,
    PARRY_WINDOW, PARRY_RECOVERY,
    IFRAMES_DODGE, DODGE_RECOVERY,
    LIGHT_ATTACK_COST, HEAVY_ATTACK_COST, DODGE_COST, PARRY_COST,
    METER_ON_DODGE_PERFECT,
    MOVE_SPEED, SPRINT_SPEED, SPRINT_STAMINA_RATE, SPRINT_MIN_STAMINA,
    GUARD_DAMAGE_REDUCTION, GUARD_STAMINA_COST, GUARD_STAMINA_ON_HIT,
    GOLD, DANTE_BLOOD, BEATRICE_GOLD,
    LOCKET_MAX_CHARGES,
)
from src.entities.entity import Entity, EntityState
from src.systems.combat import StaminaBar, MeterBar, HitType
from src.systems.verse_system import VerseCaster, DanteVerseBook
from src.systems.progression import ProgressionManager

DODGE_SPEED    = 7.0
ATTACK_REACH_L = 50   # light attack reach (pixels)
ATTACK_REACH_H = 68   # heavy attack reach
ATTACK_HALF_W  = 24   # half-width of hit cone


class DanteController:
    """
    Translates input events into Dante state transitions.
    Called from game.py on discrete events (mouse clicks, key presses)
    and each frame (held keys).
    """

    def __init__(self, dante: "Dante"):
        self.dante = dante

        # Per-frame held-key state (set by game.py each frame)
        self._held_move: tuple[float, float] = (0.0, 0.0)
        self._held_sprint: bool = False
        self._held_guard:  bool = False   # RMB currently down

        # RMB tracking — tap vs hold
        self._rmb_frames: int = 0         # frames RMB has been continuously held

    # ── Called once per frame by game.py ─────────────────────────────────────

    def tick(self):
        """Process per-frame held-key logic: movement, sprint, guard."""
        d = self.dante
        if not d.alive:
            return

        # Guard hold
        if self._held_guard and d.is_actionable:
            if d.state not in (EntityState.PARRYING,):
                d.set_state(EntityState.GUARDING, 0)
            self._rmb_frames += 1
        elif not self._held_guard and d.state == EntityState.GUARDING:
            d.set_state(EntityState.IDLE)
            self._rmb_frames = 0

        # Drain stamina for guard stance
        if d.state == EntityState.GUARDING:
            d.stamina.drain(GUARD_STAMINA_COST)

        # Movement (only when not locked in an action)
        dx, dy = self._held_move
        if d.state in (EntityState.IDLE, EntityState.MOVING,
                       EntityState.SPRINTING, EntityState.GUARDING):
            dist = math.hypot(dx, dy)
            if dist > 0 and not d.stamina.exhausted:
                sprinting = self._held_sprint and d.stamina.current >= SPRINT_MIN_STAMINA
                speed     = SPRINT_SPEED if sprinting else MOVE_SPEED
                d.vx = dx / dist * speed
                d.vy = dy / dist * speed
                new_state = EntityState.SPRINTING if sprinting else EntityState.MOVING
                if d.state != EntityState.GUARDING:
                    d.set_state(new_state)
                if sprinting:
                    d.stamina.drain(SPRINT_STAMINA_RATE)
                # facing (left/right) from movement only when not locked on
                if not d.lock_on_target:
                    d.facing = 1 if dx >= 0 else -1
            else:
                d.vx = d.vy = 0.0
                if d.state in (EntityState.MOVING, EntityState.SPRINTING):
                    d.set_state(EntityState.IDLE)

    # ── Discrete action requests (called from event handler) ─────────────────

    def request_light_attack(self):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(LIGHT_ATTACK_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.LIGHT_ATK, LIGHT_ATTACK_STARTUP)
        d._pending_hit_type = HitType.LIGHT

    def request_heavy_attack(self):
        d = self.dante
        if not d.is_actionable:
            return
        if not d.stamina.drain(HEAVY_ATTACK_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.HEAVY_ATK, HEAVY_ATTACK_STARTUP)
        d._pending_hit_type = HitType.HEAVY

    def on_rmb_press(self):
        """RMB pressed — start the parry window."""
        d = self.dante
        self._held_guard  = True
        self._rmb_frames  = 0
        if not d.is_actionable:
            return
        if not d.stamina.drain(PARRY_COST):
            return
        d.vx = d.vy = 0.0
        d.set_state(EntityState.PARRYING, PARRY_WINDOW)
        d._parry_active = True

    def on_rmb_release(self):
        """RMB released — exit guard."""
        self._held_guard = False
        d = self.dante
        if d.state == EntityState.GUARDING:
            d.set_state(EntityState.IDLE)

    def request_dodge(self):
        """Dodge in held WASD direction; backstep if no movement input."""
        d   = self.dante
        if d.state not in (EntityState.IDLE, EntityState.MOVING,
                           EntityState.SPRINTING, EntityState.GUARDING,
                           EntityState.LIGHT_RECOV, EntityState.HEAVY_RECOV):
            return
        if not d.stamina.drain(DODGE_COST):
            return
        dx, dy = self._held_move
        dist   = math.hypot(dx, dy)
        if dist > 0:
            d.vx = dx / dist * DODGE_SPEED
            d.vy = dy / dist * DODGE_SPEED
        else:
            # Backstep — opposite of facing direction
            d.vx = -math.cos(d.facing_angle) * DODGE_SPEED
            d.vy = -math.sin(d.facing_angle) * DODGE_SPEED
        d.set_state(EntityState.DODGING, IFRAMES_DODGE + DODGE_RECOVERY)
        d.iframes = IFRAMES_DODGE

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
        d      = self.dante
        healed = d.progression.locket.use(d.hp, d.max_hp)
        if healed > 0:
            d.heal(healed)
            d._locket_anim_timer = 40

    def cycle_verse(self, direction: int):
        book = self.dante.verse_book
        book.active_slot = (book.active_slot + direction) % book.MAX_HOTKEYS


class Dante(Entity):
    """
    The player entity — the only living (bleeding red) thing in Hell.
    Fencer-scholar bearing: upright, weight slightly back.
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

        # Combat state
        self._pending_hit_type: Optional[HitType] = None
        self._parry_active                         = False
        self._attack_angle: float                  = 0.0  # angle when attack was started

        # Lock-on
        self.lock_on_target: Optional[Entity] = None

        # Visual timers
        self._locket_anim_timer = 0
        self._finisher_name:   Optional[str] = None
        self._finisher_timer   = 0

        # Death marker
        self.death_pos: Optional[tuple] = None

        # In-combat timer (for resource decay)
        self._in_combat_timer = 0

        # Guard visual
        self._guard_flash = 0

    # ── Stat sync ────────────────────────────────────────────────────────────

    def sync_stats(self):
        st               = self.progression.stats
        self.max_hp      = st.max_hp
        self.stamina.max = st.max_stamina
        self.meter.max   = st.max_meter

    # ── Attack hitbox — angle-based ──────────────────────────────────────────

    def get_attack_hitbox(self) -> Optional[pygame.Rect]:
        if self.state not in (EntityState.LIGHT_ACTIVE, EntityState.HEAVY_ACTIVE):
            return None
        reach = ATTACK_REACH_H if self.state == EntityState.HEAVY_ACTIVE else ATTACK_REACH_L
        # Use the angle that was locked in when the attack started
        cx = self.x + math.cos(self._attack_angle) * reach * 0.65
        cy = self.y + math.sin(self._attack_angle) * reach * 0.65
        return pygame.Rect(int(cx - ATTACK_HALF_W), int(cy - ATTACK_HALF_W),
                           ATTACK_HALF_W * 2, ATTACK_HALF_W * 2)

    def get_pending_hit_type(self) -> Optional[HitType]:
        return self._pending_hit_type

    def is_parrying_now(self) -> bool:
        return self._parry_active and self.state == EntityState.PARRYING

    def is_guarding_now(self) -> bool:
        return self.state == EntityState.GUARDING

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self):
        super().update()
        if not self.alive:
            return

        in_c = self._in_combat_timer > 0
        self.stamina.update(in_c)
        self.meter.update(in_c)

        if self._in_combat_timer > 0:
            self._in_combat_timer -= 1

        # Lock-on auto-face
        if self.lock_on_target and self.lock_on_target.alive:
            dx = self.lock_on_target.x - self.x
            dy = self.lock_on_target.y - self.y
            self.facing_angle = math.atan2(dy, dx)
            self.facing = 1 if dx >= 0 else -1

        self._update_state_machine()
        self.controller.tick()

        if self._locket_anim_timer > 0:
            self._locket_anim_timer -= 1
        if self._finisher_timer > 0:
            self._finisher_timer -= 1
        else:
            self._finisher_name = None
        if self._guard_flash > 0:
            self._guard_flash -= 1

        # Advance verse cast
        if self.state == EntityState.CASTING:
            completed = self.caster.update()
            if completed:
                if completed.is_forbidden:
                    self.verse_book.apply_corruption(completed.corruption_gain)
                self.set_state(EntityState.IDLE)

    def _update_state_machine(self):
        if self.state == EntityState.LIGHT_ATK:
            if self.state_timer == 0:
                self._attack_angle = self.facing_angle  # lock aim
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
                self._attack_angle = self.facing_angle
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
                # If RMB still held, slide into guard; otherwise recover
                if self.controller._held_guard:
                    self.set_state(EntityState.GUARDING, 0)
                else:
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

    # ── Hit reception ─────────────────────────────────────────────────────────

    def receive_hit(self, raw_damage: float, hit_type: HitType,
                    attacker: Entity) -> bool:
        """Returns True if hit was parried (not just guarded)."""
        self._in_combat_timer = 180
        if self.is_invulnerable:
            return False

        # Perfect parry window
        if self.is_parrying_now():
            perfect = self.state_timer >= PARRY_WINDOW - 3
            self._parry_active = False
            self.meter.add(METER_ON_DODGE_PERFECT if perfect else 10.0)
            return True

        # Guard stance — absorbs half, costs stamina
        if self.is_guarding_now():
            blocked = raw_damage * GUARD_DAMAGE_REDUCTION
            self.take_damage(blocked)
            self.stamina.drain(GUARD_STAMINA_ON_HIT)
            self._guard_flash = 12
            return False

        # Open — full damage
        self.take_damage(raw_damage)
        if self.caster.is_casting:
            self.caster.interrupt(was_being_attacked=True)
            if self.caster.caesura_pending:
                self.meter.add(20.0)

        self.iframes = 12
        dur = 18 if hit_type == HitType.HEAVY else 10
        self.set_state(EntityState.FLINCH, dur)
        self.vx = (self.x - attacker.x) * 0.05
        self.vy = (self.y - attacker.y) * 0.05
        return False

    def on_death_hook(self):
        self.death_pos = (self.x, self.y)
        self.progression.ink.on_death(self.death_pos)

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface, cam: tuple[int, int]):
        if not self.alive:
            return
        ox, oy = cam
        r = pygame.Rect(
            int(self.x - self.WIDTH // 2) - ox,
            int(self.y - self.HEIGHT // 2) - oy,
            self.WIDTH, self.HEIGHT,
        )

        # Corruption colour shift
        tier     = self.verse_book.corruption_tier
        base_col = list(self.SPRITE_COLOR)
        if tier >= 1:
            base_col[2] = max(80, base_col[2] - tier * 20)
        pygame.draw.rect(surface, tuple(base_col), r)

        # Locket glow
        if self._locket_anim_timer > 0:
            alpha = int(200 * self._locket_anim_timer / 40)
            glow  = pygame.Surface((self.WIDTH + 8, self.HEIGHT + 8), pygame.SRCALPHA)
            glow.fill((*BEATRICE_GOLD, alpha))
            surface.blit(glow, (r.x - 4, r.y - 4))

        # Parry flash (blue)
        if self.is_parrying_now():
            pygame.draw.rect(surface, (220, 220, 255), r, 3)

        # Guard flash (silver)
        if self._guard_flash > 0:
            pygame.draw.rect(surface, (200, 210, 230), r, 2)

        # Guard stance tint
        if self.is_guarding_now():
            pygame.draw.rect(surface, (160, 175, 200), r, 2)

        # Sprint trail (faint parchment ghost slightly behind)
        if self.state == EntityState.SPRINTING:
            ghost = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
            ghost.fill((200, 185, 155, 60))
            tx = r.x - int(math.cos(self.facing_angle) * 10)
            ty = r.y - int(math.sin(self.facing_angle) * 10)
            surface.blit(ghost, (tx, ty))

        # Corruption marks
        if tier >= 2:
            pygame.draw.rect(surface, (20, 5, 30), r, 2)

        # Facing dot — mouse-aim direction
        fdx = int(math.cos(self.facing_angle) * 10)
        fdy = int(math.sin(self.facing_angle) * 10)
        pygame.draw.circle(surface, (240, 240, 200),
                           (r.centerx + fdx, r.centery + fdy), 3)

        # Attack arc (gold outline of hitbox)
        ahb = self.get_attack_hitbox()
        if ahb:
            draw_r = pygame.Rect(ahb.x - ox, ahb.y - oy, ahb.width, ahb.height)
            pygame.draw.rect(surface, GOLD, draw_r, 1)

    def draw_death_page(self, surface: pygame.Surface, cam: tuple[int, int]):
        if self.death_pos is None or not self.progression.ink.has_page:
            return
        ox, oy = cam
        px = int(self.death_pos[0]) - ox
        py = int(self.death_pos[1]) - oy
        pygame.draw.rect(surface, (220, 210, 180), (px - 10, py - 14, 20, 28))
        pygame.draw.rect(surface, (100, 80, 50),   (px - 10, py - 14, 20, 28), 1)
