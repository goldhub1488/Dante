"""
Main game class — state machine, input handling, and the frame loop.

PC control scheme (Elden Ring layout, keyboard + mouse):
  WASD / Shift+WASD  Move / Sprint
  LMB                Light attack (aimed at mouse cursor)
  Shift+LMB          Heavy attack
  RMB tap            Parry window
  RMB hold           Guard stance (block, 50% damage reduction)
  Space              Dodge/Roll (WASD direction; backstep if none)
  F / Middle Mouse   Cast active verse
  Middle Mouse click Lock-on toggle
  Z                  Lock-on toggle (keyboard)
  Mouse wheel        Cycle verse
  R                  Use Beatrice's Locket
  E                  Interact (Waystone/NPC)
  Tab                Open Codex
  Esc                Pause / back
"""

from __future__ import annotations
import sys
import math
import random
from enum import Enum, auto
from typing import Optional

import pygame

from src.constants import (
    SCREEN_W, SCREEN_H, TARGET_FPS, TITLE,
    PARCHMENT, PARCHMENT_DIM, INK_DARK, INK_MID,
    GOLD, GOLD_DIM, CRIMSON, BLACK, SILVER, BEATRICE_GOLD,
    FONT_BODY, FONT_ROTUNDA, FONT_SIZE_SM, FONT_SIZE_MD, FONT_SIZE_LG,
    FONT_SIZE_XL,
    LOCK_ON_MAX_RANGE, LOCK_ON_CAMERA_LERP,
    CIRCLE_DATA,
)
from src.entities.dante import Dante
from src.entities.entity import EntityState
from src.systems.combat import CombatEngine, HitEvent, HitType
from src.world.circle import Circle
from src.world.waystone import VirgilPresence
from src.ui.hud import HUD, DeathScreen, WaystoneMenu
from src.ui.codex import Codex


class GameState(Enum):
    MAIN_MENU = auto()
    PROLOGUE  = auto()
    PLAYING   = auto()
    CODEX     = auto()
    WAYSTONE  = auto()
    DEATH     = auto()
    VICTORY   = auto()


class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0

    def follow(self, tx: float, ty: float, lerp: float = 0.12):
        self.x += int((int(tx - SCREEN_W // 2) - self.x) * lerp)
        self.y += int((int(ty - SCREEN_H // 2) - self.y) * lerp)

    @property
    def offset(self) -> tuple[int, int]:
        return self.x, self.y


class Game:
    """The top-level game object."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock  = pygame.time.Clock()

        pygame.font.init()
        self._font_sm    = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_SM)
        self._font_md    = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_MD)
        self._font_rot   = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_XL, bold=True)

        # Hide the system cursor — we draw our own crosshair
        pygame.mouse.set_visible(False)

        self.state:  GameState        = GameState.MAIN_MENU
        self.dante:  Optional[Dante]  = None
        self.circle: Optional[Circle] = None
        self.camera  = Camera()

        self.combat_engine = CombatEngine()
        self.hud           = HUD()
        self.death_screen  = DeathScreen()
        self.waystone_menu = WaystoneMenu()
        self.codex         = Codex()
        self.virgil        = VirgilPresence()

        self._current_circle_id = 0
        self._virgil_line:  Optional[str] = None
        self._virgil_timer: int = 0

        # Lock-on
        self._lock_on_target = None

        # Menu
        self._menu_options   = ["BEGIN THE DESCENT", "QUIT"]
        self._menu_selection = 0
        self._title_fade     = 0

        # Prologue
        self._prologue_step  = 0
        self._prologue_timer = 0

        # FX
        self._fx_events: list[dict] = []

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        while True:
            self.clock.tick(TARGET_FPS)
            self._handle_events()
            self._update()
            self._draw()
            pygame.display.flip()

    # ── Event handling ────────────────────────────────────────────────────────

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # Codex consumes everything while open
            if self.codex.is_open:
                self.codex.handle_event(event, self.dante)
                if not self.codex.is_open:
                    self.state = GameState.PLAYING
                continue

            if event.type == pygame.KEYDOWN:
                self._on_keydown(event)
            elif event.type == pygame.KEYUP:
                self._on_keyup(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._on_mouse_down(event)
            elif event.type == pygame.MOUSEBUTTONUP:
                self._on_mouse_up(event)
            elif event.type == pygame.MOUSEWHEEL:
                self._on_mousewheel(event)

    # ── Keyboard events ───────────────────────────────────────────────────────

    def _on_keydown(self, event: pygame.event.Event):
        k = event.key

        if self.state == GameState.MAIN_MENU:
            if k in (pygame.K_UP, pygame.K_w):
                self._menu_selection = (self._menu_selection - 1) % len(self._menu_options)
            elif k in (pygame.K_DOWN, pygame.K_s):
                self._menu_selection = (self._menu_selection + 1) % len(self._menu_options)
            elif k in (pygame.K_RETURN, pygame.K_SPACE):
                if self._menu_selection == 0:
                    self._start_game()
                else:
                    pygame.quit(); sys.exit()
            return

        if self.state == GameState.PROLOGUE:
            if k in (pygame.K_RETURN, pygame.K_SPACE):
                self._advance_prologue()
            return

        if self.state == GameState.DEATH:
            if self.death_screen.finished:
                self._respawn()
            return

        if self.state == GameState.WAYSTONE:
            if k in (pygame.K_UP, pygame.K_w):
                self.waystone_menu.navigate(-1)
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.waystone_menu.navigate(1)
            elif k == pygame.K_RETURN:
                self.waystone_menu.confirm(self.dante)
            elif k == pygame.K_ESCAPE:
                self.state = GameState.PLAYING
            return

        if self.state != GameState.PLAYING:
            return

        ctrl = self.dante.controller

        if k == pygame.K_ESCAPE:
            pass   # future: pause menu

        elif k == pygame.K_TAB:
            self.codex.open()
            self.state = GameState.CODEX

        elif k == pygame.K_SPACE:
            ctrl.request_dodge()
            self.hud.notify_combat()

        elif k == pygame.K_f:
            ctrl.request_cast()
            self.hud.notify_combat()

        elif k == pygame.K_r:
            ctrl.request_locket()

        elif k == pygame.K_e:
            self._try_interact()

        elif k == pygame.K_z:
            self._toggle_lock_on()

        elif k == pygame.K_q:
            ctrl.cycle_verse(-1)

    def _on_keyup(self, event: pygame.event.Event):
        pass   # held-key state is polled via pygame.key.get_pressed() in _update

    # ── Mouse button events ───────────────────────────────────────────────────

    def _on_mouse_down(self, event: pygame.event.Event):
        if self.state == GameState.MAIN_MENU:
            return
        if self.state == GameState.PROLOGUE:
            self._advance_prologue()
            return
        if self.state != GameState.PLAYING:
            return

        ctrl  = self.dante.controller
        mods  = pygame.key.get_mods()
        shift = mods & pygame.KMOD_SHIFT

        if event.button == 1:                # LMB
            if shift:
                ctrl.request_heavy_attack()
            else:
                ctrl.request_light_attack()
            self.hud.notify_combat()

        elif event.button == 3:              # RMB
            ctrl.on_rmb_press()
            self.hud.notify_combat()

        elif event.button == 2:              # Middle Mouse
            self._toggle_lock_on()

    def _on_mouse_up(self, event: pygame.event.Event):
        if self.state != GameState.PLAYING or self.dante is None:
            return
        if event.button == 3:               # RMB released → exit guard
            self.dante.controller.on_rmb_release()

    def _on_mousewheel(self, event: pygame.event.Event):
        if self.state != GameState.PLAYING or self.dante is None:
            return
        # Wheel up = next verse, wheel down = previous
        self.dante.controller.cycle_verse(-event.y)

    # ── Per-frame update ──────────────────────────────────────────────────────

    def _update(self):
        self._title_fade = min(255, self._title_fade + 3)

        if self.state in (GameState.MAIN_MENU, GameState.WAYSTONE, GameState.CODEX):
            return

        if self.state == GameState.PROLOGUE:
            self._prologue_timer += 1
            return

        if self.state == GameState.DEATH:
            self.death_screen.update()
            if self.death_screen.finished:
                self._respawn()
            return

        if self.state != GameState.PLAYING or self.dante is None:
            return

        # ── Mouse-driven facing ───────────────────────────────────────────────
        mx, my = pygame.mouse.get_pos()
        if not self.dante.lock_on_target:
            dx = mx - (self.dante.x - self.camera.x)
            dy = my - (self.dante.y - self.camera.y)
            self.dante.facing_angle = math.atan2(dy, dx)
            self.dante.facing = 1 if dx >= 0 else -1

        # ── Held-key state → controller ──────────────────────────────────────
        keys  = pygame.key.get_pressed()
        move_dx = move_dy = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  move_dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: move_dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:    move_dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  move_dy += 1

        mods  = pygame.key.get_mods()
        ctrl  = self.dante.controller
        ctrl._held_move   = (move_dx, move_dy)
        ctrl._held_sprint = bool(mods & pygame.KMOD_SHIFT)
        # RMB held state is tracked by on_rmb_press/release events;
        # re-verify with get_pressed as a safety net
        if not pygame.mouse.get_pressed()[2] and ctrl._held_guard:
            ctrl.on_rmb_release()

        # ── Validate lock-on ─────────────────────────────────────────────────
        if self._lock_on_target and not self._lock_on_target.alive:
            self._lock_on_target       = None
            self.dante.lock_on_target  = None

        # ── Update Dante ─────────────────────────────────────────────────────
        self.dante.update()
        self.dante.apply_velocity(bounds=self.circle.active_room.rect)

        # ── Update world ─────────────────────────────────────────────────────
        self.circle.update(self.dante)

        # ── Combat ───────────────────────────────────────────────────────────
        self._resolve_combat()

        # ── Ink page ─────────────────────────────────────────────────────────
        if self.dante.progression.ink.has_page:
            self.dante.progression.ink.try_recover((self.dante.x, self.dante.y))

        # ── Camera ───────────────────────────────────────────────────────────
        if self._lock_on_target and self._lock_on_target.alive:
            mid_x = (self.dante.x + self._lock_on_target.x) / 2
            mid_y = (self.dante.y + self._lock_on_target.y) / 2
            self.camera.follow(mid_x, mid_y, LOCK_ON_CAMERA_LERP)
        else:
            self.camera.follow(self.dante.x, self.dante.y)

        # ── HUD ──────────────────────────────────────────────────────────────
        self.hud.update(self.dante)
        self.hud.set_boss(self.circle.active_room.boss)
        self.hud.set_lock_on(self._lock_on_target)

        # Waystone interaction prompt
        ws = self.circle.active_room.waystone
        if ws and ws.can_interact(self.dante.x, self.dante.y):
            label = "[E] Rest" if ws.state.name == "LIT" else "[E] Consecrate Waystone"
            self.hud.set_prompt(label)
        else:
            self.hud.set_prompt(None)

        # Room advance check
        self._check_room_advance()

        # Virgil timer
        if self._virgil_timer > 0:
            self._virgil_timer -= 1
        else:
            self._virgil_line = None

        # FX cleanup
        self._fx_events = [fx for fx in self._fx_events if fx.get("timer", 0) > 0]
        for fx in self._fx_events:
            fx["timer"] -= 1

    # ── Combat resolution ─────────────────────────────────────────────────────

    def _resolve_combat(self):
        if self.dante is None:
            return
        room = self.circle.active_room

        # Dante → enemies
        ahb = self.dante.get_attack_hitbox()
        ht  = self.dante.get_pending_hit_type()
        if ahb and ht:
            raw = self.dante.progression.stats.physical_attack
            for enemy in room.enemies:
                if enemy.alive and ahb.colliderect(enemy.rect):
                    enemy.receive_hit(raw, ht)
                    result = self.combat_engine.resolve_hit(
                        HitEvent(self.dante, enemy, ht, raw)
                    )
                    self.dante.meter.add(result["meter_gained"])
                    self.hud.notify_combat()
                    if result["finisher_open"]:
                        self.hud.show_finisher(result["contrapasso"] or "Contrapasso")
                    self._add_fx(enemy.x, enemy.y, ht, False)
                    enemy.ink_drop = getattr(enemy, "ink_drop", 0)

            if room.boss and room.boss.alive and ahb.colliderect(room.boss.rect):
                room.boss.receive_hit(raw, ht)
                self.dante.meter.add(8.0)
                self.hud.notify_combat()

        # Enemies → Dante
        for enemy in room.enemies:
            if not enemy.alive:
                continue
            e_ahb = enemy.get_attack_hitbox()
            e_ht  = enemy.get_pending_hit_type()
            if e_ahb and e_ht and e_ahb.colliderect(self.dante.rect):
                parried = self.dante.receive_hit(enemy.damage, e_ht, enemy)
                self.hud.notify_combat()
                self._add_fx(self.dante.x, self.dante.y, e_ht, parried)
                if not parried and not self.dante.alive:
                    self._on_dante_death(); return

        # Boss → Dante
        if room.boss and room.boss.alive:
            b_ahb = room.boss.get_attack_hitbox()
            b_ht  = room.boss.get_pending_hit_type()
            if b_ahb and b_ht and b_ahb.colliderect(self.dante.rect):
                atk = getattr(room.boss, "_active_attack", None)
                dmg = atk.damage if atk else 50.0
                parried = self.dante.receive_hit(dmg, b_ht, room.boss)
                self.hud.notify_combat()
                self._add_fx(self.dante.x, self.dante.y, b_ht, parried)
                if not parried and not self.dante.alive:
                    self._on_dante_death(); return

        # Ink collection
        for enemy in room.enemies:
            if enemy.is_dead and getattr(enemy, "ink_drop", 0) > 0:
                self.dante.progression.ink.earn(enemy.ink_drop)
                enemy.ink_drop = 0
        if room.boss and room.boss.is_dead and getattr(room.boss, "ink_drop", 0) > 0:
            self.dante.progression.ink.earn(room.boss.ink_drop)
            room.boss.ink_drop = 0

    def _add_fx(self, x, y, hit_type, parried):
        col = (220, 220, 255) if parried else (180, 30, 30)
        self._fx_events.append({"x": x, "y": y, "col": col, "timer": 20})

    # ── Lock-on ───────────────────────────────────────────────────────────────

    def _toggle_lock_on(self):
        if self.dante is None:
            return
        if self._lock_on_target and self._lock_on_target.alive:
            self._lock_on_target      = None
            self.dante.lock_on_target = None
            return
        room       = self.circle.active_room
        candidates = [e for e in room.enemies if e.alive]
        if room.boss and room.boss.alive:
            candidates.append(room.boss)
        in_range = [c for c in candidates
                    if self.dante.distance_to(c) <= LOCK_ON_MAX_RANGE]
        if not in_range:
            return
        # Prefer the one closest to screen centre
        target = min(in_range, key=lambda c: self.dante.distance_to(c))
        self._lock_on_target      = target
        self.dante.lock_on_target = target

    # ── Death / respawn ───────────────────────────────────────────────────────

    def _on_dante_death(self):
        self.dante.on_death_hook()
        self._lock_on_target      = None
        self.dante.lock_on_target = None
        self.state = GameState.DEATH
        self.death_screen.show()

    def _respawn(self):
        ws = self.circle.active_room.waystone
        sx = ws.x if ws and ws.state.name == "LIT" else self.circle.active_room.rect.centerx
        sy = ws.y if ws and ws.state.name == "LIT" else self.circle.active_room.rect.centery

        self.dante.hp    = self.dante.max_hp * 0.5
        self.dante.alive = True
        self.dante.x, self.dante.y = sx, sy
        self.dante.state = EntityState.IDLE
        self.dante.vx    = self.dante.vy = 0.0

        for e in self.circle.active_room.enemies:
            e.hp = e.max_hp; e.alive = True; e.state = EntityState.IDLE

        self.death_screen._active = False
        self.state = GameState.PLAYING

    # ── Interaction ───────────────────────────────────────────────────────────

    def _try_interact(self):
        room = self.circle.active_room
        ws   = room.waystone
        if ws and ws.can_interact(self.dante.x, self.dante.y):
            in_limbo = self._current_circle_id == 1
            ws.rest(self.dante, in_limbo)
            line = self.virgil.get_line_for_circle(self._current_circle_id)
            if line:
                self._virgil_line  = f"Virgil: {line.text}"
                self._virgil_timer = 300
            self.state = GameState.WAYSTONE

    # ── Room transitions ─────────────────────────────────────────────────────

    def _check_room_advance(self):
        room = self.circle.active_room
        if room.exit_gate and not room.gate_locked:
            if room.exit_gate.collidepoint(self.dante.x, self.dante.y):
                entering_boss = self.circle.advance_room()
                new_room      = self.circle.active_room
                self.dante.x  = float(new_room.rect.centerx)
                self.dante.y  = float(new_room.rect.bottom - 100)
                self.camera.x = int(self.dante.x - SCREEN_W // 2)
                self.camera.y = int(self.dante.y - SCREEN_H // 2)
                if entering_boss and new_room.boss:
                    self.hud.set_boss(new_room.boss)
                    data = CIRCLE_DATA[min(self._current_circle_id, len(CIRCLE_DATA)-1)]
                    self.hud.show_zone(self._current_circle_id,
                                       data["warden"] or data["name"],
                                       "The Warden Awaits")

    # ── Game initialisation ───────────────────────────────────────────────────

    def _start_game(self):
        self.state           = GameState.PROLOGUE
        self._prologue_step  = 0
        self._prologue_timer = 0
        self._new_game()

    def _new_game(self):
        self._current_circle_id = 0
        self.circle  = Circle(self._current_circle_id)
        room         = self.circle.active_room
        self.dante   = Dante(float(room.rect.centerx), float(room.rect.centery))
        self.camera.x = int(self.dante.x - SCREEN_W // 2)
        self.camera.y = int(self.dante.y - SCREEN_H // 2)
        data = CIRCLE_DATA[0]
        self.hud.show_zone(0, data["name"], data["subtitle"])

    # ── Prologue ──────────────────────────────────────────────────────────────

    PROLOGUE_BEATS = [
        ("VESPERS",
         "The village of San Lauro, Tuscany. 1321.\nA golden evening. The bells ring true.\nBeatrice waits on your doorstep."),
        ("THE BELLS RING WRONG",
         "Night. The chapel bells toll backwards.\nSmoke on the ridge. The village burns.\nYou take your father's sword from above the hearth."),
        ("THE TAKING",
         "The Collector steps past you.\nBeatrice's soul rises — a column of gold.\nA colossal black hand closes around the light\nand drags it through the cracking flagstones."),
        ("THE GATE",
         "Beneath the village crypt, the world ends\nand Hell begins. The inscription writes itself:\n\nLASCIATE OGNE SPERANZA, VOI CH'INTRATE\n\n\"Abandon all hope, ye who enter here.\""),
        ("VIRGIL",
         "A figure of pale marble light waits in the grey.\n\"You carry your flesh into a realm of spirit,\nFlorentine. Here, that makes you the abomination.\"\n\nHe will be your guide."),
    ]

    def _advance_prologue(self):
        self._prologue_step  += 1
        self._prologue_timer  = 0
        if self._prologue_step >= len(self.PROLOGUE_BEATS):
            self.state = GameState.PLAYING

    # ── Draw ─────────────────────────────────────────────────────────────────

    def _draw(self):
        self.screen.fill(BLACK)

        if self.state == GameState.MAIN_MENU:
            self._draw_main_menu()
            self._draw_crosshair()
            return

        if self.state == GameState.PROLOGUE:
            self._draw_prologue()
            return

        if self.dante and self.circle:
            self.circle.draw(self.screen, self.camera.offset)
            self.dante.draw_death_page(self.screen, self.camera.offset)
            if self.dante.alive:
                self.dante.draw(self.screen, self.camera.offset)
            self._draw_fx()
            self._draw_lock_on_ring()
            self.hud.draw(self.screen, self.dante)

        if self.state == GameState.DEATH:
            self.death_screen.draw(self.screen)

        if self.state == GameState.WAYSTONE:
            self.waystone_menu.draw(self.screen, self.dante)

        if self.codex.is_open or self.state == GameState.CODEX:
            self.codex.draw(self.screen, self.dante)

        if self._virgil_line and self._virgil_timer > 0:
            self._draw_virgil_line()

        # Crosshair always on top
        if self.state == GameState.PLAYING:
            self._draw_crosshair()

    def _draw_crosshair(self):
        mx, my   = pygame.mouse.get_pos()
        locked   = self._lock_on_target is not None
        col      = GOLD if locked else PARCHMENT_DIM
        size, gap = 11, 4
        lw        = 1
        pygame.draw.line(self.screen, col, (mx - size, my), (mx - gap, my), lw)
        pygame.draw.line(self.screen, col, (mx + gap, my), (mx + size, my), lw)
        pygame.draw.line(self.screen, col, (mx, my - size), (mx, my - gap), lw)
        pygame.draw.line(self.screen, col, (mx, my + size), (mx, my + gap), lw)
        pygame.draw.circle(self.screen, col, (mx, my), 2)

    def _draw_lock_on_ring(self):
        t = self._lock_on_target
        if t is None or not t.alive:
            return
        ox, oy = self.camera.offset
        cx = int(t.x) - ox
        cy = int(t.y) - oy
        r  = max(t.WIDTH, t.HEIGHT) // 2 + 10
        pygame.draw.circle(self.screen, GOLD, (cx, cy), r, 2)
        # Four corner ticks
        for angle in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ax = cx + int(math.cos(angle) * r)
            ay = cy + int(math.sin(angle) * r)
            pygame.draw.circle(self.screen, GOLD, (ax, ay), 3)

    def _draw_fx(self):
        for fx in self._fx_events:
            ox, oy = self.camera.offset
            px, py = fx["x"] - ox, fx["y"] - oy
            t  = fx["timer"] / 20
            r  = int(8 + (1 - t) * 12)
            s  = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*fx["col"], int(180 * t)), (r, r), r)
            self.screen.blit(s, (int(px) - r, int(py) - r))

    def _draw_main_menu(self):
        self.screen.fill((6, 4, 4))

        # Beatrice soul particles
        for i in range(12):
            bx = SCREEN_W // 2 + math.sin(pygame.time.get_ticks() * 0.001 + i) * 180
            by = SCREEN_H // 2 - 60 + i * 20
            r  = random.randint(2, 5)
            gs = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*BEATRICE_GOLD, random.randint(60, 150)), (r, r), r)
            self.screen.blit(gs, (int(bx) - r, int(by) - r))

        alpha = min(255, self._title_fade)

        def fade_blit(surf, pos):
            s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            s.blit(surf, (0, 0)); s.set_alpha(alpha)
            self.screen.blit(s, pos)

        t1 = self._font_rot.render("INFERNO", True, PARCHMENT)
        t2 = self._font_md.render("THE DESCENT OF DANTE", True, GOLD_DIM)
        fade_blit(t1, ((SCREEN_W - t1.get_width()) // 2, 180))
        fade_blit(t2, ((SCREEN_W - t2.get_width()) // 2, 180 + t1.get_height() + 12))

        y = SCREEN_H // 2 + 80
        for i, opt in enumerate(self._menu_options):
            col    = GOLD if i == self._menu_selection else PARCHMENT_DIM
            prefix = "▶ " if i == self._menu_selection else "  "
            s      = self._font_md.render(prefix + opt, True, col)
            fade_blit(s, ((SCREEN_W - s.get_width()) // 2, y + i * 44))

        controls = [
            "Move: WASD      Sprint: Shift+WASD      Light: LMB      Heavy: Shift+LMB",
            "Parry/Guard: RMB      Dodge/Roll: Space      Cast verse: F      Lock-on: MMB / Z",
            "Cycle verse: Mouse wheel      Locket: R      Interact: E      Codex: Tab",
        ]
        for j, line in enumerate(controls):
            s = self._font_sm.render(line, True, (70, 60, 50))
            self.screen.blit(s, ((SCREEN_W - s.get_width()) // 2, SCREEN_H - 75 + j * 20))

    def _draw_prologue(self):
        self.screen.fill((4, 3, 3))
        if self._prologue_step >= len(self.PROLOGUE_BEATS):
            return
        title_text, body_text = self.PROLOGUE_BEATS[self._prologue_step]
        fade  = min(1.0, self._prologue_timer / 40)
        alpha = int(255 * fade)

        def fade_blit(surf, pos):
            s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            s.blit(surf, (0, 0)); s.set_alpha(alpha)
            self.screen.blit(s, pos)

        ts = self._font_rot.render(title_text, True, GOLD)
        fade_blit(ts, ((SCREEN_W - ts.get_width()) // 2, SCREEN_H // 3))

        y = SCREEN_H // 3 + ts.get_height() + 32
        for line in body_text.split("\n"):
            s = self._font_md.render(line, True, PARCHMENT)
            fade_blit(s, ((SCREEN_W - s.get_width()) // 2, y))
            y += 30

        if self._prologue_timer > 60:
            hint = self._font_sm.render("[LMB / Space / Enter] Continue", True, (80, 70, 55))
            self.screen.blit(hint, ((SCREEN_W - hint.get_width()) // 2, SCREEN_H - 60))

    def _draw_virgil_line(self):
        fade  = min(1.0, self._virgil_timer / 30)
        alpha = int(220 * fade)
        y     = SCREEN_H - 130
        for line in self._virgil_line.split("\n"):
            s  = self._font_sm.render(line, True, PARCHMENT_DIM)
            bg = pygame.Surface((s.get_width() + 24, s.get_height() + 8), pygame.SRCALPHA)
            bg.fill((10, 8, 5, int(180 * fade)))
            ls = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            ls.blit(s, (0, 0)); ls.set_alpha(alpha)
            bx = (SCREEN_W - s.get_width()) // 2 - 12
            self.screen.blit(bg, (bx, y - 4))
            self.screen.blit(ls, (bx + 12, y))
            y += 22
