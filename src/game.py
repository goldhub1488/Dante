"""
Main game class — state machine, input handling, and the frame loop.

Game states:
  MAIN_MENU    — title screen
  PROLOGUE     — "The Night of Ash" scripted sequence
  PLAYING      — normal open-zone gameplay
  CODEX        — illuminated codex pause screen
  WAYSTONE     — level-up menu at a Waystone
  DEATH        — death screen: "NEL MEZZO DEL CAMMIN…"
  VICTORY      — ending sequence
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
    GOLD, GOLD_DIM, CRIMSON, BLACK, BEATRICE_GOLD,
    FONT_BODY, FONT_ROTUNDA, FONT_SIZE_SM, FONT_SIZE_MD, FONT_SIZE_LG,
    FONT_SIZE_XL, FONT_SIZE_TITLE,
    ACTION_LIGHT, ACTION_HEAVY, ACTION_DODGE, ACTION_PARRY,
    ACTION_CAST, ACTION_INTERACT, ACTION_LOCKET, ACTION_CODEX,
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


# ── Key bindings ─────────────────────────────────────────────────────────────

BINDINGS: dict[int, str] = {
    pygame.K_j:      ACTION_LIGHT,
    pygame.K_k:      ACTION_HEAVY,
    pygame.K_SPACE:  ACTION_DODGE,
    pygame.K_l:      ACTION_PARRY,
    pygame.K_f:      ACTION_CAST,
    pygame.K_e:      ACTION_INTERACT,
    pygame.K_h:      ACTION_LOCKET,
    pygame.K_TAB:    ACTION_CODEX,
}


class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0

    def follow(self, target_x: float, target_y: float, lerp: float = 0.12):
        tx = int(target_x - SCREEN_W // 2)
        ty = int(target_y - SCREEN_H // 2)
        self.x += int((tx - self.x) * lerp)
        self.y += int((ty - self.y) * lerp)

    @property
    def offset(self) -> tuple[int, int]:
        return self.x, self.y


class Game:
    """The top-level game object."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen  = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock   = pygame.time.Clock()

        pygame.font.init()
        self._font_sm  = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_SM)
        self._font_md  = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_MD)
        self._font_rot = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_XL, bold=True)
        self._font_title = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_TITLE, bold=True)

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
        self._virgil_line: Optional[str] = None
        self._virgil_timer = 0

        # Main menu
        self._menu_options    = ["BEGIN THE DESCENT", "QUIT"]
        self._menu_selection  = 0
        self._title_fade      = 0

        # Prologue state
        self._prologue_step   = 0
        self._prologue_timer  = 0

        # Active Waystone for menu
        self._active_waystone = None

        # Ink page marker drawn in world
        self._show_page_hint  = False

        # FX queue
        self._fx_events: list[dict] = []

    # ── Main entry point ─────────────────────────────────────────────────────

    def run(self):
        while True:
            dt = self.clock.tick(TARGET_FPS)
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

            # Codex consumes all events when open
            if self.codex.is_open:
                self.codex.handle_event(event, self.dante)
                if not self.codex.is_open:
                    self.state = GameState.PLAYING
                continue

            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event)

    def _handle_keydown(self, event: pygame.event.Event):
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
                    pygame.quit()
                    sys.exit()
            return

        if self.state == GameState.PROLOGUE:
            if k == pygame.K_RETURN or k == pygame.K_SPACE:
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

        # ── PLAYING actions ─────────────────────────────────────────────────
        if self.state != GameState.PLAYING:
            return

        action = BINDINGS.get(k)
        if action is None:
            return

        c = self.dante.controller

        if action == ACTION_CODEX:
            self.codex.open()
            self.state = GameState.CODEX
            return

        if action == ACTION_LOCKET:
            c.request_locket()
            self.hud.notify_combat()
            return

        if action == ACTION_CAST:
            c.request_cast()
            self.hud.notify_combat()
            return

        if action == ACTION_INTERACT:
            self._try_interact()
            return

        if action == ACTION_LIGHT:
            c.request_light_attack()
            self.hud.notify_combat()
        elif action == ACTION_HEAVY:
            c.request_heavy_attack()
            self.hud.notify_combat()
        elif action == ACTION_PARRY:
            c.request_parry()
            self.hud.notify_combat()

    # ── Update ────────────────────────────────────────────────────────────────

    def _update(self):
        self._title_fade = min(255, self._title_fade + 3)

        if self.state == GameState.MAIN_MENU:
            return

        if self.state == GameState.PROLOGUE:
            self._update_prologue()
            return

        if self.state == GameState.DEATH:
            self.death_screen.update()
            if self.death_screen.finished:
                self._respawn()
            return

        if self.state in (GameState.WAYSTONE, GameState.CODEX):
            return   # game paused

        if self.state != GameState.PLAYING:
            return

        if self.dante is None or self.circle is None:
            return

        # Movement from held keys
        self._process_movement()

        # Advance cast timer
        if self.dante.caster.is_casting:
            self.hud.set_cast_progress(
                self.dante.caster.cast_progress,
                self.dante.caster.active_verse.name if self.dante.caster.active_verse else None,
            )
        else:
            self.hud.set_cast_progress(0.0, None)

        # Update Dante
        self.dante.update()
        self.dante.apply_velocity(bounds=self.circle.active_room.rect)

        # Update circle (enemies, boss, trail)
        self.circle.update(self.dante)

        # Resolve combat collisions
        self._resolve_combat()

        # Ink page recovery
        if self.dante.progression.ink.has_page:
            self.dante.progression.ink.try_recover(
                (self.dante.x, self.dante.y)
            )

        # Camera
        self.camera.follow(self.dante.x, self.dante.y)

        # HUD
        self.hud.update(self.dante)
        self.hud.set_boss(self.circle.active_room.boss)

        # Waystone interaction prompt
        ws = self.circle.active_room.waystone
        if ws and ws.can_interact(self.dante.x, self.dante.y):
            prompt = "[E] Rest at Waystone" if ws.state.name != "UNLIT" else "[E] Consecrate Waystone"
            self.hud.set_prompt(prompt)
        else:
            self.hud.set_prompt(None)

        # Room transition check
        self._check_room_advance()

        # Virgil line display
        if self._virgil_timer > 0:
            self._virgil_timer -= 1
        else:
            self._virgil_line = None

        # FX cleanup
        self._fx_events = [fx for fx in self._fx_events if fx.get("timer", 0) > 0]
        for fx in self._fx_events:
            fx["timer"] -= 1

    def _process_movement(self):
        keys = pygame.key.get_pressed()
        dx = dy = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1

        if dx != 0 or dy != 0:
            self.dante.controller.request_move(dx, dy)
        elif self.dante.state == EntityState.MOVING:
            self.dante.stop()
            self.dante.set_state(EntityState.IDLE)

        # Dodge direction matches movement
        keys_dodge_dir = (dx, dy)
        if hasattr(self, "_dodge_dir"):
            self._dodge_dir = keys_dodge_dir

    # ── Combat resolution ─────────────────────────────────────────────────────

    def _resolve_combat(self):
        room = self.circle.active_room

        # Dante attacks enemies
        ahb = self.dante.get_attack_hitbox()
        if ahb:
            hit_type = self.dante.get_pending_hit_type()
            if hit_type:
                stats = self.dante.progression.stats
                raw   = stats.physical_attack
                for enemy in room.enemies:
                    if enemy.alive and ahb.colliderect(enemy.rect):
                        enemy.receive_hit(raw, hit_type)
                        result = self.combat_engine.resolve_hit(
                            HitEvent(self.dante, enemy, hit_type, raw)
                        )
                        self.dante.meter.add(result["meter_gained"])
                        self.hud.notify_combat()
                        if result["finisher_open"]:
                            self.hud.show_finisher(
                                result["contrapasso"] or "Contrapasso"
                            )
                        self._add_hit_fx(enemy.x, enemy.y, hit_type, False)

                if room.boss and room.boss.alive and ahb.colliderect(room.boss.rect):
                    room.boss.receive_hit(raw, hit_type)
                    self.dante.meter.add(METER_ON_HIT := 8)
                    self.hud.notify_combat()

        # Enemies attack Dante
        for enemy in room.enemies:
            if not enemy.alive:
                continue
            e_ahb = enemy.get_attack_hitbox()
            e_hit = enemy.get_pending_hit_type()
            if e_ahb and e_hit and e_ahb.colliderect(self.dante.rect):
                parried = self.dante.receive_hit(enemy.damage, e_hit, enemy)
                self.hud.notify_combat()
                self._add_hit_fx(self.dante.x, self.dante.y, e_hit, parried)
                if not parried and not self.dante.alive:
                    self._on_dante_death()
                    return

        # Boss attacks Dante
        if room.boss and room.boss.alive:
            b_ahb = room.boss.get_attack_hitbox()
            b_hit = room.boss.get_pending_hit_type()
            if b_ahb and b_hit and b_ahb.colliderect(self.dante.rect):
                atk = room.boss._active_attack
                dmg = atk.damage if atk else 50.0
                parried = self.dante.receive_hit(dmg, b_hit, room.boss)
                self.hud.notify_combat()
                self._add_hit_fx(self.dante.x, self.dante.y, b_hit, parried)
                if not parried and not self.dante.alive:
                    self._on_dante_death()
                    return

        # Ink from killed enemies
        for enemy in room.enemies:
            if enemy.is_dead and enemy.ink_drop > 0:
                self.dante.progression.ink.earn(enemy.ink_drop)
                enemy.ink_drop = 0

        if room.boss and room.boss.is_dead and room.boss.ink_drop > 0:
            self.dante.progression.ink.earn(room.boss.ink_drop)
            room.boss.ink_drop = 0

    def _add_hit_fx(self, x, y, hit_type, parried):
        col = (220, 220, 255) if parried else (180, 30, 30)
        if parried:
            col = (220, 220, 255)
        self._fx_events.append({"x": x, "y": y, "col": col, "timer": 20})

    # ── Dante death ───────────────────────────────────────────────────────────

    def _on_dante_death(self):
        self.dante.on_death_hook()
        self.state = GameState.DEATH
        self.death_screen.show()

    def _respawn(self):
        """Respawn at the last lit Waystone in the current circle."""
        ws = self.circle.active_room.waystone
        if ws and ws.state.name == "LIT":
            sx, sy = ws.x, ws.y
        else:
            sx = self.circle.active_room.rect.centerx
            sy = self.circle.active_room.rect.centery

        self.dante.hp      = self.dante.max_hp * 0.5
        self.dante.alive   = True
        self.dante.x       = sx
        self.dante.y       = sy
        self.dante.state   = EntityState.IDLE
        self.dante.vx      = self.dante.vy = 0.0

        # Respawn room enemies
        room = self.circle.active_room
        for e in room.enemies:
            e.hp    = e.max_hp
            e.alive = True
            e.state = EntityState.IDLE

        self.death_screen._active = False
        self.state = GameState.PLAYING

    # ── Interaction ───────────────────────────────────────────────────────────

    def _try_interact(self):
        room = self.circle.active_room
        ws   = room.waystone
        if ws and ws.can_interact(self.dante.x, self.dante.y):
            in_limbo = self._current_circle_id == 1
            ws.rest(self.dante, in_limbo)
            # Show Virgil line
            line = self.virgil.get_line_for_circle(self._current_circle_id)
            if line:
                self._virgil_line  = f"Virgil: {line.text}"
                self._virgil_timer = 300
            self.state = GameState.WAYSTONE

    # ── Room transitions ─────────────────────────────────────────────────────

    def _check_room_advance(self):
        room = self.circle.active_room
        if room.exit_gate and not room.gate_locked:
            gate = room.exit_gate
            if gate.collidepoint(self.dante.x, self.dante.y):
                entering_boss = self.circle.advance_room()
                new_room      = self.circle.active_room
                self.dante.x  = new_room.rect.centerx
                self.dante.y  = new_room.rect.bottom - 100
                self.camera.x = int(self.dante.x - SCREEN_W // 2)
                self.camera.y = int(self.dante.y - SCREEN_H // 2)
                if entering_boss and new_room.boss:
                    self.hud.set_boss(new_room.boss)
                    data = CIRCLE_DATA[min(self._current_circle_id, len(CIRCLE_DATA)-1)]
                    self.hud.show_zone(
                        self._current_circle_id,
                        data["warden"] or data["name"],
                        "The Warden Awaits",
                    )

    # ── Game init ─────────────────────────────────────────────────────────────

    def _start_game(self):
        self.state           = GameState.PROLOGUE
        self._prologue_step  = 0
        self._prologue_timer = 0
        self._new_game()

    def _new_game(self):
        self._current_circle_id = 0
        self.circle  = Circle(self._current_circle_id)
        room         = self.circle.active_room
        self.dante   = Dante(room.rect.centerx, room.rect.centery)
        self.dante.on_death = lambda d: None   # handled by _on_dante_death
        self.camera.x = int(self.dante.x - SCREEN_W // 2)
        self.camera.y = int(self.dante.y - SCREEN_H // 2)
        data = CIRCLE_DATA[0]
        self.hud.show_zone(0, data["name"], data["subtitle"])

    # ── Prologue ──────────────────────────────────────────────────────────────

    PROLOGUE_BEATS = [
        ("VESPERS", "The village of San Lauro, Tuscany. 1321.\nA golden evening. The bells ring true.\nBeatrice waits on your doorstep."),
        ("THE BELLS RING WRONG", "Night. The chapel bells toll backwards.\nSmoke on the ridge. The village burns.\nYou take your father's sword from above the hearth."),
        ("THE TAKING", "The Collector steps past you.\nBeatrice's soul rises — a column of gold.\nA colossal black hand closes around the light\nand drags it through the cracking flagstones."),
        ("THE GATE", "Beneath the village crypt, the world ends\nand Hell begins. The inscription writes itself:\n\nLASCIATE OGNE SPERANZA, VOI CH'INTRATE\n\n\"Abandon all hope, ye who enter here.\""),
        ("VIRGIL", "A figure of pale marble light waits in the grey.\n\"You carry your flesh into a realm of spirit,\nFlorentine. Here, that makes you the abomination.\"\n\nHe will be your guide."),
    ]

    def _update_prologue(self):
        self._prologue_timer += 1

    def _advance_prologue(self):
        self._prologue_step += 1
        self._prologue_timer = 0
        if self._prologue_step >= len(self.PROLOGUE_BEATS):
            self.state = GameState.PLAYING

    # ── Draw ─────────────────────────────────────────────────────────────────

    def _draw(self):
        self.screen.fill(BLACK)

        if self.state == GameState.MAIN_MENU:
            self._draw_main_menu()
            return

        if self.state == GameState.PROLOGUE:
            self._draw_prologue()
            return

        if self.dante and self.circle:
            # World
            self.circle.draw(self.screen, self.camera.offset)

            # Dante's death page (ink drop marker)
            if self.dante:
                self.dante.draw_death_page(self.screen, self.camera.offset)

            # Dante
            if self.dante.alive:
                self.dante.draw(self.screen, self.camera.offset)

            # Hit FX
            self._draw_fx()

            # HUD
            self.hud.draw(self.screen, self.dante)

        if self.state == GameState.DEATH:
            self.death_screen.draw(self.screen)

        if self.state == GameState.WAYSTONE:
            self.waystone_menu.draw(self.screen, self.dante)

        if self.codex.is_open or self.state == GameState.CODEX:
            self.codex.draw(self.screen, self.dante)

        # Virgil line overlay
        if self._virgil_line and self._virgil_timer > 0:
            self._draw_virgil_line()

    def _draw_main_menu(self):
        # Background — dark gradient
        bg = pygame.Surface((SCREEN_W, SCREEN_H))
        bg.fill((6, 4, 4))
        self.screen.blit(bg, (0, 0))

        # Beatrice trail particles (atmospheric)
        for i in range(12):
            bx = SCREEN_W // 2 + math.sin(pygame.time.get_ticks() * 0.001 + i) * 180
            by = SCREEN_H // 2 - 60 + i * 20
            r  = random.randint(2, 5)
            alpha = random.randint(60, 150)
            gs = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*BEATRICE_GOLD, alpha), (r, r), r)
            self.screen.blit(gs, (int(bx) - r, int(by) - r))

        # Title
        t1  = self._font_rot.render("INFERNO", True, PARCHMENT)
        t2  = self._font_md.render("THE DESCENT OF DANTE", True, GOLD_DIM)
        alpha = min(255, self._title_fade)

        s1 = pygame.Surface(t1.get_size(), pygame.SRCALPHA)
        s1.blit(t1, (0, 0))
        s1.set_alpha(alpha)
        s2 = pygame.Surface(t2.get_size(), pygame.SRCALPHA)
        s2.blit(t2, (0, 0))
        s2.set_alpha(alpha)

        self.screen.blit(s1, ((SCREEN_W - t1.get_width()) // 2, 180))
        self.screen.blit(s2, ((SCREEN_W - t2.get_width()) // 2, 180 + t1.get_height() + 12))

        # Menu options
        y = SCREEN_H // 2 + 80
        for i, opt in enumerate(self._menu_options):
            col    = GOLD if i == self._menu_selection else PARCHMENT_DIM
            prefix = "▶ " if i == self._menu_selection else "  "
            s      = self._font_md.render(prefix + opt, True, col)
            ss     = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            ss.blit(s, (0, 0))
            ss.set_alpha(alpha)
            self.screen.blit(ss, ((SCREEN_W - s.get_width()) // 2, y + i * 44))

        # Controls hint
        ctrl = self._font_sm.render(
            "WASD/Arrows: Move   J: Light attack   K: Heavy   Space: Dodge   "
            "L: Parry   F: Cast verse   H: Locket   Tab: Codex   E: Interact",
            True, (80, 70, 60),
        )
        self.screen.blit(ctrl, ((SCREEN_W - ctrl.get_width()) // 2, SCREEN_H - 40))

    def _draw_prologue(self):
        bg = pygame.Surface((SCREEN_W, SCREEN_H))
        bg.fill((4, 3, 3))
        self.screen.blit(bg, (0, 0))

        if self._prologue_step >= len(self.PROLOGUE_BEATS):
            return

        title_text, body_text = self.PROLOGUE_BEATS[self._prologue_step]

        fade = min(1.0, self._prologue_timer / 40)
        alpha = int(255 * fade)

        # Chapter title in rotunda blackletter
        title_surf = self._font_rot.render(title_text, True, GOLD)
        ts = pygame.Surface(title_surf.get_size(), pygame.SRCALPHA)
        ts.blit(title_surf, (0, 0))
        ts.set_alpha(alpha)
        self.screen.blit(ts, ((SCREEN_W - title_surf.get_width()) // 2, SCREEN_H // 3))

        # Body text
        y = SCREEN_H // 3 + title_surf.get_height() + 32
        for line in body_text.split("\n"):
            s  = self._font_md.render(line, True, PARCHMENT)
            ls = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            ls.blit(s, (0, 0))
            ls.set_alpha(alpha)
            self.screen.blit(ls, ((SCREEN_W - s.get_width()) // 2, y))
            y += 30

        # Advance hint
        if self._prologue_timer > 60:
            hint = self._font_sm.render("[Space/Enter] Continue", True, (80, 70, 55))
            self.screen.blit(hint, ((SCREEN_W - hint.get_width()) // 2, SCREEN_H - 60))

    def _draw_fx(self):
        for fx in self._fx_events:
            ox, oy = self.camera.offset
            px = fx["x"] - ox
            py = fx["y"] - oy
            t  = fx["timer"] / 20
            r  = int(8 + (1 - t) * 12)
            s  = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*fx["col"], int(180 * t)), (r, r), r)
            self.screen.blit(s, (int(px) - r, int(py) - r))

    def _draw_virgil_line(self):
        fade  = min(1.0, self._virgil_timer / 30)
        alpha = int(220 * fade)
        lines = self._virgil_line.split("\n")
        y     = SCREEN_H - 130
        for line in lines:
            s  = self._font_sm.render(line, True, PARCHMENT_DIM)
            bg = pygame.Surface((s.get_width() + 24, s.get_height() + 8), pygame.SRCALPHA)
            bg.fill((10, 8, 5, int(180 * fade)))
            ls = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            ls.blit(s, (0, 0))
            ls.set_alpha(alpha)
            bx = (SCREEN_W - s.get_width()) // 2 - 12
            self.screen.blit(bg, (bx, y - 4))
            self.screen.blit(ls, (bx + 12, y))
            y += 22
