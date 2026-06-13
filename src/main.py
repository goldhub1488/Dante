#!/usr/bin/env python3
"""
INFERNO: THE DESCENT OF DANTE
Entry point.

Run:
    python src/main.py

Controls:
    WASD / Arrow keys — move
    J                 — light attack
    K                 — heavy attack
    Space             — dodge
    L                 — parry
    F                 — cast active verse
    H                 — use Beatrice's Locket (heal)
    E                 — interact (Waystones)
    Tab               — open Codex (verse composition / lore)
    Esc               — close menus
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.game import Game


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
