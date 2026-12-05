# hk2 lab log

## Character 1 (neutral male human Wizard)

- Creation works as learnings/character-creation.md says: `n` at the yn prompt, role menu lists "w - a Wizard", race menu "h - human", gender "m - male", alignment "n - neutral", "Is this ok?" menu "y - Yes; start game", tutorial menu "n - No, just start play".
- Menu rows: `Row.text` is lower-case with the article ("an Archeologist"); use `game.text()` for the displayed "key - text" form.
- Start screen: Agent the Evoker, HP 12, Pw 6, AC 9, kitten `f` next to hero, a little dog `d`.
- Known now: the tutorial row closes the episode; the guide says so; never fall back to a default row.

## Character 2 (Wizard)
- Starved. My script never saw Weak because status values are padded ("Weak     "); strip() them.
- Lesson: Wizards start with no food. Eat safe corpses early.

## Character 3 (Wizard)
- Descended Dlvl 1 to 3 in about 40 passes per level with the explorer. Hunger ruled the run: Hungry ~T1000, Fainting ~T1100.
- Prayer at Fainting returned "You feel that Thoth is displeased." (first prayer, T~1000). Do not count on it.
- Force bolt is refused when Fainting ("You are too hungry to cast that spell").

## Notes for the next session
- Travel: `_` gives a PositionNeed on a fresh prompt; answer with game.position(x, y). Leftover travel prompts block the next `_` (InvalidAction kind) until cancelled.
- Corridor walls are not drawn: a corridor always touches blank rock. Use visited targets, not blank adjacency alone.
- A hero standing on '>' hides it; remember the square.
- Open doors are '|' in horizontal walls and '-' in vertical walls. A '+' inside a room is a spellbook, not a door.
- Monster letters and the pet block a naive BFS unless treated as passable.
