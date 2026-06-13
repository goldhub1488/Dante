"""
Game-wide constants for INFERNO: THE DESCENT OF DANTE
"""

# ── Window ──────────────────────────────────────────────────────────────────
TITLE         = "INFERNO: THE DESCENT OF DANTE"
SCREEN_W      = 1280
SCREEN_H      = 720
TARGET_FPS    = 60
TILE_SIZE     = 64

# ── Palette — desaturated, parchment-toned ──────────────────────────────────
BLACK         = (  0,   0,   0)
WHITE         = (255, 255, 255)
PARCHMENT     = (240, 225, 190)
PARCHMENT_DIM = (180, 165, 130)
INK_DARK      = ( 28,  18,  10)
INK_MID       = ( 60,  42,  24)
GOLD          = (212, 175,  55)
GOLD_DIM      = (140, 110,  30)
CRIMSON       = (140,  20,  20)
CRIMSON_DARK  = ( 80,  10,  10)
SILVER        = (180, 185, 195)
SILVER_DIM    = (110, 115, 120)
SHADOW_ICHOR  = ( 18,  14,  22)
ASH_GREY      = ( 80,  78,  76)
GREY_LIGHT    = (130, 128, 126)
HELLFIRE      = (210, 100,  20)
HELLFIRE_DIM  = (140,  55,   8)
FROST_WHITE   = (210, 230, 245)
FROST_BLUE    = (140, 175, 210)
FORBIDDEN_INK = ( 30,  10,  50)

# Dante's blood (red — living contrast against shadow-ichor of the damned)
DANTE_BLOOD   = (200,  40,  40)

# Beatrice's golden soul-light
BEATRICE_GOLD = (255, 230,  90)

# ── UI Geometry ─────────────────────────────────────────────────────────────
HUD_MARGIN        = 24
HUD_BAR_W         = 280
HUD_BAR_H         = 8
HUD_BAR_SPACING   = 14
HUD_FADE_DELAY    = 240   # frames of peace before HUD fades
HUD_FADE_DURATION = 60

CODEX_W = 900
CODEX_H = 600

# ── Player stats (base, before stat allocation) ─────────────────────────────
BASE_VIGOR      = 10
BASE_ENDURANCE  = 10
BASE_STRENGTH   = 10
BASE_DEXTERITY  = 10
BASE_ELOQUENCE  = 10   # verse casting
BASE_FAITH      = 10   # blessed-weapon bonuses

# Derived from stats
def max_hp(vigor):       return 300 + (vigor - 10) * 25
def max_stamina(end):    return 100 + (end - 10) * 8
def max_meter(eloq):     return 100 + (eloq - 10) * 10

# ── Stamina ──────────────────────────────────────────────────────────────────
STAMINA_REGEN_RATE    = 0.35   # per frame when not acting
STAMINA_REGEN_DELAY   = 45     # frames after last action before regen starts
LIGHT_ATTACK_COST     = 15
HEAVY_ATTACK_COST     = 28
DODGE_COST            = 20
PARRY_COST            = 10

# ── Meter (rhythm resource) ──────────────────────────────────────────────────
METER_ON_PARRY_PERFECT = 20
METER_ON_PARRY         = 10
METER_ON_LIGHT_HIT     = 5
METER_ON_HEAVY_HIT     = 10
METER_ON_FINISHER      = 35
METER_ON_DODGE_PERFECT = 12
METER_DECAY_RATE       = 0.04  # per frame while in combat

# ── Combat timing (frames @ 60 fps) ─────────────────────────────────────────
PARRY_WINDOW          = 8    # frames of active parry
PARRY_RECOVERY        = 22
IFRAMES_DODGE         = 14
DODGE_RECOVERY        = 18
LIGHT_ATTACK_STARTUP  = 10
LIGHT_ATTACK_ACTIVE   = 6
LIGHT_ATTACK_RECOVERY = 12
HEAVY_ATTACK_STARTUP  = 22
HEAVY_ATTACK_ACTIVE   = 8
HEAVY_ATTACK_RECOVERY = 20
HITSTOP_LIGHT         = 4    # frames (~67ms)
HITSTOP_HEAVY         = 7    # frames (~117ms)
HITSTOP_FINISHER      = 10
CAESURA_WINDOW        = 20   # time-slow frames on perfect cast-under-attack

# ── Posture (Resolve) ────────────────────────────────────────────────────────
POSTURE_REGEN_DELAY   = 90   # frames after last hit
POSTURE_REGEN_RATE    = 0.5

# ── Verse System ─────────────────────────────────────────────────────────────
VERSE_SLOTS           = 3    # Invocation, Form, Volta
INVOCATIONS  = ["Light", "Flame", "Ice", "Wind", "Blood", "Silence"]
FORMS        = ["Bolt", "Ward", "Blade", "Hymn", "Lantern", "Chain", "Burst", "Veil"]
VOLTAS       = ["Echo", "Lifesteal", "Stagger", "Slow", "Reveal", "Bind",
                "Shatter", "Blight", "Surge", "Hollow"]

# Cast times (frames, interruptible)
BASE_CAST_FRAMES  = 35
CAST_FRAMES_DELTA = 8    # added per 'heavy' component

# ── Circles ──────────────────────────────────────────────────────────────────
CIRCLE_DATA = [
    {"id": 0,  "name": "Vestibule",         "subtitle": "Plain of the Uncommitted",
     "color": (60, 60, 58),        "light": ASH_GREY,     "warden": None},
    {"id": 1,  "name": "Circle I",          "subtitle": "Limbo, the Grey Forests",
     "color": (55, 65, 55),        "light": SILVER,       "warden": None},
    {"id": 2,  "name": "Circle II",         "subtitle": "The Tempest of Lust",
     "color": (45, 40, 60),        "light": (120, 90, 160), "warden": "Minos, the Coiled Judge"},
    {"id": 3,  "name": "Circle III",        "subtitle": "The Sleet of the Gluttons",
     "color": (38, 48, 52),        "light": FROST_BLUE,   "warden": "Cerberus, the Threefold Hunger"},
    {"id": 4,  "name": "Circle IV",         "subtitle": "The Wheel of Avarice",
     "color": (80, 68, 20),        "light": GOLD_DIM,     "warden": "Plutus, the Choked Tongue"},
    {"id": 5,  "name": "Circle V",          "subtitle": "The Styx Marshes of Wrath",
     "color": (30, 38, 28),        "light": (60, 90, 50), "warden": "Phlegyas"},
    {"id": 6,  "name": "City of Dis",       "subtitle": "The Iron Metropolis",
     "color": (60, 28, 18),        "light": HELLFIRE_DIM, "warden": "The Furies"},
    {"id": 7,  "name": "Circle VI",         "subtitle": "The Necropolis of Heresy",
     "color": (50, 30, 20),        "light": HELLFIRE,     "warden": "The Epicurean Choir"},
    {"id": 8,  "name": "Circle VII",        "subtitle": "The Three Rings of Violence",
     "color": (65, 25, 15),        "light": (180, 60, 20),"warden": "The Minotaur of the Broken Cliff"},
    {"id": 9,  "name": "Circle VIII",       "subtitle": "Malebolge, the Ten Trenches",
     "color": (35, 20, 15),        "light": (100, 40, 10),"warden": "Geryon, the Beast of Fraud"},
    {"id": 10, "name": "Circle IX",         "subtitle": "Cocytus, the Frozen Lake",
     "color": (20, 28, 42),        "light": FROST_WHITE,  "warden": "Lucifer, the Threefold Sorrow"},
]

# ── Progression ──────────────────────────────────────────────────────────────
STAT_NAMES    = ["Vigor", "Endurance", "Strength", "Dexterity", "Eloquence", "Faith"]
STAT_KEYS     = ["vigor", "endurance", "strength", "dexterity", "eloquence", "faith"]
INK_COST_BASE = 100
INK_COST_EXP  = 1.15   # cost = base * exp^(total_levels)
LOCKET_MAX_CHARGES = 5
LOCKET_HEAL_PERCENT = 0.45   # heals 45% of max HP per use

# ── Enemy Archetypes ──────────────────────────────────────────────────────────
ARCHETYPE_NEUTRAL  = "neutral"
ARCHETYPE_LUSTFUL  = "lustful"
ARCHETYPE_GLUTTON  = "glutton"
ARCHETYPE_AVARICIOUS = "avaricious"
ARCHETYPE_WRATHFUL = "wrathful"
ARCHETYPE_HERETIC  = "heretic"
ARCHETYPE_VIOLENT  = "violent"
ARCHETYPE_FRAUDSTER = "fraudster"
ARCHETYPE_TRAITOR  = "traitor"
ARCHETYPE_DEMON    = "demon"

# Contrapasso finisher names per archetype
CONTRAPASSO = {
    ARCHETYPE_NEUTRAL:    "Condemned to Wander",
    ARCHETYPE_LUSTFUL:    "Storm-Swept",
    ARCHETYPE_GLUTTON:    "Force-Fed the Light",
    ARCHETYPE_AVARICIOUS:"Buried in Gold",
    ARCHETYPE_WRATHFUL:   "Turned Upon Itself",
    ARCHETYPE_HERETIC:    "Sealed in the Tomb",
    ARCHETYPE_VIOLENT:    "Cast into the Blood",
    ARCHETYPE_FRAUDSTER:  "Chained in Deceit",
    ARCHETYPE_TRAITOR:    "Frozen in Betrayal",
    ARCHETYPE_DEMON:      "Cast Down Again",
}

# ── Movement / sprint ────────────────────────────────────────────────────────
MOVE_SPEED          = 3.2
SPRINT_SPEED        = 5.5
SPRINT_STAMINA_RATE = 0.30   # stamina drained per frame while sprinting
SPRINT_MIN_STAMINA  = 15.0   # minimum stamina required to start sprint

# ── Guard (hold RMB) ─────────────────────────────────────────────────────────
GUARD_DAMAGE_REDUCTION = 0.50   # guard absorbs 50 % of incoming damage
GUARD_STAMINA_COST     = 0.20   # per frame while in guard stance
GUARD_STAMINA_ON_HIT   = 12.0   # extra stamina lost when a blocked hit lands

# ── Lock-on ──────────────────────────────────────────────────────────────────
LOCK_ON_MAX_RANGE   = 450.0    # pixels; beyond this no target is selected
LOCK_ON_CAMERA_LERP = 0.09     # camera lerp when locked (slower → smoother)

# ── Input Actions (logical names, not keys) ──────────────────────────────────
ACTION_LIGHT    = "light_attack"
ACTION_HEAVY    = "heavy_attack"
ACTION_DODGE    = "dodge"
ACTION_PARRY    = "parry"
ACTION_GUARD    = "guard"
ACTION_CAST     = "cast_verse"
ACTION_INTERACT = "interact"
ACTION_LOCKET   = "use_locket"
ACTION_CODEX    = "open_codex"
ACTION_LOCK_ON  = "lock_on"
ACTION_CYCLE_VERSE_NEXT = "cycle_verse_next"
ACTION_CYCLE_VERSE_PREV = "cycle_verse_prev"

# ── PC (keyboard + mouse) control scheme — Elden Ring layout ─────────────────
#
#   Move            WASD
#   Sprint          Hold Shift + WASD
#   Light attack    LMB
#   Heavy attack    Shift + LMB  (or hold LMB for ~10 frames)
#   Parry / Guard   RMB  (tap = parry window, hold = guard stance)
#   Dodge / Roll    Space  (direction from WASD; backstep if no WASD)
#   Cast verse      F  (or Middle Mouse button)
#   Lock-on toggle  Middle Mouse click  /  Z key
#   Cycle verse     Mouse wheel  /  Q (prev) / E (next, when not interacting)
#   Use Locket      R
#   Interact        E  (priority over cycle-verse when near Waystone)
#   Open Codex      Tab
#   Pause / back    Esc

# ── Fonts (loaded from pygame system fonts as fallback) ─────────────────────
FONT_BODY    = "serif"
FONT_ROTUNDA = "monospace"   # blackletter substitute
FONT_SIZE_SM = 16
FONT_SIZE_MD = 22
FONT_SIZE_LG = 32
FONT_SIZE_XL = 56
FONT_SIZE_TITLE = 80

# ── Z-layers (drawing order) ─────────────────────────────────────────────────
LAYER_GROUND   = 0
LAYER_OBJECTS  = 1
LAYER_ENTITIES = 2
LAYER_FX       = 3
LAYER_UI       = 4
LAYER_OVERLAY  = 5
