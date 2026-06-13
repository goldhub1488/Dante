# INFERNO: THE DESCENT OF DANTE
### A Souls-like Action RPG

> *"Nel mezzo del cammin di nostra vita / mi ritrovai per una selva oscura…"*
> — Dante Alighieri, *Inferno*, Canto I

---

## Overview

A punishing, atmospheric action RPG in the lineage of Elden Ring and Dark Souls,
set inside Dante Alighieri's *Inferno*. The player is Dante — not a warrior by trade,
but a poet whose words carry divine weight — descending through the nine Circles to
reclaim the stolen soul of his murdered wife, Beatrice, from Satan.

**Design pillars:**
- The world is **vertical** — every zone is literally below the last
- Combat is **deliberate, readable, brutal** — every swing has commitment, every parry is a small act of faith
- Narrative told **the FromSoftware way** — item descriptions, damned souls in riddles, environmental tableaux — but anchored by one human thread: a man chasing his wife into the dark
- Visual identity: **Gustave Doré × Byzantine/Trecento art**, desaturated palette, warm gold only where Beatrice's soul has been

---

## Running the Prototype

### Requirements
```
Python 3.10+
pygame >= 2.5.0
```

### Install & run
```bash
pip install -r requirements.txt
python src/main.py
```

### Controls
| Key | Action |
|-----|--------|
| WASD / Arrows | Move |
| J | Light attack |
| K | Heavy attack |
| Space | Dodge (i-frames: 14 frames) |
| L | Parry |
| F | Cast active verse |
| H | Use Beatrice's Locket (heal ~45% HP) |
| E | Interact with Waystone |
| Tab | Open Codex (verse composition, lore) |
| Esc | Close menus |

---

## Project Structure

```
Dante/
├── src/
│   ├── main.py                   # Entry point
│   ├── game.py                   # Game loop, state machine, input
│   ├── constants.py              # All constants and configuration
│   │
│   ├── systems/
│   │   ├── combat.py             # Stamina, posture/Resolve, parry, hitstop, finishers
│   │   ├── verse_system.py       # Verse/magic: fragments, tercet composition, casting
│   │   └── progression.py       # Ink, stats, Beatrice's Locket, ending flags
│   │
│   ├── entities/
│   │   ├── entity.py             # Base entity: health, state machine, resolve
│   │   ├── dante.py              # Player character
│   │   ├── enemy.py              # Enemy AI + 9 sin-archetype behaviours
│   │   └── boss.py               # Boss phases: Standard Bearer, Minos, Cerberus, Minotaur, Lucifer
│   │
│   ├── world/
│   │   ├── circle.py             # Circle zones, rooms, environmental hazards, Beatrice trail
│   │   └── waystone.py           # Waystone checkpoints, Virgil's lines
│   │
│   └── ui/
│       ├── hud.py                # Illuminated HUD, death screen, Waystone menu
│       └── codex.py              # Codex: fragment browser, verse composer, lore
│
├── docs/
│   └── GDD.md                    # Full Game Design Document
│
└── requirements.txt
```

---

## Key Systems

### The Verse System
Magic is built from **Canto Fragments** — lines of terza rima recovered throughout Hell.
Every incantation is a tercet:

```
Invocation  ×  Form   ×  Volta
(element)      (delivery)   (modifier)

Light   ×  Bolt  ×  Echo     → bouncing light bolt
Flame   ×  Ward  ×  Stagger  → burning barrier that staggers
Ice     ×  Veil  ×  Slow     → frost shroud slowing enemies
```

6 invocations × 8 forms × 10 voltas = **480 combinations**. Casting is spoken aloud
in Italian (with subtitles). **Forbidden verses** are more powerful but scar Dante's
skin and drive toward darker endings.

### Meter — Rhythm as Resource
Instead of mana, Dante has **Meter** — a rhythm bar that fills from well-timed combat
(parries, perfect dodges, hits landing "on the beat") and decays during combat.
Fighting well makes Dante more eloquent. Swordplay feeds poetry; poetry feeds swordplay.

### Combat Loop
- **Stamina**: drains on attack, dodge, parry; regens after a delay
- **Resolve** (posture): breaks under sustained pressure → opens **Contrapasso Finisher** window
- **Hitstop**: 67ms on lights, 117ms on heavies — both attacker and defender freeze
- **Caesura**: if an attack lands during the final 30% of a verse cast, time slows and a free counter window opens
- **Contrapasso Finishers**: unique, sin-themed executions per archetype
  - Glutton: force-fed light down its throat
  - Wrathful: turned mid-swing against itself
  - Traitor: shattered like ice sculpture

### Beatrice's Locket
The healing item is literally Dante's memory of her. The swig animation is him pressing
it to his lips — not drinking. Refills at Waystones.

### Endings (driven by play, not menus)
The ending is the sum of **verse corruption** + **mercy/betrayal flags** + **verse choices in Lucifer's Phase 3**.

| Ending | Condition |
|--------|-----------|
| **The Morning Stars** | Low corruption, 10+ mercy acts, spare the weeping face |
| **The Tenth Circle** | Love as a trap — bind Beatrice's soul to the world |
| **The Poet Crowned** | Corruption >= 80 — replace Lucifer as Hell's warden |
| **La Vita Nuova** *(secret)* | All Canto Fragments + all named souls spared + Virgil trust 10 |

---

## The Nine Circles

| Circle | Subtitle | Warden |
|--------|----------|--------|
| Vestibule | Plain of the Uncommitted | — |
| I | Limbo, the Grey Forests | — (given passage by Aristotle) |
| II | The Tempest of Lust | Minos, the Coiled Judge |
| III | The Sleet of the Gluttons | Cerberus, the Threefold Hunger |
| IV | The Wheel of Avarice | Plutus, the Choked Tongue |
| V | The Styx Marshes of Wrath | Phlegyas |
| City of Dis | The Iron Metropolis | The Furies |
| VI | The Necropolis of Heresy | The Epicurean Choir |
| VII | The Three Rings of Violence | The Minotaur of the Broken Cliff |
| VIII | Malebolge, the Ten Trenches | Geryon, the Beast of Fraud |
| IX | Cocytus, the Frozen Lake | **Lucifer, the Threefold Sorrow** |

---

*"Dante made this game."*
