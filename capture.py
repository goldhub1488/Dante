"""
Headless driver: boots the game, walks through key screens, saves screenshots.
Run via:  xvfb-run -s "-screen 0 1280x720x24" python capture.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from src.constants import SCREEN_W, SCREEN_H, TARGET_FPS
from src.game import Game, GameState
from src.entities.entity import EntityState

pygame.init()
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("INFERNO — capture")
clock  = pygame.time.Clock()

game = Game.__new__(Game)
game.__init__()
game.screen = screen

shots = {}

def tick(n=1):
    for _ in range(n):
        game._handle_events()
        game._update()
        game._draw()
        pygame.display.flip()
        clock.tick(60)

def save(name):
    pygame.image.save(screen, f"/tmp/{name}.png")
    shots[name] = f"/tmp/{name}.png"
    print(f"  saved {name}.png")

# ── 1. Main menu ─────────────────────────────────────────────────────────────
print("Main menu …")
tick(80)
save("01_main_menu")

# ── 2. Prologue beat 1 — Vespers ─────────────────────────────────────────────
print("Prologue — beat 1 …")
# Simulate pressing Enter to start — post a KEYDOWN event
ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="\r")
pygame.event.post(ev)
tick(80)
save("02_prologue_vespers")

# ── 3. Prologue beat 2 — The Bells Ring Wrong ────────────────────────────────
print("Prologue — beat 2 …")
game._advance_prologue()
tick(80)
save("03_prologue_bells")

# ── 4. Prologue beat 4 — The Gate ────────────────────────────────────────────
print("Prologue — gate …")
game._advance_prologue()
game._advance_prologue()
tick(80)
save("04_prologue_gate")

# ── 5. Prologue beat 5 — Virgil ──────────────────────────────────────────────
print("Prologue — Virgil …")
game._advance_prologue()
tick(80)
save("05_prologue_virgil")

# ── 6. Enter game world (Vestibule) ──────────────────────────────────────────
print("Entering Vestibule …")
game._advance_prologue()   # step 5 → playing
tick(120)
save("06_vestibule")

# ── 7. Move Dante around ─────────────────────────────────────────────────────
print("Moving Dante …")
if game.dante:
    from src.constants import MOVE_SPEED
    game.dante.vx = MOVE_SPEED
    game.dante.set_state(EntityState.MOVING)
    tick(60)
    game.dante.vx = 0
    game.dante.vy = MOVE_SPEED
    tick(60)
    game.dante.stop()
    game.dante.set_state(EntityState.IDLE)
save("07_moving")

# ── 8. Light attack ──────────────────────────────────────────────────────────
print("Light attack …")
if game.dante:
    game.dante.controller.request_light_attack()
    tick(30)
save("08_light_attack")

# ── 9. Heavy attack ──────────────────────────────────────────────────────────
print("Heavy attack …")
if game.dante:
    game.dante.set_state(EntityState.IDLE)
    game.dante.stamina.current = game.dante.stamina.max
    game.dante.controller.request_heavy_attack()
    tick(35)
save("09_heavy_attack")

# ── 10. Open Codex ───────────────────────────────────────────────────────────
print("Opening Codex …")
game.codex.open()
game.state = GameState.CODEX
tick(30)
save("10_codex_fragments")

# ── 11. Compose page ─────────────────────────────────────────────────────────
print("Codex compose …")
from src.ui.codex import CodexPage
game.codex._page = CodexPage.COMPOSE
tick(10)
save("11_codex_compose")

# ── 12. Lore page ────────────────────────────────────────────────────────────
print("Codex lore …")
game.codex._page = CodexPage.LORE
tick(10)
save("12_codex_lore")

# ── 13. Back to game, open Waystone ──────────────────────────────────────────
print("Waystone menu …")
game.codex.close()
game.state = GameState.WAYSTONE
tick(30)
save("13_waystone_menu")

# ── 14. Death screen ─────────────────────────────────────────────────────────
print("Death screen …")
game.state = GameState.DEATH
game.death_screen.show()
tick(80)
save("14_death_screen")

print("\nAll screenshots captured:")
for k, v in shots.items():
    print(f"  {k}: {v}")

pygame.quit()
