# Prayer

Read from `src/pray.c` (NetHack 5.0), with the starting timeout from
`src/u_init.c`. How to send `#pray` from a script is in
`learnings/prayer.md`.

## The prayer timeout

- Every character starts with a prayer timeout of 300 (`u_init.c`). It
  drops by 1 every turn (`src/allmain.c`); in 5.0 Luck does not change how
  fast it drops.
- `#overview`, `^X` and other in-game displays do not show it. Count turns
  yourself.

## Will the god listen? (`can_pray`)

The game first finds your worst trouble (`in_trouble`, lists below), then:

| Your worst trouble | The god listens if the timeout is |
|---|---|
| major | 200 or less |
| minor | 100 or less |
| none | 0 |

Even with the timeout low enough, the prayer fails if Luck is negative, if
your god is angry with you (from an earlier failed prayer and some other
sins), or if your alignment record is negative.

So a new character can pray for major trouble from about turn 100, and
for minor trouble from about turn 200.

## Major trouble, worst first

1. Turning to stone
2. Turning into slime
3. Being strangled
4. Stuck in lava
5. Sick (food poisoning or illness)
6. Weak or Fainting from hunger (`Weak` or worse on the status line)
7. In a dangerous gas cloud
8. Low hit points: HP at 5 or less, or HP at most 1/5 of max HP for
   experience levels 1 to 5 (1/6 for XL 6 to 13, 1/7 for 14 to 21, 1/8
   for 22 to 29, 1/9 from 30). For this test max HP is capped at 15 x XL
   (`critically_low_hp`).
9. Lycanthropy
10. Collapsing under your load with Strength drained by more than 3
11. Stuck inside a wall
12. Cursed levitation you cannot remove
13. A cursed two-handed or welded weapon leaving you no free hand, in
    some cases
14. A cursed blindfold

## Minor trouble, worst first

Punished (ball and chain), cursed fumbling gloves or boots, a cursed item
worn or wielded (or a cursed loadstone), a cursed saddle, temporary
blindness or deafness, a lowered attribute, wounded legs, `Hungry`,
stunned, confused, hallucinating.

`Hungry` is minor; `Weak` is major. Praying while only Hungry needs the
timeout at 100 or less, and see "satisfied" below for why it may do
nothing.

## While you pray

- Praying takes 3 turns. If the god will listen (and you are not in
  Gehennom) you are "surrounded by a shimmering light" and cannot be hurt
  during those turns.

## What the god does (`pleased`)

The first message rates your alignment record: "You feel that Tyr is
well-pleased." (record 14 or more), "pleased" (4 to 13), "satisfied"
(below 4).

- Record 4 or more: off an altar the god fixes at least your worst major
  trouble; with Luck above 0 it may fix more, including minor trouble.
- Record below 4 ("satisfied"): the god fixes your worst trouble only if
  it is major, and only if your record is above 0, or on a Luck-adjusted
  coin flip at 0. Minor trouble is never fixed. Valkyries, cave dwellers,
  clerics, tourists and wizards start at 0 (see the role pages), so their
  first prayer is a coin flip unless they have killed hostile monsters
  first.
- If you prayed with no trouble and your record is 14 or more, the god may
  do you a favour (bless or fix your weapon, golden glow that restores
  lost levels or raises max HP, uncurse items, and so on).

What the fixes do: low HP is restored to full and max HP may rise by up to
5 (when it is below 5 x XL + 11). Weak or Hungry resets nutrition to 900.
Sickness, stoning, sliming, strangulation and lycanthropy are cured.

After any successful prayer the timeout is set to `rnz(350)`. `rnz` has a
long tail: it is usually a few hundred turns but can be over 1,000, so a
second prayer soon after is a gamble.

## Praying too soon or when the god is unhappy

- Too soon (timeout above the limit for your trouble): the timeout goes up
  by `rnz(250)`, Luck drops by 3, your god's anger rises by 1, and the god
  punishes you (`angrygods`).
- Negative Luck, an angry god, or a negative alignment record: the god
  punishes you.
- The punishment scales with anger and bad Luck. The mildest is "You feel
  that Tyr is displeased." (nothing else happens). Worse ones: lose a
  level and 1 Wisdom ("Thou must relearn thy lessons!"), curse items in
  your pack ("A black glow surrounds you."), a ball and chain, a hostile
  minion ("Then die, mortal!"), or lightning and disintegration. After a
  punishment the timeout is at least `rnz(300)`.
- Because Luck drops by 3 and anger rises, one prayer too soon makes the
  next prayer fail too, even when the timeout has run down, until Luck
  recovers (it drifts back toward 0 over time; see [luck.md](luck.md)).

## In Gehennom

Prayer never helps there: "Since you are in Gehennom, Tyr can't help
you."

## On altars

Praying on an altar of your own alignment also blesses water potions
there; on a cross-aligned altar it curses them and the prayer counts as
too soon. Sacrifice and altar identification are in
[altars-fountains-sinks.md](altars-fountains-sinks.md).
