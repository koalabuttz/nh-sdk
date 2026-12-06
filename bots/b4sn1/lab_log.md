# b4sn1 lab log

## Life 1 (seed 101)
- Created Valkyrie via menus (gender menu skipped: Valkyrie is female only; tutorial menu answered "No, just start play").
- Wrote explore.py (BFS frontier explorer + auto-fight + descend). Several runs to debug.
- Died Dlvl 1, T3576, killed by gnome zombie while fainted from hunger. Never descended.
- Sinks:
  - SELF: `bad` counter for travel to '>' persisted in state.json across runs, so after 3 no_progress (dog in the way) the script refused to go to '>' forever and explored/starved for ~2500 turns (3 runs).
  - SELF: walkable set excluded object glyphs ('[', '%'...), so frontier BFS found nothing (3 runs, ~500 turns).
  - SELF: first typecheck failures because obs.hero / stats are Optional (3 runs rejected before touching the game - cheap, not counted).
  - GAME: starting food ration eaten at first Hungry; prayer is the only other food source; I never prayed (prayed flag stale).
  - INTERFACE: travel_to '>' returns no_progress when pet "in the way"; no hint beyond message.

## Life 2 (seed 102)
- Same explorer. Hungry at T1526 on Dlvl1 (ate starting ration), '>' was visible but unreachable (not-yet-connected corridor); script gave up on travel after counter and kept exploring.
- Prayed at Hungry (worked, "well-pleased"), then killed by a sewer rat at T1810, Dlvl 1, HP 27 -> 0 without (as far as I can tell) fighting back. Cause unknown; added run.log logging.
- SELF: no per-action log, so the death was opaque. Hero standing on '>' hides it (find('>') empty) so stairs descend never fired if arriving by other means.
- GAME: ~1500 turns spent on dlvl 1 exploring: too slow.

## Life 3 (seed 103)
- Fixed: closed doors (step into + kick), bad counters reset each run. Took the first '>' on Dlvl 2-4 which led into the Gnomish Mines, dived with XL1-3 (Dlvl 7 at T993).
- Died Dlvl 7 (Mines), T993, killed by a crossbow bolt (gnome lord + giant spider), XL3, 28 maxHP. No hunger.
- SELF: dove far too fast for level; no rest/flee logic. Added XL gating (need = depth-1) and rest below 70% HP.
- GAME: the Mines branch staircase is a second '>' on Dlvl 2-4; nothing marks which is which.

## Life 4 (seed 104)
- Added mines detection via #overview, rest at <70% HP, XL gating, dead-end searching.
- Dlvl 3 had no visible exit; searched ~1000 turns (SELF/GAME: hidden passage). Prayed at Hungry (T1532): alignment record ~0 for Valkyrie => "satisfied" does not fix (see learnings/prayer.md), starved 300 turns later: fainted and killed by grid bug at T1859, Dlvl 3. HUNGER involved.
- SELF: should have eaten corpses; added corpse eating logic.

## Life 5 (seed 105)
- Reached Dlvl 6 by T1600 at XL2 (stairs gating bypassed once 'exhausted'). Hungry T1563, Weak/Fainting by T1688; died T1706 Dlvl 6 to a centipede while fainting. HUNGER involved.
- SELF: food-seeking branch ran before the prayer branch, so a Weak hero kept travelling to '%' squares instead of praying. Reordered. Ignored '@' as attack target (shopkeeper loop: "You do not owe...").
- GAME: Hungry->Weak is only ~100 turns; Fainting ~60 later.

## Life 6 (seed 106)
- Reached Dlvl 5 at XL3 by T1214 (no hunger issue yet). Died T1447 Dlvl 5: werejackal summoned jackals/coyote; 40 HP -> 0 in 7 turns while meleeing in the open, HP went 16 -> 6 -> 0 so the prayer threshold (<1/7) never fired.
- SELF: no tactic against swarms. Added Elbereth engraving below 50% HP (E, -, text) and resting with `ms`.

## Life 7 (seed 107)
- Dlvl 5 at T1214 but the level's exits were hidden; spent ~850 turns searching (SELF/GAME). Prayed at Hungry T1532 (pointless: wasted the prayer, timeout reset), reached Fainting at ~T1800, prayed again at T2065 (worked: "Your stomach feels content"), then a little dog killed me at T2114 (HP 37 max) while "elbereth rest" (the E engraving did make monsters flee earlier, then failed).
- Death: killed by a little dog, Dlvl 5, T2114. HUNGER involved (fainting for ~300 turns).
- SELF: praying at merely Hungry wasted prayer. GAME: Elbereth works in 5.0 (monsters "turn to flee") but scuffs.

## Life 8 (seed 108)
- Dlvl 4 by T~1000; Hungry T1132, Weak T1232 -> prayer worked ("pleased", stomach content). ~500 turns stuck searching Dlvl4 (hidden route; added reset of 'visited' marks), then reached Dlvl 6.
- Died Dlvl 6, T1931, killed by a giant bat at XL3, 30 maxHP. Hunger had been fixed by prayer.
- SELF: resting ("rest"/Elbereth rest) while a bat kept biting; HP 30 -> 7 -> 0 without fighting back. Rest only when no monster visible; raise Elbereth threshold to <33%.

## Life 9 (seed 109)
- Survived to T3242 on Dlvl 3 (XL4, 44 maxHP) but never found '>' on a big level in ~2400 turns (explorer weak on long corridors). Prayed Weak twice (T1644, T2475), both worked.
- Died Dlvl 3, T3242, killed by a werejackal (in @ form). Hungry again at T3229.
- SELF: I excluded '@' from melee targets to avoid shopkeepers, so a hostile human-form werejackal was never fought back; Elbereth is ignored by @.
