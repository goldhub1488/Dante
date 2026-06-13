"""
Codex — the illuminated manuscript inventory/verse-composition screen.

Pages turn with real paper physics and sound.
Items are rendered as marginalia illustrations with rubricated descriptions.
Verse composition is a writing desk: fragments are movable scraps of parchment
physically arranged into tercets, then penned in with ink animation.
"""

from __future__ import annotations
from enum import Enum, auto
from typing import Optional, TYPE_CHECKING

import pygame

from src.constants import (
    SCREEN_W, SCREEN_H, CODEX_W, CODEX_H,
    PARCHMENT, PARCHMENT_DIM, INK_DARK, INK_MID,
    GOLD, GOLD_DIM, CRIMSON, SILVER, BEATRICE_GOLD,
    FONT_BODY, FONT_ROTUNDA, FONT_SIZE_SM, FONT_SIZE_MD, FONT_SIZE_LG,
    INVOCATIONS, FORMS, VOLTAS,
)
from src.systems.verse_system import CantoFragment, Verse, FragmentRarity

if TYPE_CHECKING:
    from src.entities.dante import Dante


class CodexPage(Enum):
    FRAGMENTS  = auto()
    COMPOSE    = auto()
    VERSES     = auto()
    LORE       = auto()


RARITY_COLOR = {
    FragmentRarity.COMMON:    PARCHMENT,
    FragmentRarity.UNCOMMON:  (200, 210, 160),
    FragmentRarity.RARE:      GOLD,
    FragmentRarity.FORBIDDEN: (180, 80, 180),
}


class Codex:
    """
    Full-screen illuminated codex UI.
    Pauses the game while open.
    """

    def __init__(self):
        pygame.font.init()
        self._font_sm  = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_SM)
        self._font_md  = pygame.font.SysFont(FONT_BODY,    FONT_SIZE_MD)
        self._font_rot = pygame.font.SysFont(FONT_ROTUNDA, FONT_SIZE_LG, bold=True)

        self._page: CodexPage = CodexPage.FRAGMENTS
        self._open  = False

        # Compose page state
        self._compose_slot   = 0   # 0=inv, 1=form, 2=volta
        self._compose_cursor = [0, 0, 0]   # cursor per slot
        self._compose_preview: Optional[Verse] = None
        self._compose_name    = ""

        # Fragments page cursor
        self._frag_cursor    = 0
        self._frag_slot_view = "invocation"  # which slot tab is showing

        # Verses page cursor
        self._verse_cursor   = 0

        # Page turn animation
        self._turn_timer     = 0

    @property
    def is_open(self) -> bool:
        return self._open

    def open(self):
        self._open = True
        self._page = CodexPage.FRAGMENTS

    def close(self):
        self._open = False

    def toggle(self):
        if self._open:
            self.close()
        else:
            self.open()

    # ── Input ────────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event, dante: "Dante") -> bool:
        """Returns True if the event was consumed."""
        if not self._open:
            return False

        if event.type != pygame.KEYDOWN:
            return True  # consume all events while open

        k = event.key

        if k == pygame.K_ESCAPE or k == pygame.K_TAB:
            self.close()
            return True

        # Tab navigation
        pages = list(CodexPage)
        if k == pygame.K_LEFT:
            idx = pages.index(self._page)
            self._page = pages[(idx - 1) % len(pages)]
            self._turn_timer = 15
            return True
        if k == pygame.K_RIGHT:
            idx = pages.index(self._page)
            self._page = pages[(idx + 1) % len(pages)]
            self._turn_timer = 15
            return True

        if self._page == CodexPage.COMPOSE:
            return self._handle_compose(event, dante)
        if self._page == CodexPage.FRAGMENTS:
            return self._handle_fragments(event, dante)
        if self._page == CodexPage.VERSES:
            return self._handle_verses(event, dante)

        return True

    def _handle_fragments(self, event: pygame.event.Event, dante: "Dante") -> bool:
        k = event.key
        slots = ["invocation", "form", "volta"]
        frags = dante.verse_book.fragments_by_slot(self._frag_slot_view)

        if k == pygame.K_UP:
            self._frag_cursor = max(0, self._frag_cursor - 1)
        elif k == pygame.K_DOWN:
            self._frag_cursor = min(len(frags) - 1, self._frag_cursor + 1)
        elif k in (pygame.K_q, pygame.K_e):
            idx = slots.index(self._frag_slot_view)
            d   = -1 if k == pygame.K_q else 1
            self._frag_slot_view = slots[(idx + d) % len(slots)]
            self._frag_cursor    = 0
        return True

    def _handle_compose(self, event: pygame.event.Event, dante: "Dante") -> bool:
        k    = event.key
        book = dante.verse_book

        slots_map = ["invocation", "form", "volta"]
        frags = book.fragments_by_slot(slots_map[self._compose_slot])

        if k == pygame.K_UP:
            self._compose_cursor[self._compose_slot] = max(
                0, self._compose_cursor[self._compose_slot] - 1,
            )
        elif k == pygame.K_DOWN:
            self._compose_cursor[self._compose_slot] = min(
                len(frags) - 1, self._compose_cursor[self._compose_slot] + 1,
            )
        elif k in (pygame.K_a, pygame.K_d):
            delta = -1 if k == pygame.K_a else 1
            self._compose_slot = (self._compose_slot + delta) % 3

        elif k == pygame.K_RETURN:
            # Try to compose
            inv   = book.fragments_by_slot("invocation")
            forms = book.fragments_by_slot("form")
            volts = book.fragments_by_slot("volta")
            if inv and forms and volts:
                i_idx = self._compose_cursor[0]
                f_idx = self._compose_cursor[1]
                v_idx = self._compose_cursor[2]
                if i_idx < len(inv) and f_idx < len(forms) and v_idx < len(volts):
                    verse = book.compose(inv[i_idx], forms[f_idx], volts[v_idx])
                    if verse:
                        self._compose_preview = verse
                        # Auto-hotkey if slot empty
                        for i in range(book.MAX_HOTKEYS):
                            if book.hotkeys[i] is None:
                                book.hotkey(i, verse)
                                break
        return True

    def _handle_verses(self, event: pygame.event.Event, dante: "Dante") -> bool:
        k     = event.key
        book  = dante.verse_book
        if k == pygame.K_UP:
            self._verse_cursor = max(0, self._verse_cursor - 1)
        elif k == pygame.K_DOWN:
            self._verse_cursor = min(len(book.composed) - 1, self._verse_cursor + 1)
        elif k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
            slot  = k - pygame.K_1
            if self._verse_cursor < len(book.composed):
                book.hotkey(slot, book.composed[self._verse_cursor])
        return True

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface, dante: "Dante"):
        if not self._open:
            return

        # Parchment overlay
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surface.blit(overlay, (0, 0))

        cx  = (SCREEN_W - CODEX_W) // 2
        cy  = (SCREEN_H - CODEX_H) // 2
        r   = pygame.Rect(cx, cy, CODEX_W, CODEX_H)

        # Page background — parchment
        pygame.draw.rect(surface, (225, 210, 175), r)
        pygame.draw.rect(surface, INK_MID, r, 3)

        # Page tabs
        self._draw_tabs(surface, cx, cy)

        # Content area
        content_r = pygame.Rect(cx + 20, cy + 60, CODEX_W - 40, CODEX_H - 80)

        if self._page == CodexPage.FRAGMENTS:
            self._draw_fragments(surface, content_r, dante)
        elif self._page == CodexPage.COMPOSE:
            self._draw_compose(surface, content_r, dante)
        elif self._page == CodexPage.VERSES:
            self._draw_verses(surface, content_r, dante)
        elif self._page == CodexPage.LORE:
            self._draw_lore(surface, content_r, dante)

        # Controls footer
        ctrl = self._font_sm.render(
            "[←/→] Turn page   [Esc] Close   [A/D or Q/E] Navigate slots",
            True, INK_MID,
        )
        surface.blit(ctrl, (cx + 20, cy + CODEX_H - 28))

    def _draw_tabs(self, surface, cx, cy):
        tabs  = ["FRAGMENTS", "COMPOSE", "VERSES", "LORE"]
        pages = list(CodexPage)
        tw    = CODEX_W // len(tabs)
        for i, (tab, page) in enumerate(zip(tabs, pages)):
            tx   = cx + i * tw
            col  = GOLD if self._page == page else PARCHMENT_DIM
            bg   = (200, 185, 150) if self._page == page else (180, 165, 130)
            pygame.draw.rect(surface, bg, (tx, cy, tw, 36))
            pygame.draw.rect(surface, INK_MID, (tx, cy, tw, 36), 1)
            s    = self._font_sm.render(tab, True, col)
            surface.blit(s, (tx + (tw - s.get_width()) // 2, cy + 10))

    def _draw_fragments(self, surface, rect, dante):
        book  = dante.verse_book
        slots = ["invocation", "form", "volta"]
        slot_labels = ["INVOCATION", "FORM", "VOLTA"]

        # Slot tabs
        sw = rect.width // 3
        for i, (sl, lb) in enumerate(zip(slots, slot_labels)):
            col = GOLD if sl == self._frag_slot_view else INK_MID
            s   = self._font_sm.render(lb, True, col)
            surface.blit(s, (rect.x + i * sw + 10, rect.y))

        y     = rect.y + 28
        frags = book.fragments_by_slot(self._frag_slot_view)
        for i, frag in enumerate(frags):
            col    = RARITY_COLOR.get(frag.rarity, PARCHMENT)
            cursor = "▶ " if i == self._frag_cursor else "  "
            line   = f"{cursor}{frag.value}  —  {frag.text_en}"
            if frag.is_forbidden:
                line += "  [FORBIDDEN]"
            s = self._font_sm.render(line, True, col)
            surface.blit(s, (rect.x + 10, y))
            y += 22
            if y > rect.bottom - 30:
                break

        # Fragment detail
        if frags and self._frag_cursor < len(frags):
            f      = frags[self._frag_cursor]
            detail = f"\"{f.text_it}\""
            ds     = self._font_sm.render(detail, True, INK_MID)
            surface.blit(ds, (rect.x + 10, rect.bottom - 50))

    def _draw_compose(self, surface, rect, dante):
        book = dante.verse_book
        slots_map = ["invocation", "form", "volta"]
        labels    = ["INVOCATION", "FORM", "VOLTA"]
        sw        = rect.width // 3

        for i, (sl, lb) in enumerate(zip(slots_map, labels)):
            sx     = rect.x + i * sw + 5
            frags  = book.fragments_by_slot(sl)
            cur    = self._compose_cursor[i]
            active = i == self._compose_slot

            # Column header
            col = GOLD if active else INK_MID
            hs  = self._font_sm.render(lb, True, col)
            surface.blit(hs, (sx, rect.y))

            # Fragment list
            y = rect.y + 26
            for j, frag in enumerate(frags):
                frag_col = RARITY_COLOR.get(frag.rarity, PARCHMENT)
                cursor_m = "▶ " if (active and j == cur) else "  "
                s        = self._font_sm.render(cursor_m + frag.value, True, frag_col)
                surface.blit(s, (sx, y))
                y += 20

        # Compose preview
        if self._compose_preview:
            y = rect.bottom - 130
            ps = self._font_sm.render("COMPOSED:", True, GOLD)
            surface.blit(ps, (rect.x + 10, y))
            for line in self._compose_preview.describe().split("\n"):
                y  += 18
                ls  = self._font_sm.render(line, True, INK_DARK)
                surface.blit(ls, (rect.x + 10, y))

        # Instruction
        ins = self._font_sm.render("[Enter] Compose tercet", True, PARCHMENT_DIM)
        surface.blit(ins, (rect.x + 10, rect.bottom - 28))

    def _draw_verses(self, surface, rect, dante):
        book = dante.verse_book
        y    = rect.y

        header = self._font_rot.render("COMPOSED VERSES", True, INK_DARK)
        surface.blit(header, (rect.x, y))
        y += 38

        for i, verse in enumerate(book.composed):
            col    = GOLD if i == self._verse_cursor else INK_DARK
            cursor = "▶ " if i == self._verse_cursor else "  "
            s      = self._font_md.render(cursor + verse.name, True, col)
            surface.blit(s, (rect.x + 10, y))
            y += 26
            if y > rect.bottom - 80:
                break

        # Verse detail
        if book.composed and self._verse_cursor < len(book.composed):
            v = book.composed[self._verse_cursor]
            dy = rect.bottom - 90
            for line in v.describe().split("\n"):
                s = self._font_sm.render(line, True, INK_MID)
                surface.blit(s, (rect.x + 10, dy))
                dy += 18

        # Hotkey display
        hk_y = rect.bottom - 150
        hs   = self._font_sm.render("Hotkeys: [1/2/3/4] Assign selected verse to slot", True, PARCHMENT_DIM)
        surface.blit(hs, (rect.x + 10, hk_y))
        for i, hv in enumerate(book.hotkeys):
            col = GOLD if book.active_slot == i else PARCHMENT_DIM
            name = hv.name if hv else "(empty)"
            s    = self._font_sm.render(f"  [{i+1}] {name}", True, col)
            surface.blit(s, (rect.x + 10, hk_y + 18 + i * 18))

    def _draw_lore(self, surface, rect, dante):
        prog = dante.progression
        y    = rect.y

        header = self._font_rot.render("THE POET'S JOURNEY", True, INK_DARK)
        surface.blit(header, (rect.x, y))
        y += 40

        lines = [
            f"Circles descended: {sorted(prog.circles_cleared)}",
            f"Ink carried:       {prog.ink.carried:.0f}",
            f"Mercy given:       {prog.mercy_count}",
            f"Betrayals:         {prog.betrayal_count}",
            f"Virgil's trust:    {prog.virgil_trust}/10",
            "",
            "Named souls spared:",
        ]
        lines += [f"  · {s}" for s in sorted(prog.named_souls_spared)] or ["  (none yet)"]
        lines += [
            "",
            f"Verse corruption:  {dante.verse_book.corruption:.0f}/100"
            f"  (tier {dante.verse_book.corruption_tier})",
            "",
            "Ending eligibility:",
        ]
        endings = prog.ending_eligibility()
        endings["poet_crowned"] = dante.verse_book.corruption >= 80
        for name, elig in endings.items():
            symbol = "✦" if elig else "·"
            lines.append(f"  {symbol} {name.replace('_', ' ').title()}")

        for line in lines:
            s = self._font_sm.render(line, True, INK_DARK)
            surface.blit(s, (rect.x + 10, y))
            y += 20
            if y > rect.bottom - 30:
                break
