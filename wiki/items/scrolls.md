# Scrolls: what reading each does

Read from `src/read.c` (`seffect_*`) and `src/pickup.c`, NetHack 5.0.
Prices: [scrolls-data.md](scrolls-data.md). Labels are shuffled each
game. You must be able to see to read a scroll (blind, you can only read
scrolls whose type you already know). Reading while confused changes
many scrolls; the "Confused" notes say how.

| Scroll | Effect |
|---|---|
| identify | identifies 1 item; 1 time in 5 (always when blessed) a random 0 to 4 items, where 0 means all (blessed with Luck above 0 turns a 1 into 2). Cursed or confused: identifies only itself |
| enchant weapon | wielded weapon +1; blessed `rnd(3 - spe/3)` (+1 to +3 at +0 to +2, +1 to +2 at +3 to +5, +1 at +6 to +8). If the weapon is already above +5, it evaporates 2 times in 3 ("violently glows ... and then evaporates", `src/wield.c` `chwepon`). Cursed: -1. Confused: makes the weapon erosion-proof (cursed: removes that) |
| enchant armor | a random worn piece of armour gains `rnd((4 - current)/2)` plus 1 each for elven armour, non-magical armour and a blessed scroll. Above +3 (elven +5) it may evaporate. Cursed: lowers it. Confused: rustproofs it. No armour: "Your skin glows then fades." |
| remove curse | uncursed: uncurses your worn and wielded items (and a loadstone); blessed: every item in your pack. Cursed: does nothing ("The scroll disintegrates."). Confused: randomly blesses or curses instead |
| teleportation | teleports you to a random spot on the level; a blessed scroll or teleport control lets you choose the spot ("Where do you want to be teleported?", a position prompt), unless stunned. Confused or cursed: level teleport. Does not work on no-teleport levels (Sokoban) |
| gold detection | shows gold on the level. Confused or cursed: shows traps instead, a useful trap finder |
| food detection | shows food on the level |
| magic mapping | maps the level (blessed also reveals secret doors). Confused or cursed: fails and confuses you |
| light | lights the area (cursed darkens it). Confused: creates yellow lights (cursed: black lights) around you |
| fire | explodes around you: you take small fire damage unless resistant; burns away slime. Confused: only singes you |
| earth | drops boulders on and around you (blessed: around only; cursed: only on you). A helmet helps. Costs Luck in Sokoban |
| create monster | creates one monster next to you (1 time in 73 a few more); confused or cursed: 13 or more (confused: acid blobs) |
| scare monster | reading it makes nearby monsters flee; confused or cursed wakes them. Lying on the floor it scares monsters from your square ([../mechanics/elbereth.md](../mechanics/elbereth.md)). Picking it up: a blessed one becomes uncursed, a fresh uncursed one is marked, and picking up a marked or cursed one turns it to dust. Drop it, never pick it up twice |
| taming | tames adjacent monsters that fail to resist (confused: within 5 squares). Shopkeepers and priests become peaceful |
| confuse monster | your hands glow; your next melee hit confuses the monster. Cursed (or not human): you become confused. Confused: cursed effect or cures your confusion |
| destroy armor | destroys one worn piece of armour (outermost first). Cursed with cursed armour: the armour loses 1 point and you are stunned. Confused: a piece of armour loses its erosion-proofing (confused and cursed: gains it) |
| charging | recharges a wand, tool or ring you pick (blessed more). Confused: restores your energy instead (cursed: drains it) |
| genocide | uncursed: wipes out one species you name; blessed: a whole class (one letter); cursed: creates several of the named monster around you ("reverse genocide"). Naming your own race kills you |
| amnesia | you forget the map of this level and other levels and (unless blessed) your spells |
| punishment | a heavy iron ball is chained to you. Blessed or confused: "You feel guilty." and nothing happens |
| stinking cloud | you choose a place for a poison gas cloud |
| blank paper | nothing; can be written on with a magic marker |
| mail | a message (not used in normal games) |
