# Wands: zapping, and engrave-testing unknown wands

Read from `src/zap.c` (`weffects`, `bhitm`, `zapnodir`, `zhitu`),
`src/engrave.c` (`doengrave_sfx_item_WAN`), NetHack 5.0. Prices:
[wands-data.md](wands-data.md). Appearances are shuffled each game.

## Zapping

`z`, pick the wand, then a direction for directional wands. Each zap uses
a charge; at 0 charges each try has a 1 in 121 chance to "wrest" one last
zap (`zappable`, `WAND_WREST_CHANCE`); a failed try ("Nothing happens.") still uses your turn. A cursed wand
explodes in your hand 1 time in 100 when zapped (`dozap`, `backfire`,
`WAND_BACKFIRE_CHANCE`). `(n)` in the inventory name shows charges once known.

| Kind | Wands |
|---|---|
| no direction | light, secret door detection, enlightenment, create monster, wishing, stasis |
| beam (stops at the first target, does not bounce) | striking, make invisible, slow monster, speed monster, undead turning, polymorph, cancellation, teleportation, opening, locking, probing, digging, nothing |
| ray (bounces off walls, can hit you on the rebound) | magic missile, fire, cold, sleep, death, lightning |

- Rays from wands do 6d6 (magic missile 2d6) to each target in the line
  (`weffects`, `buzz`); sleep puts targets to sleep, death kills (not
  undead or demons; reflection or magic resistance protects you). Never
  zap a ray toward a nearby wall in line with yourself.
- Striking: 2d12 force damage when it hits (`rnd(20) < 10 + target AC`),
  none against magic resistance ("Boing!").
- Digging: down (`>`) digs a hole through the floor to the level below
  (not on the bottom level or in Sokoban); sideways it digs a corridor.
  An escape from almost anything.
- Sleep: the best early defensive wand (Healers start with one).
- Create monster: makes a monster (1 in 23 several). Wishing: asks for an
  object by name (fails if Luck is very low). Stasis (new in 5.0): for 10
  to 30 turns, shows nothing (`zapnodir`).

## Engrave-testing

Engraving with an unknown wand (`E`, then the wand) identifies or narrows
it without using its effect on anything, and uses one charge. Write
anything (a single letter is fine); with no existing engraving some
messages need one to be there, so engrave once with fingers first.

| Message | Wand |
|---|---|
| "This ... is a wand of digging!" ("Gravel flies up from the floor.") | digging (auto-identified) |
| "This ... is a wand of fire!" ("Flames fly from the wand.") | fire (auto-identified) |
| "This ... is a wand of lightning!" ("Lightning arcs from the wand.", and you are blinded) | lightning (auto-identified) |
| "The bugs on the floor stop moving!" | sleep or death |
| "The bugs on the floor slow down!" | slow monster |
| "The bugs on the floor speed up!" | speed monster |
| "The floor is riddled by bullet holes!" | magic missile |
| "A few ice cubes drop from the wand." | cold |
| "The wand unsuccessfully fights your attempt to write!" | striking |
| "The engraving on the floor vanishes!" (needs an existing engraving) | cancellation, make invisible or teleportation |
| the existing engraving changes to random text | polymorph |
| the room lights up, a monster appears, the enlightenment window, a wish, hidden things found, or the stasis effect | light, create monster, enlightenment, wishing, secret door detection, stasis: every no-direction wand is zapped for real (`zapnodir`) |
| no message, you write in the dust | opening, locking, probing, undead turning, nothing |

After an engrave test, the game asks what you want to write; answer with
`x` or anything short. Name the wand type with `#name` (or `C`all) so you
remember it.
