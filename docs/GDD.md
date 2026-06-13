# INFERNO: THE DESCENT OF DANTE
## Full Game Design Document

---

## 1. High Concept

A punishing, atmospheric action RPG in the lineage of Elden Ring and Dark Souls, set inside the classical medieval vision of Hell from Dante Alighieri's *Inferno*. The player is Dante himself — not a warrior by trade, but a poet whose words carry divine weight — descending through the nine Circles to reclaim the stolen soul of his murdered wife, Beatrice, from Satan.

**Design pillars:**

The world is vertical — every zone is literally *below* the last, and the player should always feel the weight of descent. Combat is deliberate, readable, and brutal, where every swing has commitment and every parry is a small act of faith. The narrative is told the FromSoftware way — through item descriptions, damned souls who speak in riddles, environmental tableaux of sinners frozen mid-punishment — but anchored by one human, legible thread: a man chasing his wife into the dark. Visual identity is Gustave Doré's engravings fused with Byzantine and Trecento religious art, rendered in a desaturated palette where the only warm light in Hell is the faint golden trace Beatrice's soul leaves behind.

---

## 2. The Opening Mission — "The Night of Ash" (Expanded)

A 40–60 minute scripted prologue that functions as tutorial, emotional anchor, and tone-setter.

**Beat 1 — Vespers (peace before the fall).** The game opens at golden hour in the fictional Tuscan hill village of San Lauro, 1321. Fully playable, no combat. Dante walks home from the chapel through olive groves; the player learns movement, camera, interaction. Villagers greet him by name. Beatrice waits on their doorstep — a short, warm dialogue scene establishes their bond in under three minutes. The player is taught the lock-on system by a child asking Dante to "watch" doves on the roofline. Every mechanic introduced here in peace will return in violence.

**Beat 2 — The Bells Ring Wrong.** Night falls in a hard cut. The chapel bells toll out of rhythm — backwards, sour. Smoke on the ridge. The village burns. Dante grabs his father's longsword from above the hearth (weapon pickup tutorial, weight and stamina explained through a brief practice swing on a training post in the courtyard — which then splinters as the first shadow-wraith bursts through the gate).

**Beat 3 — Defense of the Chapel.** Combat tutorial proper. Shadow-wraiths are slow, heavily telegraphed enemies that teach light/heavy attacks, dodge-roll i-frames, and stamina management. A wounded priest teaches the first Verse (healing incantation) before dying — introducing the magic system. The sequence ends at the chapel doors with a scripted, unwinnable duel against a tall, elegant figure in a plague-doctor cowl: **The Collector**, Satan's emissary. The player is meant to lose, but if they survive 90 seconds, they earn a hidden trophy and a unique dagger later in the game — rewarding souls-veterans from minute one.

**Beat 4 — The Taking.** Cutscene. The Collector does not kill Dante — he steps past him. Beatrice lies dying in the square (her murder happens offscreen; the player arrives seconds too late, which matters more). Her soul rises as a column of soft gold light — and then a colossal, three-fingered black hand erupts from beneath the piazza, closes around the light, and drags it down through the cracking flagstones. The Collector bows to Dante, almost apologetically: *"He has read your verses, poet. He would like a word."*

**Beat 5 — The Crypt and the Gate.** Dante descends through the village crypt — a tight, linear tutorialization of fall damage, ladders, ambushes, and item pickup. The crypt's ossuary walls gradually stop being masonry and start being *geology*: bones fused into living rock, then rock veined with screaming faces. The temperature of the lighting shifts from candle-orange to a sourceless grey. At the bottom: the Gate, a cyclopean arch of black stone. The inscription burns itself letter by letter into the lintel as Dante approaches — *LASCIATE OGNE SPERANZA, VOI CH'INTRATE* — and as the English translation fades in beneath it, the title card hits: **INFERNO**.

**Beat 6 — Virgil.** Beyond the gate, in the grey nothing of the Vestibule, a figure of pale marble light waits: Virgil, the Roman poet, sent by "one who watches from above." He becomes the player's guide — part Melina, part Solaire — appearing at bonfire-equivalents (**Waystones**: broken roadside shrines Dante consecrates with verse) to deliver lore, teach new mechanics, and translate Hell's logic. He also serves the meta-function of explaining why a living man can fight the dead: *"You carry your flesh into a realm of spirit, Florentine. Here, that makes you the abomination."*

---

## 3. The Nine Circles — Zone-by-Zone Design

Each Circle is an open zone of distinct biome, enemy ecology, and a **Warden** (demon lord boss) guarding the descent. The structure is a funnel: upper Circles are wide and explorable, lower Circles grow tighter, more vertical, more claustrophobic — the level design itself constricts as Hell does.

### Vestibule — The Plain of the Uncommitted
A grey ash-plain under a sky of circling wasps and banners that no wind moves. The Neutrals — souls who chose nothing in life — run in eternal stampedes the player can be trampled by (an environmental hazard, not an enemy). Teaches open-zone navigation, Waystones, and Virgil's guidance system. Mini-boss: **The Standard-Bearer**, a giant carrying a blank banner, who teaches posture-breaking.

### Circle I — Limbo, the Grey Forests
The most beautiful and saddest zone: silver birch forests in permanent overcast, a noble castle of pale light where virtuous pagans debate philosophy forever. Largely peaceful — a hub-like zone with NPC questlines (Homer offers verse fragments, Saladin teaches a sword art). The melancholy here is mechanical: no Waystone in Limbo ever fully restores Dante's health, because Limbo is the absence of hope, not its opposite. Warden: none — the way down is *given*, by Aristotle, if Dante answers three riddles (or found by exploration if he fails).

### Circle II — The Tempest of Lust
Storm-torn basalt cliffs inside a permanent hurricane of souls. The wind is a gameplay system: it pushes Dante during traversal and combat, alters projectile arcs, and can be read by watching debris. Paolo and Francesca appear as a two-soul NPC bound together, delivering the zone's questline. Warden: **Minos, the Coiled Judge** — a serpentine titan whose tail wraps the boss arena in rings; each phase, one more coil constricts the fightable space.

### Circle III — The Sleet of the Gluttons
A drowned city under eternal freezing rain and grey hail, streets flooded waist-deep with foul slurry that slows movement and muffles audio. Enemies erupt from beneath the surface. Light sources matter enormously here — verse-lanterns reveal submerged loot and lurking grabbers. Warden: **Cerberus, the Threefold Hunger** — a three-headed kennel-beast fought in a colosseum of gnawed bone; each head has its own health bar, behavior, and elemental bite, and killing heads in different orders changes the final phase.

### Circle IV — The Wheel of Avarice
A vast tilted plain of hoarded gold, fought over by two eternal armies — Hoarders and Wasters — rolling enormous boulder-weights against each other. The player can manipulate the battle lines: lure one army's wave into the other and fight the survivors. Gold here is literal poison; picking up the hoard-treasure applies a creeping "Gilded" debuff that slowly stones Dante's limbs unless tithed at shrines. Warden: **Plutus, the Choked Tongue** — a bloated wolf-priest who fights atop an avalanche of coins, babbling the famous nonsense line *"Pape Satàn, pape Satàn aleppe!"* as an actual sanity-draining aura.

### Circle V — The Styx Marshes of Wrath
A black marsh crossed by ferry (Phlegyas pilots a summonable raft — Hell's "Torrent," limited to this zone and unlockable for backtracking). The Wrathful fight each other on the surface and will aggro onto Dante mid-brawl; the Sullen lie beneath the water, visible only as bubbles of their gurgled hymn, and grab the careless. The zone climaxes at the walls of the City of Dis — a legacy-dungeon transition. Warden: **Phlegyas himself betrays Dante mid-crossing**: the boss fight takes place *on the moving raft*, a tight-arena duel where ring-outs mean instant grabs from the Sullen below.

### The City of Dis — Legacy Dungeon (Circles VI–VIII gateway)
The game's Stormveil/Leyndell: a burning iron metropolis of mosques and minarets glowing furnace-red, garrisoned by fallen angels in corroded gold armor — the first enemies with real swordsmanship, parries, and feints. Multi-layered verticality, shortcut elevators, rooftop routes, and the Furies as a recurring stalker-enemy trio that hunts the player through the streets until each is cornered and killed.

### Circle VI — The Necropolis of Heresy
Inside Dis: an endless field of open, burning sarcophagi. Heresiarchs sit upright in their flaming tombs and cast at range; their tombs can be kicked shut (a satisfying contextual finisher that mutes them permanently). Farinata's tomb is an NPC encounter debating fate and Florence. Warden: **The Epicurean Choir** — a gank-fight against three risen heresiarchs that tests everything the City taught.

### Circle VII — The Three Rings of Violence
The most mechanically varied Circle, split into three sub-biomes around a central descent:

- **The Phlegethon**, a river of boiling blood patrolled by centaur archers (Nessus can be bargained with for safe passage — or fought for his greatbow).
- **The Wood of the Suicides**, a lightless forest where every tree bleeds and screams when struck — and where attacking the wrong tree turns the harpies hostile; the zone's moral weight is that the "loot" here is people.
- **The Burning Sands**, an open desert under slow-falling flakes of fire, where shade and verse-shields are survival mechanics.

Warden: **The Minotaur of the Broken Cliff**, a colossal berserker fought on a collapsing scree slope that constantly reshapes the arena geometry.

### Circle VIII — Malebolge, the Ten Trenches
A descending spiral of ten concentric stone ditches linked by ruined bridges — structurally, ten themed mini-dungeons (flatterers, simonists buried head-down in flaming holes, sorcerers with backward-twisted heads, the demon squad of the Malebranche as a roaming miniboss gang, thieves who *steal equipped items* and transform into serpents, and so on). This is the endgame gauntlet, dense and mean, designed for builds to be tested. Warden: the bridge-keeper **Geryon, the Beast of Fraud** — a beautiful-faced wyvern with a scorpion tail, fought in two stages: a grounded duel, then a free-fall battle *on his back* as he plunges toward the Ninth Circle, the player climbing him Shadow-of-the-Colossus-style while he banks through the abyss.

### Circle IX — Cocytus, the Frozen Lake
Hell's floor: a lake of black ice under aurora-light, silent except for cracking ice and wind. Traitors are frozen in the surface at increasing depths — some can be spoken to, some beg, some lie. The four rings (Caïna, Antenora, Ptolomea, Judecca) are concentric difficulty bands with environmental cold that drains stamina regen, countered by verse-warmth. No regular Waystones in the final ring. At the absolute center, visible from a kilometer away and growing with every step: the three-faced giant frozen to the waist, wings beating a glacial wind. Beneath the ice directly in front of him, a soft golden glow.

### Final Boss — Lucifer, the Threefold Sorrow
A three-phase fight against Satan himself.

**Phase 1 — The Frozen Emperor:** Lucifer remains waist-locked in ice; the fight is against his three heads, two free hands, and six wings sweeping the arena, while the Collector duels Dante on the lake surface as an add.

**Phase 2 — The Shattering:** the player breaks the ice binding him (environmental objective under fire), because Beatrice's soul is frozen *in* it — and in freeing her, frees him. Lucifer rises to full height; the fight becomes a colossal-scale battle using geysers of ice as launch platforms.

**Phase 3 — The Weeping Face:** all bombast falls away. Lucifer kneels, dims, and fights in a slow, human-scaled, heartbroken duel as his central face weeps — the fallen angel who once was Heaven's brightest, asking Dante with each exchange why God let *him* come down here alive when Lucifer can never go back up. The phase is a dialogue delivered through combat, and the player's verse choices during it feed the ending.

---

## 4. The Verse System — Magic as Poetry

Dante does not cast spells; he *composes*. Magic is built from **Canto Fragments** — lines of terza rima recovered throughout Hell (looted from poets in Limbo, scraped from tomb inscriptions, gifted by souls whose stories Dante completes).

**Structure.** Every incantation is a tercet: three slots — **Invocation** (element/source: Light, Flame, Ice, Wind, Blood, Silence), **Form** (delivery: bolt, ward, blade-blessing, area hymn, lantern, chain), and **Volta** (the turn — a modifier that twists the effect: echo, lifesteal, stagger, slow, reveal, bind). The player composes verses at Waystones, mixing and matching fragments into custom incantations. Six invocations × eight forms × ten voltas yields hundreds of viable combinations without bloating the loot table.

**Casting feel.** Casting is spoken aloud — Dante recites the line in Italian (subtitled), and the verse materializes as burning gold or silver calligraphy in the air that *becomes* the effect: a ward is a circle of script orbiting him; a fire bolt is a sentence that ignites mid-flight. Longer, stronger verses take longer to speak — interruptible, high-commitment, exactly like souls-casting — but a perfectly timed cast as an enemy attack lands triggers a **Caesura**: a brief time-slow and free counter window, the casting equivalent of a parry.

**Meter as resource.** Instead of generic mana, Dante has **Meter** — a rhythm bar that fills from well-timed combat actions (hits on beat with his attack cadence, perfect dodges, parries) and drains from spam. Fighting *well* makes Dante more eloquent. This single system ties combat skill and magic economy together and gives the game its signature loop: swordplay feeds poetry, poetry feeds swordplay.

**Forbidden verses.** A parallel track of black-letter fragments torn from heretics and traitors — dramatically powerful, but each use inscribes a visible scar of black text onto Dante's skin and arms (cosmetic corruption that NPCs react to, and which weighs on the ending).

---

## 5. Combat Design & Impact Polish

**Core loop.** Stamina-based light/heavy attacks, directional dodges with i-frames, a parry tied to Dante's sword-and-verse stance, and a **Resolve** (posture) system on all enemies: deflects and aggression break Resolve and open a **Contrapasso Finisher** — a unique, sin-themed execution per enemy archetype (the glutton finisher force-feeds light down its throat; the wrathful enemy is turned mid-swing against itself). Finishers restore Meter, making them the rhythm engine of every fight.

**Hit-impact stack (specified precisely):**
- **Hitstop:** 40–70ms frame-freeze on light hits, 90–140ms on heavies and finishers, applied to *both* attacker and victim so blows feel mutually physical; zero hitstop on whiffs so misses feel empty by contrast.
- **Camera:** 1–2 px directional micro-shake on hit scaled to weapon mass, a subtle 0.5° camera punch *into* the swing direction on heavies, and a short FOV kick (–2°) on perfect parries.
- **Reactive flesh and armor:** locational damage decals — verse-burns glow on struck flesh, armor dents and sheds plates at Resolve thresholds, frozen enemies in Cocytus chip and spiderweb like ice sculpture.
- **Audio layering:** every impact is a three-layer sound — material contact (steel/flesh/ice/stone), a low sub-thump scaled to damage, and a faint choral "tail" on verse-infused hits, so blessed weapons literally *sing* on connect. Parries ring like a struck bell; perfect parries ring like a *cathedral* bell, pitch rising with consecutive deflects.
- **Blood and light:** the damned bleed shadow — black ichor with floating embers — while Dante, the only living thing in Hell, bleeds red. The contrast is an instant, wordless readability tool.
- **Enemy reaction hierarchy:** flinch → stagger → knockdown → launch — strictly tiered by poise vs weapon-mass, never random.

**Weapon families.** Longswords (the canonical Dante kit), poet's rapiers (Meter-hungry, parry-focused), pilgrim staves (verse-hybrid), greatblades of fallen angels (slow, Resolve-shattering), and relic off-hands (censers, reliquaries, Beatrice's locket) that replace shields with verse-utility. Every weapon has a unique **Refrain** — a signature art powered by full Meter.

---

## 6. Animation Direction

**Dante moves like a fencer-scholar, not a knight.** His idle is upright, weight slightly back, off-hand often holding a small book even mid-combat. Light attacks are precise Fiore dei Liberi-style cuts and thrusts (period-accurate Italian longsword treatises as motion reference); heavies commit his whole body with visible effort. Animation sets subtly upgrade with stat thresholds — a rare, almost subliminal progression reward.

**The 12-principles pass.** Heavy anticipation frames on every enemy attack (minimum 20 frames of readable wind-up on anything that one-shots), exaggerated follow-through that leaves enemies open exactly as long as their attack was dangerous, and squash-and-stretch reserved for demons only.

**Contextual and idle storytelling.** Dante crosses himself passing chapel ruins; shields his eyes the first time each new Circle's horror is revealed; his free hand drifts to the locket at his chest when Beatrice's gold light-trail appears. In Cocytus, his breath fogs and his idle changes to arms-crossed shivering — and the shivering stops when warmth-verses are active.

**Enemy animation language.** Each Circle's enemies move in the rhythm of their sin:
- Lustful: wind-dragged, never planted, attacking in swept arcs
- Gluttons: lunge with total commitment and long helpless recoveries
- Avaricious: fight one-handed around their hoarded burden (built-in weak side)
- Wrathful: animation-cancel aggressively, flail past the point of self-harm
- Traitors: stiff frost-locked joints that shatter free mid-combo as a second-phase tell

---

## 7. UI Design — The Illuminated Manuscript

The entire interface is diegetic to one conceit: **the player is reading the Divine Comedy as Dante lives it.**

**HUD.** Minimal and parchment-toned.
- Health: a horizontal line of red illuminated script that burns away letter by letter
- Stamina: a thinner silver line beneath
- Meter: a third line in gold that visibly *composes itself* — words appearing one by one as rhythm builds — and is consumed when verses are cast
- All three fade out entirely after 4 seconds of peace
- Enemy health bars are thin charcoal strokes
- Resolve is a wax seal beneath the bar that cracks in stages and shatters on break (cathedral-bell chime)

**Menus.** The pause/inventory screen is a physical illuminated codex Dante carries — pages turn with real paper physics and sound, items are rendered as marginalia illustrations with rubricated descriptions, the map is hand-inked by Dante himself and grows in detail as zones are explored. The verse-composition screen is a writing desk: fragments are movable scraps of parchment physically arranged into tercets, and completed verses are penned into the codex in real ink animation.

**Typography.** Two faces only: a humanist Trecento-style hand for body text and a dense rotunda blackletter reserved for Hell's own voice — boss names, the Gate inscription, forbidden verses, death screen. The death screen replaces "YOU DIED" with a single line in blackletter:

***"NEL MEZZO DEL CAMMIN…"***

**Signal discipline.** Damage numbers off by default. No minimap — navigation runs on Beatrice's golden light-trail (critical path), Virgil's directions, and landmark-driven level design. Tutorial popups are written as Virgil's marginal annotations.

---

## 8. Beatrice, the Golden Thread — and the Endings

Beatrice is never a damsel in a cage; she is the game's **lighting system and conscience**. Her captured soul leaks light — the golden trail that marks the critical path is *her*, actively reaching back for Dante. At fixed points she manifests fully for brief scenes. Crucially, she *sees* what Dante becomes on the way down — every forbidden verse, every soul betrayed for loot, every mercy — and her dialogue tracks it.

**Ending 1 — "The Morning Stars" (ascension).** Dante refuses Lucifer's final bargain, frees Beatrice without striking the weeping face, and carries her soul up through the long climb past Satan's body to the surface — the game's only sunrise. She ascends; he remains, alive, to write what he saw. Bittersweet canon ending: he doesn't get her back; he gets to *grieve with hope*. Unlocked by completing key mercy-questlines.

**Ending 2 — "The Tenth Circle" (the trap of love).** Dante uses forbidden verse to bind her soul to the world rather than lose her again. He gets exactly what he asked for: she remains — as a shade, in Hell, with him, forever. The final shot is the two of them in Limbo's grey forest, together and damned, her hand passing through his.

**Ending 3 — "The Poet Crowned" (usurpation).** Available only with maximal forbidden-verse corruption: Lucifer's last temptation is sincere — Hell needs a warden, and he is *tired*. Dante strikes the weeping face, the black scripture on his skin completes itself, and the closing image is a new figure frozen to the waist in Cocytus's ice — wings of burning text — while a freed, weeping Beatrice ascends alone.

**Ending 4 — secret, "La Vita Nuova."** Requires every Canto Fragment, all poet questlines, and sparing every named soul who begs: Dante's completed poem itself becomes the key — he *reads Hell its own story*, and the recitation unmakes the prologue. A brief, dreamlike coda in San Lauro at golden hour, bells ringing true, doorstep, her.

**Systemic hook.** The ending is never chosen from a menu. It is the sum of verse corruption, mercy/betrayal flags, and the player's verse responses during Lucifer's third phase — the game's last fight is also its final dialogue.

---

## 9. Progression, Structure & Scope

**Currency:** Ink — distilled testimony of the damned, spent at Waystones on stats.

**Stats (six):**
- Vigor — max HP
- Endurance — max Stamina, poise
- Strength — physical attack, Resolve damage
- Dexterity — attack speed, parry window
- Eloquence — Meter capacity, verse power, cast speed
- Faith — blessed-weapon bonuses, verse damage

**Death:** drops unbanked Ink as a torn page at the death site. Touch it to recover. Die again before recovering — it's gone.

**Healing:** Beatrice's Locket — 5 charges, refills at Waystones. The swig animation is Dante pressing it to his lips.

**Target scope:**
- 5–10 hour critical path, 15+ hours completionist
- 9 open zones + 1 legacy dungeon + Malebolge's ten-trench gauntlet
- 9 Warden/major bosses, ~10 extra minibosses
- 4 endings driven by systemic flags

---

## 10. Implemented Systems (Prototype)

| System | Status | Notes |
|--------|--------|-------|
| Combat engine (stamina, posture, hitstop) | Implemented | `src/systems/combat.py` |
| Verse system (fragments, tercets, casting) | Implemented | `src/systems/verse_system.py` |
| Progression (Ink, stats, locket, endings) | Implemented | `src/systems/progression.py` |
| Dante (player entity, all combat actions) | Implemented | `src/entities/dante.py` |
| Enemy AI (9 sin archetypes) | Implemented | `src/entities/enemy.py` |
| Boss framework (5 bosses implemented) | Implemented | `src/entities/boss.py` |
| Circle zones (all 11 defined) | Implemented | `src/world/circle.py` |
| Waystones + Virgil | Implemented | `src/world/waystone.py` |
| Illuminated HUD | Implemented | `src/ui/hud.py` |
| Codex (verse composer, lore) | Implemented | `src/ui/codex.py` |
| Death screen ("NEL MEZZO DEL CAMMIN…") | Implemented | `src/ui/hud.py` |
| Main menu + prologue beats | Implemented | `src/game.py` |
| Full pygame game loop | Implemented | `src/game.py` |
