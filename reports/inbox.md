# SDK report inbox

Appended by `nhsdk bug-report`. Newest at the bottom. See README.md.

- 2026-12-06 03:23 UTC, commit d355ab8, bot b4hk1:
  travel(game, x, y) stops with 'That door is closed.' at a closed door and does not open it (no autoopen on the _ travel path); stepping into the door with a direction key opens it. Workaround: step into an adjacent '+' with its direction key before travelling. Helpers that travel through doors should say so, or open the door.
- 2026-12-06 03:23 UTC, commit d355ab8, bot b4hk1:
  game.obs.find('>') misses down stairs that have an object on them (the map shows the object glyph), while travel_to(game, '>') finds them. Workaround: call travel_to when the explored map has no '>'. find() or a doc note on this would save a run.
- 2026-12-06 03:24 UTC, commit d355ab8, bot b4hk2:
  travel (_) to a square a few steps away returns no_progress with 'Where do you want to travel to?' and no movement when a monster (or pet) stands in the corridor; the Result reason does not say why, and a closed door next to the target also comes back as no_progress with only 'That door is closed.' in the messages. Had to read messages to tell the two apart.
- 2026-12-06 03:24 UTC, commit d355ab8, bot b4hk4:
  menu_rows() row.text has no item letter (e.g. 'an uncursed food ration'); the letter is only in row.key as a code, so a text regex for the letter finds nothing and the bot ate nothing for 80 turns. Document row.key or add row.letter.
- 2026-12-06 03:24 UTC, commit d355ab8, bot b4hk4:
  travel() returns no_progress with a turn passing when the pet stands in a corridor ('You stop. Your little dog is in the way!'), the same as for an unreachable square, so scripts cannot tell a blocked pet from no route. Report the pet-blocked reason or swap with the pet.
- 2026-12-06 03:24 UTC, commit d355ab8, bot b4hk3:
  game.screen(full=True) does not show the Ctrl-O overview window: it prints the map with an empty overview; the overview text only came from game.text() after ^o. Worked around with game.text().
- 2026-12-06 03:24 UTC, commit d355ab8, bot b4hk3:
  obs.find('>') (and screen()) does not show a staircase under the hero, so a script standing on '>' sees no down stairs and walks away again. Worked around by remembering stair positions per level and checking travel_to('>') on explored levels.
- 2026-12-06 03:33 UTC, commit d355ab8, bot b4op1:
  look() (farlook) logs its prompt 'Pick a monster, object or location.' and the description line into game.log as ordinary messages. A bot that farlooks adjacent monsters each turn floods game.log (most of my logged lines), and checks like game.log.last(6) for 'It hits!' get pushed out by farlook lines. Workaround: filter text myself. Would like farlook output kept out of the message log or tagged.
- 2026-12-06 03:33 UTC, commit d355ab8, bot b4op1:
  Inventory is hard to read from a script: the 'i' menu is not mode 'none', so settle() stops at it as a prompt and my handler cancelled it; and MenuRow.text omits the item letter (it is only in .key/.letter), so parsing 'b - ' from text silently found no dagger for a whole life. Workaround: build '%s - %s' % (r.letter, r.text). A game.inventory() returning letter, text and worn/wielded flags would remove this.
- 2026-12-06 03:34 UTC, commit d355ab8, bot b4op2:
  look() (farlook) leaves 'Pick a monster, object or location.' plus the farlook answer in game.log as ordinary messages, so a bot that farlooks adjacent monsters each turn floods game.log.last(40) and the death history is mostly farlook lines; a way to tell or filter messages produced by a free look (e.g. a flag on LogMessage) would help.
