# Elbereth and scaring monsters

Read from `src/monmove.c` (`onscary`, `distfleeck`, `dochug`),
`src/engrave.c` and `src/mon.c` (`setmangry`), NetHack 5.0.

## What it does

A monster next to you that "sees" a scary thing on your square becomes
afraid: it flees for `rnd(10)` turns (6 times in 7) or `rnd(100)` turns,
and while afraid it does not make its melee attacks
(`distfleeck`, `dochug`). Scary things are:

- the engraving `Elbereth` on your square, exactly that word and nothing
  else (case does not matter; "Elberethx" or "Elbereth Elbereth" do not
  count, `sengr_at` strict);
- a scroll of scare monster lying on your square (works on more monsters
  than Elbereth: minotaurs, blind and peaceful monsters, and anywhere
  including Gehennom);
- for vampires, an altar.

## Who ignores it

`onscary` returns false, so these are never scared by Elbereth:

- every `@` (humans and elves, including shopkeepers, guards, soldiers,
  player monsters) and every unique monster;
- minotaurs, shopkeepers and vault guards in any form, blind monsters, and
  peaceful monsters;
- the Wizard of Yendor, lawful minions, Angels, the Riders (these ignore
  the scroll too);
- everything in Gehennom and on the Planes: Elbereth does nothing there.

The scroll of scare monster does not work on `@` or uniques either, nor
on the last group. Only a scary sound (a tooled horn, a drum) scares
those.

## The catches

- A monster that is afraid but cannot move anywhere attacks anyway
  (`dochug`: `panicattk` when it had no move). Being cornered against you
  is common in corridors.
- Ranged attacks (arrows, spells, breath, wands) are not melee: a scared
  monster can still use them.
- Attacking while standing on Elbereth (melee, firing, throwing, zapping
  at a monster that respects it or a peaceful one) erases the engraving:
  "You feel like a hypocrite." and "The engraving beneath you fades."
  Your alignment record drops by 5 (by 1 to 5 if it is 5 or less)
  (`setmangry`).
- Fighting on it also smudges it: each melee attack wipes up to 3
  characters of a dust engraving (`src/uhitm.c`, `u_wipe_engr(3)`), and
  on any turn there is a small chance (`1 in 40 + 3 x Dex`) that 1 to 3
  characters are wiped while you stand there (`src/allmain.c`). One wrong
  letter and it no longer counts.
- Each monster that moves while standing on a dust engraving wipes one
  character (`src/monmove.c` `dochug`).

## How to engrave it from a script

`E`, then the item to write with (`-` for your fingers), then the text,
then Enter at "What do you want to write in the dust here?". Fingers
write in the dust; 10 characters take one action, so `Elbereth` takes one
turn (`src/engrave.c` `engrave`). If something is already written there in
the same way, the game first asks "Do you want to add to the current
engraving?" (`ynq`): answer `n`, which wipes the old dust text ("You wipe
out the message that was written in the dust here."), since adding to it
would make the text more than "Elbereth". Check the result with `here(game)` or `:`: "Something is
written here in the dust. You read: "Elbereth"."

Engraving with a weapon (carving) is permanent against smudging but dulls
the weapon and takes longer; burning (a wand of fire or lightning) is
permanent and instant.
