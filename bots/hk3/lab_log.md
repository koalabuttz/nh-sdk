# hk3 lab log

## Character 1: lawful male human Samurai ("Agent")

- Creation: answer `n` to the random-pick question; role menu, then a gender menu (race forced to human), then "Yes; start game", then the intro text (ack), then "No, just start play". Works with a regex menu picker.
- Start: HP 15, AC 4, St 17 Dx 14 Co 18 In 12 Wi 8 Ch 6. Pet: little dog named Hachi.
- Map: the start room is tiny. The `>` was on Dlvl 1, about 40 columns east of start, behind a locked door (`This door is locked.`).
- Kicking the locked door with `^D` plus direction opened it in one kick (the `+` became `.`).
- Farlook: `;` then `game.position(x, y)` gives the description line, e.g. "(tame little dog called Hachi)". Used to skip pets.
- Dlvl 1 took about 460 turns with a bad first script. Stairs-descend at turn 460.

## Verified facts

- Moving into a pet swaps places; it is not an attack. A loop that attacks every adjacent letter wastes turns.
- `;` (farlook) sometimes gives a menu and sometimes a position prompt. Handle both.

## Guesses (not verified)

- Prayer: I plan to pray only with HP < 1/7 max, after turn 300, and 1000 turns after the last prayer. Standard NetHack prayer timeout starts near 300, so earlier prayers may anger the god. Not verified in this game.

## Character 1 summary (died)

- Samurai, lawful human male "Agent". Died on Dlvl 6, turn 3407, XL5, killed by a blue jelly (passive cold, melee'd by my script).
- Route: Dlvl 1 (stairs behind a locked door, kicked open), Dlvl 2 (lots of rats and a grid bug), Dlvl 3 (stairs), Dlvl 4 (arrival room with no visible exit: hidden door found by searching at wall squares), Dlvl 5 (the Oracle level: peaceful centaurs `C`, statues drawn with monster letters, farlook says "statue of ..."), Dlvl 6 (stairs seen in a far room; blocked; died).
- Food: none in the starting pack. Prayer at turn 884 fixed Weak hunger; prayed again around turn 2480 (hunger). Lichen corpse seen on Dlvl 4. Ate a gecko and a dingo corpse on Dlvl 6 (the eat prompt is "There is a X corpse here; eat it?").

## Verified facts (character 1)

- Pet swap: moving into the pet swaps places. Use farlook first.
- Farlook (`;`, then `game.position(x, y)`) returns the description on the message line, e.g. "tame little dog called Hachi", "statue of a plains centaur".
- Hidden doors on the arrival room walls were found by 15 searches at a wall square; the door showed up on the west wall.
- Prayer at Weak hunger: "Your stomach feels content." (turn 884).
- The end-of-game flow: the death screen comes after several yes/no questions (identify possessions, attributes, vanquished, conduct, dungeon overview). Answering `n` to all of them is safe.

## Guesses (not verified)

- Prayer timeout (about 1000 turns between prayers in my script) is a guess; the second prayer at about 2480 did not visibly fail, but I did not read the messages.
- Blue jelly passive damage: the death message shows it. I did not measure the damage per hit.

## Character 2: lawful male human Samurai (alive at end)

- Dlvl 1: a locked-in start room with a bear trap under an item; I walked out with a fixed key sequence (rescue.py). The trap prompt "Really step into that bear trap?" is a yes/no; I answered y at HP >= 40%.
- Dlvl 2: hidden corridor found by searching at a corridor square next to rock (45,13). Room with many monsters; a shop at the top-left with a shopkeeper; items picked up by mistake ("for sale") and dropped (unpaid).
- Prayer for Weak hunger at turn 846: "Your stomach feels content" (the second prayer in the session was about 1000 turns after the first).
- The hero_position problem: after a farlook the observation cursor stays on the monster looked at. Do not use the cursor as the hero's square.

## Verified facts (character 2)

- Farlook gives "a fungus or mold (lichen)" for a lichen. The generic class text is "a fungus or mold"; the monster name is in parentheses.
- Shop: "You see here a banana (for sale, 14 zorkmids)." Picking it up makes it "unpaid" in the inventory.
- Statues: farlook says "statue of a plains centaur" (Oracle level, Dlvl 5 in character 1).
