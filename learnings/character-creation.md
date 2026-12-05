# Character creation

Verified 2026-12-05 against the agent build.

- The first request is a `YnNeed`: "Shall I pick character's race, role,
  gender and alignment for you? [ynaq]". `n` leads to menus for role, race,
  gender and alignment (a menu is skipped when only one answer is legal), then
  "Is this ok?" as a menu.
- After the intro text (an `AckNeed`), a menu asks "Do you want a tutorial?".
  Choosing "Yes, do a tutorial" currently closes the episode; choose "No, just
  start play".
- The hero is named Agent.
