# Altars and fountains

NetHack 5.0. Sources: `src/do.c` (`doaltarobj`), `src/pray.c`
(`dosacrifice`, `offer_corpse`, `eval_offering`, `sacrifice_value`,
`bestow_artifact`, `sacrifice_your_race`, `offer_different_alignment_altar`),
`src/fountain.c` (`drinkfountain`, `dipfountain`, `dowaterdemon`, `dryup`).

## Altars (`_`)

Look at an altar (`:` while standing on it, or farlook `;`) to see its
alignment: "There is an altar to Tyr (lawful) here."

### Telling blessed from cursed

Drop items on any altar while you can see (`d` or `D`). Each one tells
you its curse status (`doaltarobj`):

| Message | Item is |
|---|---|
| "There is an amber flash as ... hits the altar." | blessed |
| "There is a black flash as ... hits the altar." | cursed |
| "... lands on the altar." | uncursed |

Blind, you learn nothing. Dropping costs a turn like any drop; pick the
items up again with `,`. This works on altars of every alignment and
angers nobody.

### Sacrifice (`#offer`)

Only corpses count. A corpse is worth something only while fresh: at most
50 turns since the monster died (acid blob corpses at any age). An old
corpse gives "Nothing happens." The worth is the monster's difficulty + 1
(the `Difficulty` column in [../monsters/index.md](../monsters/index.md)),
less if partly eaten. Undead are worth +1 to non-chaotics.

On an altar of **your own** alignment, a fresh corpse:

- reduces your god's anger, if it is angry ("You have a feeling of
  inadequacy" means not enough yet);
- otherwise, if your alignment is negative, raises it ("You feel
  partially absolved.");
- otherwise, if your prayer timeout is above 0, lowers it by
  worth × 300 / 24 (× 500 / 24 for chaotics): "You have a hopeful
  feeling" (still above 0) or "You have a feeling of reconciliation"
  (now 0, so praying is safe; see [prayer.md](prayer.md));
- otherwise may give an artifact gift: only at XL 3 or more with Luck ≥ 0,
  chance 1 in (6 + 2 × gifts so far × artifacts in the game);
- otherwise raises Luck ("You glimpse a four-leaf clover at your feet."),
  by worth × 10 / 48, but never above the corpse's worth: low-value
  corpses cannot push Luck high (new in 5.0; [luck.md](luck.md)).

Do not offer:

- **your own race** (a human corpse for a human): non-chaotics lose 5
  alignment and 5 Luck, lose 1 Wisdom, and anger their god. Chaotics gain
  alignment, and on a chaotic altar a non-chaotic summons a demon;
- **a former pet**: -3 alignment and you permanently aggravate monsters;
- **a unicorn of the altar's alignment**: an insult, -1 Wisdom. A unicorn
  of another alignment on your own altar is +5 alignment.

On an altar of **another** alignment, a sacrifice tries to convert the
altar (`rn2(8 + XL) > 5`): success turns it to your god and +1 Luck;
failure is -1 Luck. If your god is angry, offering there instead converts
*you* to that alignment (-3 Luck, prayer timeout +300) the first time, and
is rejected after that (-5 alignment, -5 Luck). Temple altars with a
priest anger the priest.

### Praying on an altar

See [prayer.md](prayer.md): your own altar blesses water potions on it, a
cross-aligned one curses them.

## Fountains (`{`)

### Quaffing (`q` on a fountain, answer `y` to "Drink from the fountain?")

`drinkfountain` rolls d30. 1 to 9: "The cool draught refreshes you."
(a little nutrition). Otherwise one of:

| Roll | Effect |
|---|---|
| 19 | self-knowledge (enlightenment) |
| 20 | foul water: you vomit, lose nutrition |
| 21 | contaminated: lose Strength and HP unless poison resistant |
| 22 | water moccasins appear |
| 23 | a water demon appears (see below) |
| 24 | "This water's no good!": 11 to 30 nutrition lost, and each item has a 1 in 5 chance to be cursed |
| 25 | see invisible |
| 26 | monster detection |
| 27 | a gem (once per fountain), else a water nymph |
| 28 | a water nymph (steals an item) |
| 29 | bad breath: every monster on the level flees |
| 30 | water gushes out into pools around you |
| other | "This tepid water is tasteless." |

A rare "magic" fountain can instead raise attributes ("Wow!  This makes
you feel great!") once.

**The water demon** is a major demon (level 8, AC -4, 3 attacks) and
kills low-level characters. It grants a wish instead of fighting when
`rnd(100) > 80 + level difficulty`, so about (20 − depth)% of the time:
under 20% even on Dlvl 1. Quaffing for wishes is a gamble an early
character usually loses.

### Dipping (`#dip` an item into the fountain)

- **Excalibur**: a lawful character of XL 5 or more dipping a long sword,
  1 in 6 for Knights, 1 in 30 for others, if Excalibur does not exist
  yet, gets a blessed, rustproof, unrusted Excalibur and the fountain disappears.
  A non-lawful character instead gets a cursed sword (1 in 3 it also
  loses 1 enchantment) and the fountain disappears.
- Otherwise the item may get wet (scrolls blank, potions dilute) and
  d30 picks: 16 curse the item, 17 to 20 uncurse it, 21 water demon,
  22 water nymph, 23 water moccasins, 24 a gem, 25 water gushes out,
  28 lose some gold into the fountain, 29 coins appear, others a harmless
  message.

### Drying up

After a quaff or dip the fountain dries up 1 time in 3. In Minetown the
first time it would dry up the watch warns you instead ("The flow reduces
to a trickle." or a watchman's warning); after a warning, any use that dries it
up angers the watch (`angry_guards`).
