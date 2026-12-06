# SDK report inbox

Appended by `nhsdk bug-report`. Newest at the bottom. See README.md.

- 2026-12-06 09:08 UTC, commit d355ab8, bot dvsn1:
  nhsdk start BOT --seed N run immediately after the previous run that acknowledged the tombstone sometimes leaves 'dvsn1 has no running session' for the next nhsdk run; repeating start (after a short sleep) fixed it
- 2026-12-06 09:08 UTC, commit d355ab8, bot dvsn1:
  game.text() after game.press('i') returned an empty string in a script, so inventory letters could not be read; had to guess item letters for throw
- 2026-12-06 10:01 UTC, commit d355ab8, bot hnop1:
  Rough edge: obs.find('>') / obs.rows() cannot show the stairs (or any feature) under the hero, so a bot standing on > does not know it; I had to remember every > seen and probe with travel_to('>') + here(). An obs field for the remembered feature under the hero would remove a trap that cost me ~800 turns.
