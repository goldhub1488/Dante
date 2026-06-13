"""
Verse System — Dante composes, not casts.

Magic is built from Canto Fragments arranged into tercets:
  Invocation (source)  +  Form (delivery)  +  Volta (modifier)

Casting is interruptible; perfect timing triggers a Caesura (free counter).
Forbidden verses are powerful but scar Dante's skin with black text.
"""

from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional

from src.constants import (
    INVOCATIONS, FORMS, VOLTAS,
    BASE_CAST_FRAMES, CAST_FRAMES_DELTA,
    METER_DECAY_RATE,
)


class FragmentRarity(Enum):
    COMMON    = auto()
    UNCOMMON  = auto()
    RARE      = auto()
    FORBIDDEN = auto()   # black-letter; corrupts Dante


@dataclass
class CantoFragment:
    """A single line of terza rima recovered in Hell."""
    slot:    str    # "invocation" | "form" | "volta"
    value:   str    # e.g. "Flame", "Bolt", "Stagger"
    text_it: str    # Italian line (spoken aloud when cast)
    text_en: str    # English subtitle
    rarity:  FragmentRarity = FragmentRarity.COMMON
    is_forbidden: bool = False

    def __str__(self):
        return f"[{self.slot.capitalize()}] {self.value} — \"{self.text_en}\""


@dataclass
class Verse:
    """
    A completed tercet: three fragments in order.
    Has a computed power, cast time, and Meter cost.
    """
    invocation: CantoFragment
    form:       CantoFragment
    volta:      CantoFragment
    name:       str = ""
    is_forbidden: bool = False

    def __post_init__(self):
        if not self.name:
            self.name = f"{self.invocation.value} {self.form.value} of {self.volta.value}"
        self.is_forbidden = (
            self.invocation.is_forbidden
            or self.form.is_forbidden
            or self.volta.is_forbidden
        )

    @property
    def cast_frames(self) -> int:
        base = BASE_CAST_FRAMES
        for frag in [self.invocation, self.form, self.volta]:
            if frag.rarity in (FragmentRarity.RARE, FragmentRarity.FORBIDDEN):
                base += CAST_FRAMES_DELTA
        return base

    @property
    def meter_cost(self) -> float:
        costs = {
            FragmentRarity.COMMON:    20.0,
            FragmentRarity.UNCOMMON:  30.0,
            FragmentRarity.RARE:      45.0,
            FragmentRarity.FORBIDDEN: 60.0,
        }
        return max(costs[f.rarity] for f in [self.invocation, self.form, self.volta])

    @property
    def corruption_gain(self) -> float:
        """How much skin-corruption a forbidden verse adds."""
        if not self.is_forbidden:
            return 0.0
        count = sum(1 for f in [self.invocation, self.form, self.volta] if f.is_forbidden)
        return count * 15.0

    @property
    def power(self) -> float:
        mult = {
            FragmentRarity.COMMON:    1.0,
            FragmentRarity.UNCOMMON:  1.4,
            FragmentRarity.RARE:      2.0,
            FragmentRarity.FORBIDDEN: 3.0,
        }
        base = 40.0
        for f in [self.invocation, self.form, self.volta]:
            base *= mult[f.rarity] ** 0.4
        return base

    def describe(self) -> str:
        lines = [
            f"✦ {self.name}",
            f"  {self.invocation.text_it}",
            f"  {self.form.text_it}",
            f"  {self.volta.text_it}",
            f"  ({self.invocation.text_en} / {self.form.text_en} / {self.volta.text_en})",
            f"  Power: {self.power:.0f}  |  Cast: {self.cast_frames/60:.1f}s  "
            f"|  Meter: {self.meter_cost:.0f}",
        ]
        if self.is_forbidden:
            lines.append("  ⚠ FORBIDDEN — corrupts the skin")
        return "\n".join(lines)


class VerseCaster:
    """
    Manages the active casting state for an entity (primarily Dante).
    Tracks cast progress, interruptions, and Caesura timing.
    """

    def __init__(self):
        self.active_verse:    Optional[Verse] = None
        self.cast_timer:      int  = 0
        self.cast_total:      int  = 0
        self.interrupted:     bool = False
        self.caesura_pending: bool = False   # true if hit arrived mid-cast

    def begin_cast(self, verse: Verse, meter: float) -> bool:
        """Returns False if Meter is insufficient or already casting."""
        if self.active_verse is not None:
            return False
        if meter < verse.meter_cost:
            return False
        self.active_verse = verse
        self.cast_timer   = 0
        self.cast_total   = verse.cast_frames
        self.interrupted  = False
        self.caesura_pending = False
        return True

    def interrupt(self, was_being_attacked: bool = False):
        """Called when Dante is hit mid-cast. If timed perfectly → Caesura."""
        if self.active_verse is None:
            return
        ratio = self.cast_timer / max(1, self.cast_total)
        # Perfect caesura window: hit lands in final 30% of cast
        self.caesura_pending = was_being_attacked and ratio >= 0.7
        self.interrupted      = True
        self.active_verse     = None
        self.cast_timer       = 0

    def update(self) -> Optional[Verse]:
        """
        Advance cast timer. Returns the completed Verse when finished,
        None otherwise.
        """
        if self.active_verse is None or self.interrupted:
            return None
        self.cast_timer += 1
        if self.cast_timer >= self.cast_total:
            verse              = self.active_verse
            self.active_verse  = None
            self.cast_timer    = 0
            return verse
        return None

    @property
    def cast_progress(self) -> float:
        if self.active_verse is None:
            return 0.0
        return self.cast_timer / max(1, self.cast_total)

    @property
    def is_casting(self) -> bool:
        return self.active_verse is not None and not self.interrupted


class VerseFX:
    """
    Visual/audio descriptor for a fired verse.
    Real rendering happens in the game layer; this provides the data.
    """
    ELEMENT_COLORS = {
        "Light":   (255, 250, 210),
        "Flame":   (220, 100,  20),
        "Ice":     (180, 215, 245),
        "Wind":    (200, 230, 200),
        "Blood":   (160,  20,  20),
        "Silence": ( 80,  60, 100),
    }

    @classmethod
    def color_for(cls, invocation: str) -> tuple:
        return cls.ELEMENT_COLORS.get(invocation, (200, 200, 200))

    @classmethod
    def glyph_for(cls, form: str) -> str:
        return {
            "Bolt":    "❧",
            "Ward":    "◎",
            "Blade":   "†",
            "Hymn":    "♩",
            "Lantern": "◉",
            "Chain":   "⊕",
            "Burst":   "✦",
            "Veil":    "≋",
        }.get(form, "✦")


class FragmentLibrary:
    """
    All Canto Fragments in the game, organised by slot.
    Fragments are discovered by exploring circles, completing quests,
    scraping tomb inscriptions, and listening to Virgil.
    """

    # Italian text is evocative rather than exact translation — atmospheric purpose.
    _INVOCATIONS: list[CantoFragment] = [
        CantoFragment("invocation", "Light",   "Nel mezzo del camin di luce vera",
                      "In the middle of the path of true light", FragmentRarity.COMMON),
        CantoFragment("invocation", "Flame",   "Per me si va nella città dolente",
                      "Through me the way into the grieving city", FragmentRarity.COMMON),
        CantoFragment("invocation", "Ice",     "Vexilla Regis prodeunt Inferni",
                      "The banners of the King of Hell advance", FragmentRarity.UNCOMMON),
        CantoFragment("invocation", "Wind",    "Così dal vento come fa la gru",
                      "So does the wind drive them like cranes", FragmentRarity.COMMON),
        CantoFragment("invocation", "Blood",   "Nessun maggior dolore che ricordarsi",
                      "There is no greater sorrow than to recall", FragmentRarity.UNCOMMON),
        CantoFragment("invocation", "Silence", "Tacendo, mi sembiava chieder pietade",
                      "Silent, it seemed to beg for pity", FragmentRarity.RARE),
        # Forbidden
        CantoFragment("invocation", "Blood",   "E io a lui: Pape Satàn, aleppe",
                      "And I to him: Pape Satan, aleppe", FragmentRarity.FORBIDDEN,
                      is_forbidden=True),
    ]

    _FORMS: list[CantoFragment] = [
        CantoFragment("form", "Bolt",    "Come saetta che da l'arco scocca",
                      "As an arrow loosed from the bow", FragmentRarity.COMMON),
        CantoFragment("form", "Ward",    "Circolar forma in guisa di corona",
                      "Circular form in the manner of a crown", FragmentRarity.COMMON),
        CantoFragment("form", "Blade",   "L'alta mia tragedia in un sol verso",
                      "My high tragedy in a single verse", FragmentRarity.UNCOMMON),
        CantoFragment("form", "Hymn",    "Cantava quella mente in sé sì chiusa",
                      "That mind sang, closed within itself", FragmentRarity.UNCOMMON),
        CantoFragment("form", "Lantern", "Luce intellectual piena d'amore",
                      "Intellectual light full of love", FragmentRarity.RARE),
        CantoFragment("form", "Chain",   "Lo fren de l'arte e la ragion s'intrica",
                      "The bridle of art and reason entangle", FragmentRarity.UNCOMMON),
        CantoFragment("form", "Burst",   "Sì che convien che 'l moto si dissolva",
                      "So that the motion must dissolve", FragmentRarity.RARE),
        CantoFragment("form", "Veil",    "Trasumanar significar per verba",
                      "Transcending the human cannot be worded", FragmentRarity.RARE),
        # Forbidden
        CantoFragment("form", "Blade",   "Rubando insieme e facendo a bue e oca",
                      "Stealing together, acting as ox and goose", FragmentRarity.FORBIDDEN,
                      is_forbidden=True),
    ]

    _VOLTAS: list[CantoFragment] = [
        CantoFragment("volta", "Echo",      "Che la dritta via era smarrita",
                      "For the straight way was lost", FragmentRarity.COMMON),
        CantoFragment("volta", "Lifesteal", "Piena di sonno a quel punto era la mente",
                      "My mind was full of sleep at that point", FragmentRarity.UNCOMMON),
        CantoFragment("volta", "Stagger",   "E caddi come corpo morto cade",
                      "And I fell as a dead body falls", FragmentRarity.COMMON),
        CantoFragment("volta", "Slow",      "Come 'l falcon ch'è stato assai su l'ale",
                      "As the falcon that has been long on the wing", FragmentRarity.UNCOMMON),
        CantoFragment("volta", "Reveal",    "Che vede le cose occulte",
                      "Who sees the hidden things", FragmentRarity.RARE),
        CantoFragment("volta", "Bind",      "Per me si va tra la perduta gente",
                      "Through me the way among the lost people", FragmentRarity.UNCOMMON),
        CantoFragment("volta", "Shatter",   "Fé sì gran vento, che mi fé tremar",
                      "Made so great a wind that it made me tremble", FragmentRarity.RARE),
        CantoFragment("volta", "Blight",    "Oscura e profonda era e nebulosa",
                      "Dark and deep and nebulous", FragmentRarity.UNCOMMON),
        CantoFragment("volta", "Surge",     "Come 'l gran mar de l'essere s'inarca",
                      "As the great sea of being arches itself", FragmentRarity.RARE),
        CantoFragment("volta", "Hollow",    "Taciti, soli, sanza compagnia",
                      "Silent, alone, without company", FragmentRarity.RARE),
        # Forbidden
        CantoFragment("volta", "Blight",    "Non ragioniam di lor, ma guarda e passa",
                      "Let us not speak of them; look and pass on", FragmentRarity.FORBIDDEN,
                      is_forbidden=True),
    ]

    @classmethod
    def starting_fragments(cls) -> list[CantoFragment]:
        """The fragments Dante carries from the prologue."""
        return [
            cls._INVOCATIONS[0],  # Light
            cls._INVOCATIONS[1],  # Flame
            cls._FORMS[0],        # Bolt
            cls._FORMS[1],        # Ward
            cls._VOLTAS[0],       # Echo
            cls._VOLTAS[2],       # Stagger
        ]

    @classmethod
    def fragments_for_circle(cls, circle_id: int) -> list[CantoFragment]:
        """Fragments discoverable in a given circle."""
        result = []
        idx = circle_id
        if idx < len(cls._INVOCATIONS):
            result.append(cls._INVOCATIONS[idx])
        if idx < len(cls._FORMS):
            result.append(cls._FORMS[idx])
        if idx < len(cls._VOLTAS):
            result.append(cls._VOLTAS[idx])
        return result

    @classmethod
    def all_standard(cls) -> list[CantoFragment]:
        return [f for f in cls._INVOCATIONS + cls._FORMS + cls._VOLTAS
                if not f.is_forbidden]

    @classmethod
    def all_forbidden(cls) -> list[CantoFragment]:
        return [f for f in cls._INVOCATIONS + cls._FORMS + cls._VOLTAS
                if f.is_forbidden]


class DanteVerseBook:
    """
    Manages Dante's collected fragments, composed verses, and active slot.
    Up to 4 verses can be hotkeyed at once (slot 0 is always active).
    """

    MAX_HOTKEYS = 4

    def __init__(self):
        self.fragments: list[CantoFragment] = FragmentLibrary.starting_fragments()
        self.composed:  list[Verse]         = []
        self.hotkeys:   list[Optional[Verse]] = [None] * self.MAX_HOTKEYS
        self.active_slot: int = 0
        self.corruption: float = 0.0   # 0–100; drives ending flags

    @property
    def active_verse(self) -> Optional[Verse]:
        return self.hotkeys[self.active_slot]

    def learn_fragment(self, fragment: CantoFragment) -> bool:
        if fragment not in self.fragments:
            self.fragments.append(fragment)
            return True
        return False

    def compose(self,
                inv: CantoFragment,
                form: CantoFragment,
                volta: CantoFragment,
                name: str = "") -> Optional[Verse]:
        """Compose and register a new verse; returns it on success."""
        if inv.slot != "invocation" or form.slot != "form" or volta.slot != "volta":
            return None
        verse = Verse(inv, form, volta, name)
        self.composed.append(verse)
        return verse

    def hotkey(self, slot: int, verse: Optional[Verse]):
        if 0 <= slot < self.MAX_HOTKEYS:
            self.hotkeys[slot] = verse

    def apply_corruption(self, amount: float):
        self.corruption = min(100.0, self.corruption + amount)

    @property
    def is_corrupted(self) -> bool:
        return self.corruption >= 50.0

    @property
    def corruption_tier(self) -> int:
        """0 = clean, 1 = touched, 2 = scarred, 3 = consumed"""
        if self.corruption < 25:  return 0
        if self.corruption < 50:  return 1
        if self.corruption < 80:  return 2
        return 3

    def fragments_by_slot(self, slot: str) -> list[CantoFragment]:
        return [f for f in self.fragments if f.slot == slot]

    def summary(self) -> str:
        lines = [
            f"Fragments collected: {len(self.fragments)}",
            f"Verses composed:     {len(self.composed)}",
            f"Corruption:          {self.corruption:.0f} / 100"
            f"  (tier {self.corruption_tier})",
        ]
        if self.active_verse:
            lines.append(f"Active verse: {self.active_verse.name}")
        return "\n".join(lines)
