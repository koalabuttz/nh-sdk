# SDK report inbox

Appended by `nhsdk bug-report`. Newest at the bottom. See README.md.

- 2026-12-05 23:25 UTC, commit 3bb7af7, bot b3hk1:
  nhsdk stop BOT --abandon does not end the session: pid_kill pgreps 'nhsdk.session BOT$' but the command line is 'nhsdk.session BOT --seed N', so no process is signalled and start then says 'already has a running session'. Worked around with kill on the session pid.
- 2026-12-05 23:26 UTC, commit 3bb7af7, bot b3hk4:
  Hero not drawn: a vapor cloud ('#') covers the hero's square, so obs.hero (Fact.HERO) is None and no '@' appears on the map. obs.cursor sits on the hero at the command prompt and was the only way to find it; a helper or docs note would save the next agent a run.
- 2026-12-05 23:26 UTC, commit 3bb7af7, bot b3hk4:
  travel_to(game, '>') can end on a '<': the position prompt's '>' key also cycles to up staircases, so travel_to reports 'arrived' on '<' and a following press('>') climbs. Check here(game) for 'staircase down' before descending.
- 2026-12-05 23:27 UTC, commit 3bb7af7, bot b3hk2:
  nhsdk stop --abandon does not end the session when the process command line has --seed: pid_kill pgrep pattern 'nhsdk.session BOT$' never matches 'nhsdk.session BOT --seed N', so the stop prints 'session ended without saving' and the old session keeps running; the next start says 'already has a running session'. Workaround: kill the pid by hand.
- 2026-12-05 23:28 UTC, commit 3bb7af7, bot b3hk1:
  Obs.cell(x, y) raises IndexError for coordinates off the 80x21 map (for example x=-1 or x=80 at the map edge) instead of returning a blank cell; a neighbour scan at the edge crashed a run.
- 2026-12-05 23:29 UTC, commit 3bb7af7, bot b3hk2:
  nhsdk run loads the script with importlib spec_from_file_location without registering it in sys.modules, so a @dataclass in the script crashes at import (AttributeError: 'NoneType' object has no attribute '__dict__' in dataclasses._is_type). Workaround: plain classes or no dataclass in scripts.
- 2026-12-05 23:40 UTC, commit 3bb7af7, bot b3op1:
  obs.hero is None while the hero stands inside a vapor cloud (no Fact.HERO on any cell, '@' not drawn), though obs.cursor is on the hero; scripts that rely on obs.hero stop. Workaround: fall back to obs.cursor at the command prompt.
- 2026-12-05 23:45 UTC, commit 3bb7af7, bot b3op2:
  travel()/travel_to() return reason 'stopped' when the hero did NOT move but a turn passed (game could not path, e.g. to a '>' it can see); docs say stopped = moved but stopped short. Seen dozens of times across seeds 107-115; a distinct reason (or no_progress) would save callers from looping on it.
