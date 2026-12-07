# Combat: hitting, being hit, speed

Read from `src/uhitm.c` (`find_roll_to_hit`), `src/weapon.c` (`abon`,
`dbon`, `hitval`, `dmgval`, `weapon_hit_bonus`), `src/mhitu.c`
(`mattacku`, `hitmu`), `src/allmain.c` (`u_calc_moveamt`) and `src/mon.c`
(`mcalcmove`), NetHack 5.0. Weapon dice are in
[../items/weapons-data.md](../items/weapons-data.md); monster AC, speed and
attacks in [../monsters/index.md](../monsters/index.md).

## Your melee to-hit

You hit when `to_hit > rnd(20)`, where

```
to_hit = 1 + abon + target's AC + your experience level
         + Luck bonus + ring/other to-hit bonuses
         + weapon enchantment + weapon's own to-hit bonus
         + skill bonus
         + 2 if the target is stunned, fleeing or asleep (each)
         + 4 if the target cannot move
         - encumbrance penalty (2 x level - 1: Burdened -1, Stressed -3 ...)
         - 3 if you are stuck in a trap
```

- `abon` (Strength and Dexterity): Str below 6 gives -2, 6-7 -1, 8-16 0,
  17 to 18/49 +1, 18/50 to 18/99 +2, 18/100 and up +3; plus 1 more below
  experience level 3. Dex below 4 -3, 4-5 -2, 6-7 -1, 8-13 0, 14 and up
  +1 per point above 14.
- Luck bonus: `sgn(Luck) * ((|Luck| + 2) / 3)`, so Luck 1 gives +1 and Luck
  -1 gives -1.
- A higher (worse) target AC makes it easier to hit: a newt (AC 8) is
  much easier to hit than a soldier ant (AC 3).
- Weapon skill: restricted or unskilled -4, basic 0, skilled +2, expert
  +3 (`weapon_hit_bonus`). Bare hands and martial arts use their own
  table.
- Special to-hit bonuses (`hitval`): +2 for a blessed weapon against
  undead and demons; +2 for spears against `X`, `D`, `J`, `N`, `H`; +2 or
  +4 for a trident against swimmers; +2 for a pick against xorns and earth
  elementals.
- A Monk wearing body armour loses a large to-hit bonus; unarmoured and
  without weapon or shield a Monk gets `XL/3 + 2`.

## Your melee damage

`damage = weapon die (small or large target) + special extras + enchantment
+ dbon + skill damage bonus`, at least 1 when the weapon has a die.

- Large monsters are those of size large or bigger ("Size" in the monster
  pages). The extras for large and small are listed in `dmgval`, for
  example two-handed sword +2d6 vs large, flail +1 vs small and +1d4 vs
  large, broadsword +1d4 vs small and +1 vs large.
- More extras: +1d4 for a blessed weapon against undead and demons, +1d4
  for an axe against wooden monsters, +1d20 for silver against monsters
  that hate silver (`hates_silver`: werecreatures, vampires, demons,
  shades, and imps other than tengu).
- Weapons of leather or softer do no damage to thick-skinned monsters.
- `dbon` (Strength): below 6 -1, 6-15 0, 16-17 +1, 18 +2, 18/01-18/75 +3,
  18/76-18/90 +4, 18/91-18/99 +5, 18/100 +6.
- Skill damage bonus: restricted or unskilled -2, basic 0, skilled +1,
  expert +2.

## Weapon skills

- Each skill has a training count; using the weapon successfully raises
  it. You can advance from skill level `L` (unskilled 1, basic 2, skilled
  3...) once the count reaches `20 * L * L` (`practice_needed_to_advance`,
  `include/skills.h`) and you have free skill slots. The game says "You
  feel more confident in your weapon skills." Then use `#enhance` (a menu)
  to advance. Each role's maximum per skill is on its role page.

## Monsters hitting you

For each melee attack the monster hits when
`10 + AC_VALUE(your AC) + monster level > rnd(20 + i)`, where `i` is the
attack's position in its list (0 for the first), so later attacks of one
monster are a little less likely to hit (`mattacku`).

- `AC_VALUE`: your AC when it is 0 or more; when it is negative, a random
  number from -1 to your AC. So AC below 0 helps less per point than AC
  above 0 when it comes to being hit.
- +4 to the monster's roll while you are helpless (paralysed, fainted,
  asleep). -2 if you are invisible and it cannot see invisible, -2 if it
  is trapped.
- When you have negative AC and the monster's attack does damage, the
  damage is reduced by `rnd(-AC)`, to no less than 1.

Example: a jackal (level 0) against an AC 6 Valkyrie hits when
`16 > rnd(20)`, 75% of the time. At AC 0 it hits 50% of the time.

## Speed and turns

- Normal speed is 12. The hero's base speed is 12 for every race. Each turn
  you get your speed in movement points; an action costs 12.
- Intrinsic speed (`Fast`: some roles gain it at some level, see the role
  pages; eating a quantum mechanic toggles it) gives an extra action on 1 turn
  in 3; "very fast" (speed boots, potion of speed, the spell) on 2 turns
  in 3.
- Encumbrance cuts movement: Burdened by 1/4, Stressed by 1/2, Strained by
  3/4, Overtaxed by 7/8. See [encumbrance.md](encumbrance.md).
- A monster's speed is its "speed" in the monster pages. Each turn it gets
  that many points, randomly rounded to a multiple of 12 (`mcalcmove`): a
  speed-15 monster acts once on 3 turns in 4 and twice on 1 in 4; a
  speed-3 monster acts on 1 turn in 4. A monster faster than 12 can catch
  you; one at 12 keeps pace and you cannot open a gap by fleeing.
- `took_time` in the SDK tells you whether your action used game time;
  a Fast hero sometimes acts without the turn counter moving.

## Fighting from range

Throwing (`t`) and firing (`f`, from the quiver) use the to-hit formula
with launcher and ammo adjustments (`src/dothrow.c` `thitmonst`).
Daggers thrown by a skilled thrower are the classic early ranged attack;
arrows need a bow wielded to do full damage.

## Getting HP back

Once per game turn (`moveloop`, `regen_hp` in `src/allmain.c`), when HP is
below maximum, you heal 1 HP with chance (XL + Constitution) in 100. An
XL 1 character with Con 16 heals about 1 HP every 6 turns; XL 10 with
Con 18 about 1 every 3½. The rate does not depend on your maximum HP.

- Regeneration (the ring, or intrinsic) adds 1 HP every turn, and works
  even when you are Stressed and moving.
- Stressed or worse and you moved this turn: no healing at all
  ([encumbrance.md](encumbrance.md)).
- Searching (`20s`) or waiting heals at exactly the same rate as walking,
  so resting in a safe spot is just a way to let turns pass. Each turn
  also counts toward hunger ([hunger-and-eating.md](hunger-and-eating.md)).
- Potions of healing and prayer at low HP are the fast fixes
  ([../items/potions.md](../items/potions.md), [prayer.md](prayer.md)).
