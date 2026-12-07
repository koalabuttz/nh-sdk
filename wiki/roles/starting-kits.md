# Starting inventory, pet and skills for every role

Read from `src/u_init.c` (the role tables and `u_init_role`, `ini_inv`),
`src/mkobj.c` (`mksobj`), `src/weapon.c` (`skill_init`) and `src/dog.c`
(`pet_type`), NetHack 5.0. Numbers for HP, energy, alignment record,
intrinsics by level and skill limits are in [data.md](data.md).

How to read a kit:

- Starting items are never cursed. Their enchantment and BUC are known.
- `+N` is the enchantment. "N to M" is a random quantity.
- Food, potions, scrolls and other non-weapon items listed with a count
  are made one at a time, and each food item made can come as two
  (1 time in 6, `mksobj`), so food counts can be higher than listed.
- "Random" items are drawn from their class, but never too-powerful ones
  (`ini_inv_mkobj_filter`).
- Race substitutions: elves get elven versions of daggers, spears, short
  swords, bows, arrows, helmets, the Ranger's cloak (elven cloak) and
  lembas instead of cram; orcs get orcish versions and tripe instead of
  cram or lembas; dwarves get dwarvish spears, short swords and iron
  helms; gnome Rangers get a crossbow and bolts (`inv_subs`).
- Every weapon you start with is already at Basic skill; others start
  Unskilled (`skill_init`).
- The pet is a kitten or little dog at random, except: Cavemen and
  Samurai get a little dog, Wizards a kitten, Knights a pony.

| Role | Kit | Random extras |
|---|---|---|
| Archeologist | +2 bullwhip; +0 leather jacket; +0 fedora; 3 food rations; pick-axe; tinning kit; touchstone; sack | 1 in 10 tin opener, else 1 in 4 oil lamp, else 1 in 5 magic marker |
| Barbarian | half the time +0 two-handed sword and +0 axe, otherwise +0 battle-axe and +0 short sword; +0 ring mail; 1 food ration | 1 in 6 oil lamp |
| Caveman | +1 club; +2 sling; 10 to 20 flint stones; 3 rocks; +0 leather armor | none |
| Healer | +0 scalpel; +1 leather gloves; stethoscope; 4 potions of healing; 4 potions of extra healing; wand of sleep; blessed spellbooks of healing, extra healing and stone to flesh; 5 apples; 1001 to 2000 gold | 1 in 25 oil lamp |
| Knight | +1 long sword; +1 lance; +1 ring mail; +0 helmet; +0 small shield; +0 leather gloves; 10 apples; 10 carrots | none |
| Monk | +2 leather gloves; +1 robe; a random scroll; 3 potions of healing; 3 food rations; 5 apples; 5 oranges; 3 fortune cookies; one spellbook (healing, protection or confuse monster) | 1 in 4 magic marker, else 1 in 10 oil lamp |
| Priest | blessed +1 mace; +0 robe; +0 small shield; 4 potions of holy water; clove of garlic; sprig of wolfsbane; 2 random spellbooks | 1 in 5 magic marker, else 1 in 10 oil lamp |
| Ranger | +1 dagger; +1 bow; 50 to 59 +2 arrows; 30 to 39 +0 arrows; +2 cloak of displacement; 4 cram rations | none |
| Rogue | +0 short sword; 6 to 15 +0 daggers; +1 leather armor; potion of sickness; lock pick; sack | 1 in 5 blindfold |
| Samurai | +0 katana; +0 short sword (wakizashi); +0 yumi; 26 to 45 +0 ya; +0 splint mail | 1 in 5 blindfold |
| Tourist | 21 to 40 +2 darts; 10 random food items; 2 potions of extra healing; 4 scrolls of magic mapping; +0 Hawaiian shirt; expensive camera; credit card; 1 to 1000 gold | 1 in 25 tin opener, else 1 in 25 leash, else 1 in 25 towel, else 1 in 20 magic marker |
| Valkyrie | +1 spear; +0 dagger; +3 small shield; 1 food ration | 1 in 6 oil lamp |
| Wizard | blessed +1 quarterstaff; cloak of magic resistance; a random wand; 2 random rings; 3 random potions; 3 random scrolls; blessed spellbook of force bolt; a random spellbook; magic marker | 1 in 5 blindfold |

Notes that matter early:

- Food: a Valkyrie or Barbarian has one food ration (800 nutrition, two
  1 time in 6), enough for roughly 1,700 turns with the starting 900.
  Plan to eat corpses ([../mechanics/hunger-and-eating.md](../mechanics/hunger-and-eating.md)).
  Cavemen and Priests start with no real food.
- Knights can jump from the start (`#jump`); they lose alignment for some
  unchivalrous acts (attacking fleeing monsters, eating while Satiated).
- Healers start with low HP and a lot of gold; their wand of sleep is
  their best defence.
- A Priest sees whether every item is blessed, uncursed or cursed.
- A Samurai is lawful and loses alignment for attacking peacefuls.
- Wizards start with force bolt (2d12 damage, 5 energy, `src/zap.c`) and a cloak of magic
  resistance.
