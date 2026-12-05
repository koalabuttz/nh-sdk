# op1 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

Run counter: R## = nth `nhsdk run` invocation.

## Session 1 (life 1 = tutorial accident, life 2 = Valkyrie)

### Life 1: lost at character creation (SELF, 1 run, 1 life)
- R1 create.py: my menu picker matched the substring "yes" to pick
  "Yes; start game", and it also matched "Yes, do a tutorial" in the next
  menu. Picking the tutorial closes the episode (as CLAUDE.md warns). Life
  over at turn 1. Fix: match "yes; start" exactly and refuse rows with
  "tutorial". SELF.

### Life 2: Valkyrie (human lawful female)
- R2 create.py ok. R3 probe.py: obs coords = NetHack map coords (x 0..79,
  y 0..20); `obs.cursor` is the hero; pet is drawn with style 32 (inverse).
- R4/R5 t_travel.py: first `_` travel shows a one-time "Tip: Farlooking..."
  MENU before the PositionNeed. My travel helper cancelled it and so
  cancelled the whole travel (INTERFACE surprise, 1 run). After dismissing the
  tip with select([]), `game.position(x, y)` travels in one action; no
  confirm key needed.
- R6..R8 play.py: wrote lib.py (Bot/Player: settle prompts, BFS over the
  screen, frontier exploration, F-direction attacks). Bugs:
  - BFS let me move diagonally out of a doorway because my door test read the
    char under me, which is '@' (SELF, ~1 run, ~250 turns).
  - eat(): `YnNeed.choices` did not hold the item letters I expected, so I
    parsed "[d or ?*]" out of the prompt text instead (INTERFACE, 1 run).
    Then eat() looped forever on "You don't have anything to eat." (SELF).
  - search_spot() looped searching the same spots: ~2400 turns wasted on DL1
    (SELF, big turn cost). Cause: a ghost (drawn as a BLANK ' ' glyph)
    stood in the doorway; my BFS treated the blank as rock, so the level
    looked fully explored with no '>'. Killed it with F+direction in 21
    swings (t_ghost.py). GAME knowledge gap + INTERFACE (blank glyph for a
    monster is invisible to a screen reader).
- Prayed at T1662 (?) and T2515 for Weak hunger: fixed hunger.
- R?? play.py on DL2: bitten by a werejackal -> lycanthropy, turned into a
  jackal (HP 10/10, title "Werejackal"). Prayer at T5811 fixed hunger only, not
  the lycanthropy. GAME (I did not avoid '@' werejackals / did not check).
- Life 2 died T7108 on DL3 (~R30): giant ant (speed 18) bit me from 9 HP to 0
  in two loop iterations; my pray threshold (HP<1/7) never triggered between
  bites, and AC was 10 because the were-change had dropped my shield and my
  loop never re-wore it. GAME + SELF.

### Life 3: Valkyrie (5.0 Valk starts with +1 spear, +0 dagger, +3 small shield, no food)
- R31 create.py. R32 play: low-HP Elbereth works ("The jackal turns to
  flee"). But `s` with a hostile adjacent is refused in 5.0: "You already found
  a monster. Use 'm' prefix to force another search." -> no turn passes, my
  loop spun (SELF/GAME, 1 run). Use `m` then `s`.
- Prayed at T202 with HP 4/16 successfully (initial prayer timeout ~300 is <200
  by then... worked).
- R34 play: 423 attacks on a STATUE. A statue is drawn as the monster letter
  (white ':' here, style 0) - indistinguishable from a monster on screen.
  Only the message "You harmlessly attack a statue." tells you (INTERFACE, 1
  run of 500 actions, ~0 turns since it costs no time? it cost 500 turns).
  Fix: remember statue squares on that message, treat as walls.
- R35..R38: added looting (`,` menu + WANT regex) and auto-wear.
  "Really step onto that dart trap?" yn appears when walking onto a known trap
  (my settle answers n).
- Life 3 died T1479 on DL4 (Gnomish Mines), XL5: low HP, prayed at T1461 ->
  "You feel that Tyr is displeased" (prayer timeout not yet low; only 1259
  turns since the T202 prayer). Then gnomes with crossbow/aklys killed me
  while I stood on Elbereth (Elbereth does not stop missiles). GAME.

### Life 4: Valkyrie
- R~40 t_over.py: `^O` overview is a MenuNeed; its text has section headers
  ("The Dungeons of Doom:", "The Gnomish Mines:") and "<- You are here."
  Used it to detect the Mines on arrival and go back up.
- R~42: `nhsdk run` failed type check with 'Module "lib" has no attribute
  "Player"' although `nhsdk check` passed seconds earlier. My helper module was
  named lib.py; I believe the shared mypy cache (state/mypy) collided with
  another bot's `lib` module. Renamed to op1lib.py and it passed. INTERFACE,
  2 runs.
- Food: 5.0 Valkyrie has 1 food ration. My corpse-eating rarely fired (many
  kills leave no corpse; I only ate when Hungry). The bot survived on prayer:
  prayed for Weak at T1633, 2457, 3351, 4263, 5175. GAME/SELF.
- ~2000 turns spent on DL3 searching for the main '>' after I excluded the
  Mines '>' (SELF policy: search spots 25 turns each).
- When finally allowed into the Mines, travel `_` to the Mines '>' failed
  ~100 times in a row: a floating eye stood in the only doorway and my bot
  (correctly) refuses to melee it, but had no other plan. SELF, ~100 actions.
- Died T6017 DL3 (XL6): fled upstairs from a hill orc at low HP, then sat on
  Elbereth next to a gnome with a wand and a scimitar; Elbereth-waiting
  instead of killing a weak gnome was a bad policy. GAME/SELF.

### Life 5: Valkyrie
- Died T680 on DL3 (XL3): "Pervari gets angry!" then the shopkeeper zapped
  wands of striking. See grep below for cause. SELF (my door-kick logic) /
  GAME (kicking a shop door angers the shopkeeper).
- (Life 5 cause, found later) The log shows: "Velkommen ... Welcome to
  Pervari's used armor dealership!" immediately followed by "You hit
  Pervari!" -- no "Really attack?" yes/no prompt reached my script. My attack
  helper used `F` + direction. The same happened in life 6 (below).

### Life 6: Valkyrie
- R~60 play: 940 descend attempts + 965 rests on DL1: the '>' was visible but
  the corridor to it was not yet seen; my BFS had no path, travel `_` did not
  get there, and my loop retried forever instead of exploring. SELF, 1 run,
  ~3000 turns.
- Died T4710 DL4 XL5: entered a general store; "You hit Possogroenoe!" again
  with no confirmation prompt, shopkeeper killed me even after a successful
  prayer. Conclusion: in this build `F`+direction on a peaceful shopkeeper
  attacks WITHOUT asking "Really attack?" (flags.confirm is on per the profile).
  I did not verify in source; but it happened twice, and a plain move into a
  peaceful does ask. SELF (I chose F) / GAME knowledge. 2 deaths.

### Life 7: Valkyrie
- R~66 play: "Really step onto that magic trap?" looped 1000+ times: the trap
  square showed an item glyph ('%'), so my BFS did not know it was a trap and
  kept routing through it; my settle() answered n each time. INTERFACE-ish
  (an object hides the trap glyph; only the prompt tells you) + SELF. Fixed:
  answer y for mild traps, remember risky ones as walls.
- R~67 play: "This door is locked." x1000: I marked locked doors as bad
  frontier targets but my BFS still routed through them. SELF, 1 run.
- R~68 play: travel `_` toward '>' printed "That door is closed." 600 times
  (travel does not open doors; my loop retried). Meanwhile a giant bat bit me
  from 44 HP to death on DL3 (T5587) while the loop was busy. SELF + GAME.
  Fixed: no more travel in descend; open closed doors with `o`+dir.
- (life 7 end) see above.

### Life 8: Valkyrie
- R~70 play: stuck 966 descend attempts on DL1: once I stood ON '>', it is
  hidden under '@', so my "is there a '>'?" check said no, the bot walked off,
  saw it again, walked back. SELF (same class of bug as '<'). Fixed by
  remembering stair squares per level. Also my doorway test missed doorways
  next to wall corners ('-' above, '|' below).
- R~72 play: 536 attacks on a peaceful hobbit: "You stop.  The hobbit is in
  the way!" is what a plain move into a peaceful prints here (no "Really
  attack?" prompt), so my bot never learned it was peaceful. GAME/INTERFACE
  surprise.
- R~73 play: died T9241 DL3 XL6: I generalised "peaceful" to every 'h', so
  hostile dwarves/hobbits and a rothe beat me down; prayed at HP 8/61 while
  also Weak - god fixed hunger, HP stayed low, died next turn. SELF.

### Life 9: Valkyrie, dive.py (dive = XL+5, 250-turn level budget)
- R~76 dive.py: died T5185 on DL2 of starvation ("You faint from lack of
  food") standing in the doorway of a delicatessen, after 1493 attack
  attempts on the peaceful shopkeeper square ("You do not owe Tegal
  anything." shown repeatedly). My peaceful handling was still wrong and my
  hunger fallback (rest when prayer not ready) just waited to die. SELF.

## Stopping point
- ~77 script runs, 9 characters (1 lost at creation to the tutorial menu).
- Deepest: Dlvl 4 (life 3, Gnomish Mines; life 6 main dungeon).
- Biggest lesson: most time went into my own screen-reading bot's corner cases
  (stairs/doorways/traps/statues/peacefuls hidden behind a glyph), each one
  costing a whole run of looping. The SDK itself was reliable; what is
  missing is cheap ground truth about a square (what is under '@', is this
  letter a statue/peaceful/pet, is there a trap under that item).
- Life 9 detail: moving into a peaceful shopkeeper here prints "You do not
  owe Tegal anything. / Moreover, you have no gold." (a pay interaction), not
  "Really attack?". My loop did that ~1500 times. Also the trap prompt has a
  variant "Really step into that teleportation trap?" ("into", not "onto"),
  which my handler missed.
