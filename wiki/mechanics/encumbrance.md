# Carrying capacity and encumbrance

Read from `src/hack.c` (`weight_cap`, `inv_weight`, `calc_capacity`),
`src/attrib.c` (`acurrstr`), `include/weight.h` and `src/allmain.c`
(NetHack 5.0). Item weights are in the `items/*-data.md` pages.

## Capacity

```
capacity = 25 * (Str + Con) + 50, at most 1000
```

- Str here is converted to 3..25: up to 18 as is, 18/01-18/31 count as 19,
  18/32-18/81 as 20, 18/82-18/100 as 21.
- Each wounded leg takes 100 off (unless you fly). Levitating raises it to
  1000.
- Gold weighs 1 per 100 coins (rounded).

Example: a Valkyrie with Str 18/50 (counts 20) and Con 18 can carry
`25 * 38 + 50 = 1000` before being Burdened.

## Encumbrance levels

Let `over = total weight - capacity`. If `over <= 0` you are unencumbered;
otherwise the level is `over * 2 / capacity + 1`, at most 5:

| Level | Status | Carrying more than capacity by | Movement lost |
|---|---|---|---|
| 1 | `Burdened` | up to half | 1/4 |
| 2 | `Stressed` | half to all | 1/2 |
| 3 | `Strained` | 1 to 1.5 times | 3/4 |
| 4 | `Overtaxed` | 1.5 to 2 times | 7/8 |
| 5 | `Overloaded` | more | cannot move |

Other effects:

- Going up stairs or a ladder is refused when Stressed or worse ("Your load is too heavy
  to climb the stairs.", `src/do.c` `doup`). Going down is allowed.
- Stressed or worse: extra hunger (about 1 nutrition every other turn,
  `src/eat.c` `gethungry`); you do not regenerate HP on turns you moved
  (`src/allmain.c` `regen_hp`); melee to-hit drops (see
  [combat.md](combat.md)).
- Strained or worse: moving costs HP now and then (every 30 turns, every 10
  when Overtaxed, `overexert_hp`), and melee does too on 2 turns in 3
  (`overexertion`); at low HP "You pass out from exertion!".
- Overtaxed or worse: many actions are refused ("You can't do that while
  carrying so much stuff.", `check_capacity`).
- Collapsing under the load with drained Strength is major trouble for
  prayer ([prayer.md](prayer.md)).
