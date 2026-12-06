# b4hk4 lab log

Five characters, seeds 101 to 105. Runs counted per `nhsdk run` call (60 total).

## Life 1: seed 101, died Dlvl 3, T:2546, XL 4 (runs 1-20)

- Character creation took 4 runs: the race menu header ("Valkyrie <race>
  female <alignment>") contains "Valkyrie", so matching the header first
  picked the wrong menu. INTERFACE, 3 runs.
- Newts are ':' and grid bugs 'x': the first fight check looked only at
  letters. SELF, 1 run.
- Inventory: `menu_rows()` rows have the item letter in `row.key`, not in
  `row.text`, so the food lookup found nothing and the hero went Hungry at
  T:730. INTERFACE, 2 runs.
- Exploration: rock that was never seen is also ' ', so every corridor
  square looked like a frontier and the explorer dithered (about 350 turns
  on Dlvl 1). SELF, 3 runs.
- Pet in a corridor: travel returns no_progress. Manual step into the pet
  works. INTERFACE, about 4 runs.
- Green mold attacked with F: 12 HP lost to passive acid. SELF.
- Death: fainted from hunger at T:2546 and a gnome lord's wand killed the
  hero. The one prayer that was left was used at T:1626 (Hungry) and my
  1000-turn gap rule blocked the next one. SELF (bot rule), GAME (hunger).
  The hero had one food ration and never ate a corpse.

## Life 2: seed 102, died Dlvl 2, T:2843, XL 2 (runs 21-30)

- Prayer on Hungry (T:1216) gave "well-pleased" and no "Your stomach feels
  content."; a prayer while Fainting (T:1824) did print it. A prayer on
  Hungry (T:2572) did not stop Weak at T:2690. GAME (observed, one life).
- Food: the ration was eaten at T:749 and Hungry returned at T:1146, about
  400 turns later, not the ~800 expected (unexplained; maybe a partial
  meal).
- Corpse eating: the bot ate newts and goblins only when the corpse was on
  the square it had just killed on. Most kills left no corpse.
- Death: Fainted at T:2843 with a goblin adjacent. Prayer was on cooldown
  (600 turns after T:2572 was not enough by the bot rule).
- A general store (shop) on Dlvl 2 was walked past; no gold, nothing bought.

## Life 3: seed 103, died Dlvl 5, T:5591, XL 4 (runs 31-40)

- Dlvl 3 took about 2000 turns. Three separate causes, all SELF:
  - a door drawn as '|' in a horizontal wall was treated as a wall, so the
    only exit was invisible to the explorer (fixed by checking the
    neighbours of the door);
  - clearing the visited set made the hero walk back and forth between
    corridor squares for 400 steps (fixed: visited is never cleared);
  - the level's '>' was behind a hidden passage: searching at a dead end
    (`s` x15) found it after about 12 spots. Dead-end search is a real need.
- Death on Dlvl 5: a gnome group (gnome lord with a crossbow, a gnome in
  a pit). The bot kept attacking at 12, 11 and 3 HP. The last prayer was
  at T:5493 (a Weak prayer), and the 300-turn critical gap had not passed by
  T:5591, so no prayer was made. SELF (the Weak prayer spent the emergency
  prayer) and INTERFACE-adjacent (no retreat logic).

## Life 4: seed 104, abandoned on Dlvl 3, T:1453, XL 3 (runs 41-48)

- The '>' was never found: 12 dead-end and wall search spots, no door
  found. Abandoned with `nhsdk stop b4hk4 --abandon` (not saved). The explorer
  may be missing something here; I did not find what. Cost: 8 runs, about
  1400 turns, GAME or SELF, uncertain.

## Life 5: seed 105, alive on Dlvl 1, T:5062, XL 4 (runs 49-60)

- Dlvl 1 never reached the '>' in about 5000 turns. The frontier search
  kept reporting "nothing left" with unexplored corridors on the map. The
  unexplored corridor squares are reachable for travel (a `travel` to each
  one from a diag run arrived or stopped on pet swaps), so the fault is in
  my frontier choice: blacklisting failed targets and removing the
  mid-corridor rule did not fix it. SELF, about 15 runs.

## What helped
- `settle`, `travel`, `travel_to`, `look` and `game.log.since(cursor)`.
- `game.keys("F"+dir)` for fights; `game.count("s", 15)` for searching.
- The prayer call recipe in learnings/prayer.md worked as written.

## What would have helped
- The item letter on a menu row as text or as `row.letter` (INTERFACE).
- A `travel` result that says the pet blocked it (INTERFACE).
- A known-map helper: which squares are unexplored, and which corridors
  dead-end (the explorer I wrote had to infer both from ' ' and '#').
