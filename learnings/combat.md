# Combat

Entries are dated. "Played" means seen in a live game through NH-SDK; "source"
means read in this repository's NetHack source, with the place to check.

## Moving into a peaceful monster asks first (source, `src/uhitm.c`, 2026-12-05)

- Moving into a peaceful monster you can see asks "Really attack the ...?"
  as a yes/no prompt (`attack_checks`). The next key answers it, so a
  `y` meant as a diagonal step attacks. Use
  `game.keys(..., stop_at_prompt=True)` or check `game.need` between moves.
- The `F` (fight) prefix skips that question: `F` then a direction attacks
  whatever is there, peaceful or tame, without asking. In the second agent
  play batch three characters died after using `F` on a peaceful monster.
- Moving into your pet swaps places with it; `F` at a pet attacks it.
- Whether a monster is peaceful is not on the map. Farlook says so:
  `look(game, x, y).text` reads like "@  peaceful watchman".
