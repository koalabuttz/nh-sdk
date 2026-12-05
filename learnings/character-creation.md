# Character creation

Played 2026-12-05 against the agent build.

- The first request is a `YnNeed`: "Shall I pick character's race, role,
  gender and alignment for you? [ynaq]". `n` leads to menus for role, race,
  gender and alignment (a menu is skipped when only one answer is legal), then
  "Is this ok?" as a menu.
- After the intro text (an `AckNeed`), a menu asks "Do you want a tutorial?".
  Choosing "Yes, do a tutorial" currently closes the episode; choose "No, just
  start play".
- The hero is named Agent.
- Since 2026-12-05 (commit 598ebe4) menus can be answered by row text:
  `game.select("Valkyrie")`, `game.select("No, just start play")`,
  `game.select("Yes; start game")` at "Is this ok?". The header rows
  (such as "Pick a role or profession") are not selectable.
