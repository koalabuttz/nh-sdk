# Monsters: how to read the pages

NetHack 5.0. The pages here are generated from the game's own monster
table (`include/monsters.h`) by `tools/wiki/gen_tables.py`; nothing is
copied from elsewhere. [index.md](index.md) has one line per monster; each
`class-*.md` page has the full entry for every monster drawn with one
letter.

## The numbers

- **Symbol**: the letter and colour on the map. The same letter covers a
  whole class, so `d` is a jackal or a hell hound: farlook (`;`) to tell.
  `@` is humans and elves, including shopkeepers, priests and the watch.
- **Level**: the base level. A generated monster's level is adjusted up or
  down a little by depth and your level (`adj_lev`), so treat it as a guide.
- **Speed**: 12 is an unhasted player. A speed 18 monster (soldier ant,
  killer bee) gets three moves for your two; speed 24 two for one. You
  cannot outrun anything faster than 12 unless you are Fast
  ([../mechanics/combat.md](../mechanics/combat.md)).
- **AC**: lower is harder to hit. **Magic resistance**: the percent chance
  to resist some wands and spells.
- **Difficulty**: what monster generation uses
  ([../mechanics/monster-generation.md](../mechanics/monster-generation.md))
  and what a sacrifice is worth (difficulty + 1).
- **Attacks**: how, dice, and what it does. `weapon 1d8` hits for 1d8,
  plus the wielded weapon's own damage when it has one. `0d0`
  means no hit point damage: the effect is the danger (stealing,
  sticking, petrifying). `passive (when you hit it)` fires back when you
  hit it in melee; with no dice count in the table it rolls
  `(level+1)` dice.
- **Frequency**: 0 is never randomly generated, 5 very common. **Small
  groups** / **large groups**: comes with friends.
- **Eating the corpse can give**: intrinsics a corpse may convey; see
  [../mechanics/hunger-and-eating.md](../mechanics/hunger-and-eating.md)
  for the chances and for corpses that kill.

## What kills early characters

All checked against the tables and the source named in the linked pages.

| Monster | Why | What to do |
|---|---|---|
| floating eye (`e`, blue) | hitting it can paralyse you for ~100 turns | never melee it; throw things, or leave it. See [../mechanics/status-effects.md](../mechanics/status-effects.md) |
| cockatrice, chickatrice (`c`) | its touch and hissing petrify; touching or eating its corpse barehanded petrifies | fight with a weapon and gloves on; eat a lizard corpse or acidic corpse, or pray, when "You are slowing down" |
| soldier ant (`a`, blue), killer bees | speed 18, two attacks, poison | do not run; fight in a corridor, Elbereth ([../mechanics/elbereth.md](../mechanics/elbereth.md)) |
| dwarf (`h`, red), Gnomish Mines | 1d8 plus its weapon: a dwarvish mattock adds d12, so up to 20 a hit | treat as deadly at XL 1–3; see [../dungeon/gnomish-mines.md](../dungeon/gnomish-mines.md) |
| werejackal, wererat, werewolf (`@` and `d`/`r`) | the animal form's bite gives lycanthropy | pray, eat a sprig of wolfsbane or holy water ([../mechanics/status-effects.md](../mechanics/status-effects.md)) |
| nymphs (`n`), leprechaun (`l`) | steal an item (or gold) and teleport away | kill from range or avoid; nymphs can take your weapon or armour |
| gas spore (`e`, grey) | explodes for 4d6 when killed, looks like a floating eye | kill it from range, never next to you |
| yellow light (`y`) | explodes and blinds for a long time | kill from range or move away |
| green mold, brown mold, yellow mold, blue jelly, acid blob | passive acid, cold or stun when you hit them; they never move | walk around them |
| giant eel (`;`) | wraps and drowns you from water | stay away from water edges |
| giant beetle (3d6 bite), small mimic (3d4 claw) | hit hard for their depth; mimics pose as objects, often in shops | farlook before touching odd objects in shops; fight beetles at full HP |

Peaceful monsters (farlook says "peaceful") should be left alone: killing
one costs alignment and Luck, and the game asks "Really attack?" first.
