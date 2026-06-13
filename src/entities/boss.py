"""
Boss entities — multi-phase wardens of each Circle.

Every boss intro is a 15–25 second non-skippable single-camera reveal.
Boss attacks have minimum 20 frames of readable wind-up.
Phase transitions are architectural — the arena itself changes.
"""

from __future__ import annotations
import math
import random
from enum import Enum, auto
from typing import Optional, List

import pygame

from src.constants import (
    HEAVY_ATTACK_STARTUP, HEAVY_ATTACK_ACTIVE, HEAVY_ATTACK_RECOVERY,
    LIGHT_ATTACK_STARTUP, LIGHT_ATTACK_ACTIVE, LIGHT_ATTACK_RECOVERY,
    GOLD, HELLFIRE, FROST_BLUE, FROST_WHITE, SILVER,
    ARCHETYPE_DEMON,
)
from src.entities.entity import Entity, EntityState
from src.systems.combat import HitType


class BossPhase(Enum):
    INTRO  = auto()
    P1     = auto()
    P2     = auto()
    P3     = auto()
    DEAD   = auto()


class BossAttack:
    """Data for a single boss attack move."""
    def __init__(
        self,
        name:        str,
        wind_up:     int,   # must be >= 20 frames (GDD rule)
        active:      int,
        recovery:    int,
        damage:      float,
        reach:       int,
        hit_type:    HitType = HitType.HEAVY,
        description: str = "",
    ):
        self.name        = name
        self.wind_up     = max(20, wind_up)   # hard minimum per GDD
        self.active      = active
        self.recovery    = recovery
        self.damage      = damage
        self.reach       = reach
        self.hit_type    = hit_type
        self.description = description


class Boss(Entity):
    """
    Base boss class. Subclasses define their phase transitions and movesets.
    """

    WIDTH  = 72
    HEIGHT = 88
    SPRITE_COLOR = (100, 40, 80)

    def __init__(
        self,
        x: float, y: float,
        name: str,
        circle_id: int,
        max_hp: float = 1500.0,
    ):
        super().__init__(
            x, y, max_hp,
            max_resolve      = 200.0,
            resolve_regen_delay = 120,
            resolve_regen_rate  = 0.3,
        )
        self.name         = name
        self.circle_id    = circle_id
        self.archetype    = ARCHETYPE_DEMON
        self.poise        = 80.0

        self.phase        = BossPhase.INTRO
        self._intro_timer = 90    # 1.5 s @ 60fps (up to 25s for set pieces)
        self._phase_timer = 0
        self._attack_cd   = 0
        self._active_attack: Optional[BossAttack] = None
        self._attacks: List[BossAttack] = self._define_attacks()

        self.ink_drop = 1500 + circle_id * 200

    def _define_attacks(self) -> List[BossAttack]:
        return [
            BossAttack("Overhead Smash", wind_up=24, active=8, recovery=30,
                       damage=60.0, reach=90, hit_type=HitType.HEAVY),
            BossAttack("Wide Sweep",     wind_up=20, active=10, recovery=24,
                       damage=40.0, reach=110, hit_type=HitType.LIGHT),
        ]

    def _phase_threshold(self) -> Optional[float]:
        """HP fraction at which to advance to next phase. None = no transition."""
        return 0.5

    def _enter_phase(self, phase: BossPhase):
        self.phase        = phase
        self._phase_timer = 60   # brief invuln / roar animation
        self.iframes      = 60

    def update(self, target: Optional[Entity] = None):
        super().update()
        if not self.alive:
            self.phase = BossPhase.DEAD
            return

        if self._attack_cd > 0:
            self._attack_cd -= 1

        # Intro
        if self.phase == BossPhase.INTRO:
            self._intro_timer -= 1
            if self._intro_timer <= 0:
                self._enter_phase(BossPhase.P1)
            return

        # Phase transition
        if self._phase_timer > 0:
            self._phase_timer -= 1
            return

        thresh = self._phase_threshold()
        if thresh and self.phase == BossPhase.P1 and self.hp_fraction < thresh:
            self._enter_phase(BossPhase.P2)
            return

        if self.phase == BossPhase.P2 and self.hp_fraction < 0.2:
            self._enter_phase(BossPhase.P3)
            return

        # Combat AI
        self._update_attack_state()
        if target and self.is_actionable and self._attack_cd <= 0:
            self._choose_attack(target)

        self._move_toward_target(target)

    def _update_attack_state(self):
        if self._active_attack is None:
            return
        a = self._active_attack
        if self.state == EntityState.HEAVY_ATK and self.state_timer == 0:
            self.set_state(EntityState.HEAVY_ACTIVE, a.active)
        elif self.state == EntityState.HEAVY_ACTIVE and self.state_timer == 0:
            self._active_attack = None
            self._pending_hit_type = None
            self.set_state(EntityState.HEAVY_RECOV, a.recovery)
        elif self.state == EntityState.HEAVY_RECOV and self.state_timer == 0:
            self.set_state(EntityState.IDLE)
            self.vx = self.vy = 0.0

    def _choose_attack(self, target: Entity):
        dist = self.distance_to(target)
        attacks = [a for a in self._attacks if dist <= a.reach * 1.5]
        if not attacks:
            return
        attack = random.choice(attacks)
        self._active_attack  = attack
        self._pending_hit_type = attack.hit_type
        self.set_state(EntityState.HEAVY_ATK, attack.wind_up)
        cd_base = {BossPhase.P1: 80, BossPhase.P2: 60, BossPhase.P3: 45}
        self._attack_cd = cd_base.get(self.phase, 80)

    def _move_toward_target(self, target: Optional[Entity]):
        if target is None or not self.is_actionable:
            return
        dist = self.distance_to(target)
        speed = 1.5 if self.phase == BossPhase.P1 else 2.0
        if dist > 80:
            self.move_toward(target.x, target.y, speed)
        else:
            self.stop()

    def get_attack_hitbox(self) -> Optional[pygame.Rect]:
        if self.state != EntityState.HEAVY_ACTIVE or self._active_attack is None:
            return None
        a = self._active_attack
        if self.facing == 1:
            return pygame.Rect(int(self.x), int(self.y - 28), a.reach, 56)
        else:
            return pygame.Rect(int(self.x - a.reach), int(self.y - 28), a.reach, 56)

    def get_pending_hit_type(self) -> Optional[HitType]:
        return getattr(self, "_pending_hit_type", None)

    def receive_hit(self, raw_damage: float, hit_type: HitType) -> bool:
        if self.phase in (BossPhase.INTRO,) or self.iframes > 0:
            return False
        self.take_damage(raw_damage)
        self.resolve.damage(
            {HitType.LIGHT: 8, HitType.HEAVY: 22, HitType.VERSE: 18}
            .get(hit_type, 8)
        )
        # Bosses only flinch if posture breaks
        if self.resolve.broken:
            self.set_state(EntityState.STAGGER, 50)
            self.vx = self.vy = 0.0
        return False

    def draw(self, surface: pygame.Surface, cam: tuple[int, int]):
        if not self.alive:
            return
        ox, oy = cam
        r = pygame.Rect(
            int(self.x - self.WIDTH // 2) - ox,
            int(self.y - self.HEIGHT // 2) - oy,
            self.WIDTH, self.HEIGHT,
        )
        col = self.SPRITE_COLOR
        if self.phase == BossPhase.P2:
            col = tuple(min(255, c + 40) for c in col)
        elif self.phase == BossPhase.P3:
            col = (col[0] // 2, col[1] // 2, col[2] // 2)
        pygame.draw.rect(surface, col, r)

        # Phase glow outline
        outline_col = {
            BossPhase.P1: HELLFIRE,
            BossPhase.P2: GOLD,
            BossPhase.P3: SILVER,
        }.get(self.phase, HELLFIRE)
        pygame.draw.rect(surface, outline_col, r, 3)

        # Wind-up telegraph: flash when charging
        if self.state == EntityState.HEAVY_ATK and self._active_attack:
            progress = 1 - self.state_timer / max(1, self._active_attack.wind_up)
            if progress > 0.6:
                flash = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
                flash.fill((255, 80, 20, int(160 * progress)))
                surface.blit(flash, (r.x, r.y))

        ahb = self.get_attack_hitbox()
        if ahb:
            draw_r = pygame.Rect(ahb.x - ox, ahb.y - oy, ahb.width, ahb.height)
            pygame.draw.rect(surface, (220, 80, 20), draw_r, 1)

        # HP bar (charcoal stroke, wax seal beneath)
        bar_w = self.WIDTH + 20
        bx    = int(self.x - bar_w // 2) - ox
        by    = int(self.y - self.HEIGHT // 2) - oy - 18
        pygame.draw.rect(surface, (30, 20, 20), (bx, by, bar_w, 6))
        fill = max(0, int(bar_w * self.hp_fraction))
        pygame.draw.rect(surface, (160, 30, 30), (bx, by, fill, 6))
        # Resolve (wax seal)
        seal_w = self.WIDTH + 20
        sy     = by - 8
        pygame.draw.rect(surface, (30, 25, 10), (bx, sy, seal_w, 4))
        s_fill = max(0, int(seal_w * self.resolve.fraction))
        col_r  = (160, 120, 20) if not self.resolve.broken else (255, 200, 0)
        pygame.draw.rect(surface, col_r, (bx, sy, s_fill, 4))


# ─── Concrete Boss Implementations ──────────────────────────────────────────

class StandardBearer(Boss):
    """Mini-boss, Vestibule. Teaches posture-breaking."""
    WIDTH  = 58
    HEIGHT = 72

    def __init__(self, x, y):
        super().__init__(x, y, "The Standard-Bearer", 0, max_hp=400.0)
        self._intro_timer = 60
        self.SPRITE_COLOR = (80, 78, 72)

    def _define_attacks(self):
        return [
            BossAttack("Banner Sweep", 22, 10, 25, 35.0, 100, HitType.HEAVY,
                       "A wide horizontal banner sweep"),
            BossAttack("Shield Bash",  24, 6,  20, 45.0,  70, HitType.HEAVY,
                       "Forward shield charge"),
        ]

    def _phase_threshold(self):
        return 0.5


class Minos(Boss):
    """Circle II Warden. Serpentine titan — coils constrict the arena each phase."""
    WIDTH  = 96
    HEIGHT = 110

    def __init__(self, x, y):
        super().__init__(x, y, "Minos, the Coiled Judge", 2, max_hp=2400.0)
        self._intro_timer = 90
        self.SPRITE_COLOR = (80, 50, 100)
        self._coil_count  = 1   # arena constriction level

    def _define_attacks(self):
        return [
            BossAttack("Coil Crush",    28, 12, 35, 80.0, 120, HitType.HEAVY,
                       "Tail coil slams down — minimum 28 frame wind-up"),
            BossAttack("Sentence Roar", 30,  8, 40, 55.0, 180, HitType.HEAVY,
                       "Voice aura — area damage around Minos"),
            BossAttack("Tail Sweep",    20, 14, 28, 45.0, 150, HitType.LIGHT,
                       "Low sweep — roll over, not under"),
        ]

    def _enter_phase(self, phase):
        super()._enter_phase(phase)
        self._coil_count += 1   # each phase adds one more arena constriction

    def _phase_threshold(self):
        return 0.6


class Cerberus(Boss):
    """Circle III Warden. Three heads, each with own health. Kill order matters."""
    WIDTH  = 110
    HEIGHT = 90

    def __init__(self, x, y):
        super().__init__(x, y, "Cerberus, the Threefold Hunger", 3, max_hp=3000.0)
        self._intro_timer  = 90
        self.SPRITE_COLOR  = (60, 80, 55)
        self.head_hp       = [600.0, 600.0, 600.0]
        self.head_dead     = [False, False, False]
        self._active_head  = 0

    def _define_attacks(self):
        return [
            BossAttack("Bite (Left)",   22, 8, 22, 55.0,  90, HitType.HEAVY),
            BossAttack("Bite (Centre)", 20, 8, 20, 60.0, 100, HitType.HEAVY),
            BossAttack("Bite (Right)",  24, 8, 24, 50.0,  90, HitType.HEAVY),
            BossAttack("Triple Bite",   30, 12, 40, 45.0, 110, HitType.HEAVY),
        ]

    def receive_hit(self, raw_damage, hit_type):
        # Damage directed to active head
        if not self.head_dead[self._active_head]:
            self.head_hp[self._active_head] -= raw_damage * 0.5
            if self.head_hp[self._active_head] <= 0:
                self.head_dead[self._active_head] = True
                self._advance_head()
        return super().receive_hit(raw_damage, hit_type)

    def _advance_head(self):
        alive = [i for i, d in enumerate(self.head_dead) if not d]
        if alive:
            self._active_head = alive[0]
        else:
            self.take_damage(self.hp)   # all heads dead → die


class Minotaur(Boss):
    """Circle VII Warden. Berserker on a collapsing scree slope."""
    WIDTH  = 88
    HEIGHT = 100

    def __init__(self, x, y):
        super().__init__(x, y, "The Minotaur of the Broken Cliff", 7, max_hp=2800.0)
        self.SPRITE_COLOR  = (90, 35, 20)
        self._intro_timer  = 75
        self._slope_offset = 0   # shifts arena geometry

    def _define_attacks(self):
        return [
            BossAttack("Gore Charge",    28, 14, 38, 90.0, 140, HitType.HEAVY,
                       "Full arena charge — dodge sideways"),
            BossAttack("Axe Overhead",   24, 10, 32, 75.0, 100, HitType.HEAVY),
            BossAttack("Trample Stomp",  20, 12, 28, 50.0, 100, HitType.HEAVY,
                       "Sends scree sliding — arena shifts"),
        ]

    def _enter_phase(self, phase):
        super()._enter_phase(phase)
        self._slope_offset += 40   # arena tilts further


class Lucifer(Boss):
    """
    Circle IX Final Boss — three phases, the last a slow human-scale heartbreak duel.
    Phase 3 is also a dialogue; verse choices during it feed the ending.
    """
    WIDTH  = 160
    HEIGHT = 200

    def __init__(self, x, y):
        super().__init__(x, y, "Lucifer, the Threefold Sorrow", 10, max_hp=5000.0)
        self.SPRITE_COLOR  = (20, 25, 50)
        self._intro_timer  = 120
        self.poise         = 120.0
        self._temptation_offered = False
        self._verse_choices: list[str] = []

    def _define_attacks(self):
        return [
            # Phase 1 — Frozen Emperor
            BossAttack("Wing Gale",      30, 16, 40, 70.0, 200, HitType.HEAVY,
                       "Massive wing sweep, glacier-wind AoE"),
            BossAttack("Fist of Ice",    28, 12, 38, 95.0, 120, HitType.HEAVY),
            BossAttack("Head Bite",      24, 10, 30, 80.0, 100, HitType.HEAVY),
            # Phase 2 — Shattering
            BossAttack("Ice Geyser",     22, 10, 25, 65.0, 160, HitType.VERSE),
            BossAttack("Colossus Stomp", 35, 18, 50, 110.0, 180, HitType.HEAVY),
            # Phase 3 — Weeping Face (slow, human-scale)
            BossAttack("Sorrow Strike",  30, 8, 35, 50.0, 90, HitType.LIGHT,
                       "Slower, telegraphed — the fallen angel who is tired"),
            BossAttack("Divine Lament",  40, 12, 45, 80.0, 110, HitType.HEAVY,
                       "A single devastating blow struck in grief"),
        ]

    def _phase_threshold(self):
        return 0.65

    def record_verse_choice(self, choice: str):
        self._verse_choices.append(choice)

    def get_ending_hint(self) -> str:
        if not self._verse_choices:
            return "tenth_circle"
        mercy = sum(1 for c in self._verse_choices if "mercy" in c.lower())
        if mercy >= 3:
            return "morning_stars"
        if all("forbidden" in c.lower() for c in self._verse_choices):
            return "poet_crowned"
        return "tenth_circle"

    def _choose_attack(self, target):
        phase_attacks = {
            BossPhase.P1: self._attacks[:3],
            BossPhase.P2: self._attacks[3:5],
            BossPhase.P3: self._attacks[5:],
        }
        available = phase_attacks.get(self.phase, self._attacks[:3])
        attack = random.choice(available)
        self._active_attack    = attack
        self._pending_hit_type = attack.hit_type
        self.set_state(EntityState.HEAVY_ATK, attack.wind_up)
        cd = {BossPhase.P1: 100, BossPhase.P2: 70, BossPhase.P3: 120}
        self._attack_cd = cd.get(self.phase, 100)


# ── Boss registry ─────────────────────────────────────────────────────────────

BOSS_REGISTRY: dict[int, type] = {
    0:  StandardBearer,
    2:  Minos,
    3:  Cerberus,
    7:  Minotaur,
    10: Lucifer,
}


def create_boss(circle_id: int, x: float, y: float) -> Optional[Boss]:
    cls = BOSS_REGISTRY.get(circle_id)
    if cls is None:
        return None
    return cls(x, y)
