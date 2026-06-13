"""
HUD — the Illuminated Manuscript interface.

The player is reading the Divine Comedy as Dante lives it.

- Health: red illuminated script burning away letter by letter
- Stamina: silver line beneath
- Meter: gold line — words appear as rhythm builds, consumed on cast
- All three fade after 4 seconds of peace
- Enemy health: thin charcoal stroke
- Resolve: wax seal that cracks in stages and shatters on break
- Death: "NEL MEZZO DEL CAMMIN…" in blackletter
"""

from __future__ import annotations
import math
from typing import Optional, TYPE_CHECKING

import pygame

from src.constants import (
    SCREEN_W, SCREEN_H,
    HUD_MARGIN, HUD_BAR_W, HUD_BAR_H, HUD_BAR_SPACING,
    HUD_FADE_DELAY, HUD_FADE_DURATION,
    PARCHMENT, PARCHMENT_DIM, INK_DARK, INK_MID,
    GOLD, GOLD_DIM, CRIMSON, CRIMSON_DARK,
    SILVER, SILVER_DIM, BEATRICE_GOLD, FORBIDDEN_INK,
    FONT_BODY, FONT_ROTUNDA, FONT_SIZE_SM, FONT_SIZE_MD, FONT_SIZE_LG, FONT_SIZE_XL,
    FONT_SIZE_TITLE,
    CIRCLE_DATA,
)

if TYPE_CHECKING:
    from src.entities.dante import Dante
    from src.entities.boss import Boss


class HUD:
    """Main in-game heads-up display."""

    BAR_X      = HUD_MARGIN
    HP_Y       = SCREEN_H - HUD_MARGIN - HUD_BAR_H * 3 - HUD_BAR_SPACING * 2
    STAM_Y     = HP_Y  + HUD_BAR_H + HUD_BAR_SPACING
    METER_Y    = STAM_Y + HUD_BAR_H + HUD_BAR_SPACING

    def __init__(self):
        pygame.font.init()
        self._font_sm  = pygame.font.SysFont(FONT_BODY, FONT_SIZE_SM)
        self._font_md  = pygame.font.SysFont(FONT_BODY, FONT_SIZE_MD)
        self._font_rot = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_MD, bold=True)

        self._peace_timer = 0   # frames since last combat event
        self._alpha       = 255

        # Zone notification
        self._zone_text:  Optional[str] = None
        self._zone_timer: int = 0

        # Finisher name pop
        self._finisher_text:  Optional[str] = None
        self._finisher_timer: int = 0

        # Boss health bar (shown when boss is active)
        self._boss_ref: Optional["Boss"] = None

        # Verse cast progress
        self._cast_progress: float = 0.0
        self._cast_name: Optional[str] = None

        # Interaction prompt
        self._prompt: Optional[str] = None

        # Lock-on target reference (for name display)
        self._lock_on_target = None

    # ── External setters ─────────────────────────────────────────────────────

    def notify_combat(self):
        """Reset the peace timer to keep HUD visible."""
        self._peace_timer = 0

    def show_zone(self, circle_id: int, name: str, subtitle: str):
        self._zone_text  = f"{name}\n{subtitle}"
        self._zone_timer = 180

    def show_finisher(self, name: str):
        self._finisher_text  = name.upper()
        self._finisher_timer = 120

    def set_boss(self, boss: Optional["Boss"]):
        self._boss_ref = boss

    def set_cast_progress(self, progress: float, name: Optional[str]):
        self._cast_progress = progress
        self._cast_name     = name

    def set_prompt(self, text: Optional[str]):
        self._prompt = text

    def set_lock_on(self, target) -> None:
        self._lock_on_target = target

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self, dante: "Dante"):
        self._peace_timer += 1

        # Alpha fade
        if self._peace_timer > HUD_FADE_DELAY:
            fade_progress = min(1.0, (self._peace_timer - HUD_FADE_DELAY) / HUD_FADE_DURATION)
            self._alpha = int(255 * (1.0 - fade_progress * 0.75))
        else:
            self._alpha = 255

        if self._zone_timer > 0:
            self._zone_timer -= 1

        if self._finisher_timer > 0:
            self._finisher_timer -= 1

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface, dante: "Dante"):
        self._draw_resource_bars(surface, dante)

        if self._boss_ref and not self._boss_ref.is_dead:
            self._draw_boss_bar(surface, self._boss_ref)

        if self._zone_timer > 0:
            self._draw_zone_card(surface)

        if self._finisher_timer > 0:
            self._draw_finisher_pop(surface)

        if self._cast_progress > 0.0:
            self._draw_cast_progress(surface, dante)

        if self._prompt:
            self._draw_prompt(surface)

        self._draw_locket(surface, dante)
        self._draw_verse_slot(surface, dante)
        self._draw_corruption(surface, dante)
        self._draw_lock_on_name(surface)

    def _draw_resource_bars(self, surface: pygame.Surface, dante: "Dante"):
        a = self._alpha

        def bar(y: int, frac: float, fill_col, bg_col, label: str):
            bx = self.BAR_X
            # Background
            s = pygame.Surface((HUD_BAR_W + 4, HUD_BAR_H + 4), pygame.SRCALPHA)
            s.fill((*bg_col, min(a, 160)))
            surface.blit(s, (bx - 2, y - 2))
            # Fill
            fw = max(0, int(HUD_BAR_W * frac))
            if fw > 0:
                fs = pygame.Surface((fw, HUD_BAR_H), pygame.SRCALPHA)
                fs.fill((*fill_col, a))
                surface.blit(fs, (bx, y))
            # Label
            lbl = self._font_sm.render(label, True, (*PARCHMENT_DIM, a))
            surface.blit(lbl, (bx + HUD_BAR_W + 8, y - 2))

        bar(self.HP_Y,    dante.hp_fraction,           CRIMSON,     CRIMSON_DARK,  "VITA")
        bar(self.STAM_Y,  dante.stamina.fraction,       SILVER,      SILVER_DIM,   "VIGOR")
        bar(self.METER_Y, dante.meter.fraction,         GOLD,        GOLD_DIM,     "METRO")

    def _draw_boss_bar(self, surface: pygame.Surface, boss: "Boss"):
        bar_w = 600
        bar_h = 10
        bx    = (SCREEN_W - bar_w) // 2
        by    = SCREEN_H - HUD_MARGIN - bar_h - 30

        # Name in rotunda script
        name_surf = self._font_rot.render(boss.name.upper(), True, PARCHMENT)
        surface.blit(name_surf, ((SCREEN_W - name_surf.get_width()) // 2, by - 26))

        # Background + fill
        pygame.draw.rect(surface, (25, 15, 15), (bx, by, bar_w, bar_h))
        fw = max(0, int(bar_w * boss.hp_fraction))
        pygame.draw.rect(surface, CRIMSON, (bx, by, fw, bar_h))

        # Resolve wax seal (below HP bar)
        pygame.draw.rect(surface, (30, 22, 8), (bx, by + bar_h + 3, bar_w, 4))
        rfw = max(0, int(bar_w * boss.resolve.fraction))
        seal_col = (160, 120, 20) if not boss.resolve.broken else (255, 200, 0)
        pygame.draw.rect(surface, seal_col, (bx, by + bar_h + 3, rfw, 4))

        # Phase dots
        from src.entities.boss import BossPhase
        phases = [BossPhase.P1, BossPhase.P2, BossPhase.P3]
        for i, ph in enumerate(phases):
            col  = GOLD if boss.phase == ph else PARCHMENT_DIM
            size = 8    if boss.phase == ph else 5
            px   = bx + bar_w // 2 + (i - 1) * 20
            pygame.draw.circle(surface, col, (px, by + bar_h + 16), size // 2)

    def _draw_zone_card(self, surface: pygame.Surface):
        lines = self._zone_text.split("\n") if self._zone_text else []
        if not lines:
            return
        fade = min(1.0, self._zone_timer / 30) * min(1.0, self._zone_timer / 180)
        alpha = int(255 * fade)
        y     = SCREEN_H // 3

        # Illuminated drop-cap style
        title = self._font_rot.render(lines[0].upper(), True, PARCHMENT)
        ts    = pygame.Surface(title.get_size(), pygame.SRCALPHA)
        ts.blit(title, (0, 0))
        ts.set_alpha(alpha)
        surface.blit(ts, ((SCREEN_W - title.get_width()) // 2, y))

        if len(lines) > 1:
            sub   = self._font_md.render(lines[1], True, PARCHMENT_DIM)
            ss    = pygame.Surface(sub.get_size(), pygame.SRCALPHA)
            ss.blit(sub, (0, 0))
            ss.set_alpha(alpha)
            surface.blit(ss, ((SCREEN_W - sub.get_width()) // 2, y + 44))

    def _draw_finisher_pop(self, surface: pygame.Surface):
        fade  = min(1.0, self._finisher_timer / 30)
        alpha = int(230 * fade)
        surf  = self._font_rot.render(self._finisher_text, True, GOLD)
        ss    = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        ss.blit(surf, (0, 0))
        ss.set_alpha(alpha)
        x = (SCREEN_W - surf.get_width()) // 2
        y = SCREEN_H // 2 - 60
        surface.blit(ss, (x, y))

    def _draw_cast_progress(self, surface: pygame.Surface, dante: "Dante"):
        bar_w = 200
        bar_h = 6
        bx    = (SCREEN_W - bar_w) // 2
        by    = self.HP_Y - 24
        pygame.draw.rect(surface, (30, 25, 10), (bx, by, bar_w, bar_h))
        fw = max(0, int(bar_w * self._cast_progress))
        pygame.draw.rect(surface, BEATRICE_GOLD, (bx, by, fw, bar_h))
        if self._cast_name:
            ns = self._font_sm.render(self._cast_name, True, PARCHMENT_DIM)
            surface.blit(ns, ((SCREEN_W - ns.get_width()) // 2, by - 18))

    def _draw_prompt(self, surface: pygame.Surface):
        s   = self._font_sm.render(self._prompt, True, PARCHMENT_DIM)
        bx  = (SCREEN_W - s.get_width()) // 2
        by  = SCREEN_H - HUD_MARGIN - 60
        bg  = pygame.Surface((s.get_width() + 12, s.get_height() + 8), pygame.SRCALPHA)
        bg.fill((10, 8, 6, 160))
        surface.blit(bg, (bx - 6, by - 4))
        surface.blit(s, (bx, by))

    def _draw_locket(self, surface: pygame.Surface, dante: "Dante"):
        locket = dante.progression.locket
        dot_r  = 5
        dx     = HUD_MARGIN
        dy     = self.HP_Y - 20
        for i in range(locket.max_charges):
            col = BEATRICE_GOLD if i < locket.charges else (40, 35, 25)
            pygame.draw.circle(surface, col,
                               (dx + i * (dot_r * 2 + 4), dy), dot_r)

    def _draw_verse_slot(self, surface: pygame.Surface, dante: "Dante"):
        book  = dante.verse_book
        verse = book.active_verse
        if verse is None:
            return
        x = HUD_MARGIN
        y = self.METER_Y + HUD_BAR_H + 12
        from src.systems.verse_system import VerseFX
        col = VerseFX.color_for(verse.invocation.value)
        gl  = VerseFX.glyph_for(verse.form.value)
        label = f"{gl} {verse.name}  [{verse.meter_cost:.0f}m]"
        ls = self._font_sm.render(label, True, col)
        surface.blit(ls, (x, y))

    def _draw_lock_on_name(self, surface: pygame.Surface):
        t = self._lock_on_target
        if t is None or not t.alive:
            return
        s = self._font_sm.render(f"◎ {t.name}", True, GOLD)
        surface.blit(s, ((SCREEN_W - s.get_width()) // 2, HUD_MARGIN))

    def _draw_corruption(self, surface: pygame.Surface, dante: "Dante"):
        tier = dante.verse_book.corruption_tier
        if tier == 0:
            return
        msg = ["", "✦ touched by the forbidden", "✦ scarred by the forbidden",
               "✦ consumed by the forbidden"][tier]
        s = self._font_sm.render(msg, True, FORBIDDEN_INK)
        surface.blit(s, (HUD_MARGIN, self.METER_Y + HUD_BAR_H + 32))


class DeathScreen:
    """
    Death screen — single line of blackletter: 'NEL MEZZO DEL CAMMIN…'
    Fades in over 2 seconds; holds; then fades out.
    """

    HOLD_FRAMES  = 180
    FADE_FRAMES  = 60

    def __init__(self):
        pygame.font.init()
        self._font  = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_XL, bold=True)
        self._timer = 0
        self._active = False

    def show(self):
        self._timer  = 0
        self._active = True

    @property
    def finished(self) -> bool:
        total = self.FADE_FRAMES * 2 + self.HOLD_FRAMES
        return self._timer >= total

    def update(self):
        if self._active:
            self._timer += 1

    def draw(self, surface: pygame.Surface):
        if not self._active:
            return
        total = self.FADE_FRAMES * 2 + self.HOLD_FRAMES

        if self._timer < self.FADE_FRAMES:
            alpha = int(255 * self._timer / self.FADE_FRAMES)
        elif self._timer < self.FADE_FRAMES + self.HOLD_FRAMES:
            alpha = 255
        else:
            remain = self._timer - self.FADE_FRAMES - self.HOLD_FRAMES
            alpha  = int(255 * (1.0 - remain / self.FADE_FRAMES))

        alpha = max(0, min(255, alpha))

        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, min(alpha, 200)))
        surface.blit(overlay, (0, 0))

        text  = self._font.render("NEL MEZZO DEL CAMMIN…", True, PARCHMENT)
        ts    = pygame.Surface(text.get_size(), pygame.SRCALPHA)
        ts.blit(text, (0, 0))
        ts.set_alpha(alpha)
        x = (SCREEN_W - text.get_width()) // 2
        y = (SCREEN_H - text.get_height()) // 2
        surface.blit(ts, (x, y))


class WaystoneMenu:
    """
    Level-up screen at Waystones.
    Rendered as a writing desk with Virgil's narration in the margin.
    """

    def __init__(self):
        pygame.font.init()
        self._font_md  = pygame.font.SysFont(FONT_BODY, FONT_SIZE_MD)
        self._font_sm  = pygame.font.SysFont(FONT_BODY, FONT_SIZE_SM)
        self._font_rot = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_LG, bold=True)
        self._selected = 0

    def draw(self, surface: pygame.Surface, dante):
        from src.constants import STAT_NAMES, STAT_KEYS
        prog = dante.progression

        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((8, 6, 4, 230))
        surface.blit(overlay, (0, 0))

        # Title
        title = self._font_rot.render("VERGILIO PARLA", True, PARCHMENT)
        surface.blit(title, ((SCREEN_W - title.get_width()) // 2, 60))

        # Virgil quote
        quote = "\"Spend your Ink, and you grow stronger.\""
        qs    = self._font_sm.render(quote, True, PARCHMENT_DIM)
        surface.blit(qs, ((SCREEN_W - qs.get_width()) // 2, 110))

        # Ink display
        ink_s = self._font_md.render(
            f"Ink carried: {prog.ink.carried:.0f}    "
            f"Next level costs: {prog.ink_cost_display()}",
            True, GOLD,
        )
        surface.blit(ink_s, (HUD_MARGIN * 3, 160))

        # Stat list
        stats_dict = prog.stats.as_dict()
        for i, (name, key) in enumerate(zip(STAT_NAMES, STAT_KEYS)):
            y    = 210 + i * 38
            col  = GOLD if i == self._selected else PARCHMENT
            can  = prog.ink.can_level_up(prog.stats.total_levels)
            line = f"  {name:<14} {stats_dict[key]:>3}"
            if i == self._selected and can:
                line += "  ← [CONFIRM to level up]"
            elif i == self._selected:
                line += "  ← insufficient Ink"
            s    = self._font_md.render(line, True, col)
            surface.blit(s, (HUD_MARGIN * 3, y))

        # Derived stats
        st  = prog.stats
        y_d = 210 + len(STAT_NAMES) * 38 + 20
        for desc in [
            f"  HP: {st.max_hp:.0f}    Stamina: {st.max_stamina:.0f}    Meter: {st.max_meter:.0f}",
            f"  Attack: {st.physical_attack:.0f}    Verse ×: {st.verse_power:.2f}",
        ]:
            s = self._font_sm.render(desc, True, SILVER)
            surface.blit(s, (HUD_MARGIN * 3, y_d))
            y_d += 22

        # Controls reminder
        ctrl = self._font_sm.render(
            "[W/S] Navigate   [Enter] Confirm   [Esc] Leave", True, PARCHMENT_DIM,
        )
        surface.blit(ctrl, ((SCREEN_W - ctrl.get_width()) // 2, SCREEN_H - 50))

    def navigate(self, direction: int):
        from src.constants import STAT_KEYS
        self._selected = (self._selected + direction) % len(STAT_KEYS)

    def confirm(self, dante) -> bool:
        from src.constants import STAT_KEYS
        key    = STAT_KEYS[self._selected]
        result = dante.progression.attempt_level_up(key)
        if result:
            dante.sync_stats()
        return result
