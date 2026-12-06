# Playtest seed set

Raw-tier playtests use one fixed, ordered list of seeds so that later batches
can play the same dungeons. Batches 1 and 2 ran before seed control and have
no seeds.

## Set A (first used by batch 3, 2026-12-05)

```
101 102 103 104 105 106 107 108 109 110 111 112
```

Every bot uses the list in order: its first character starts with
`nhsdk start BOT --seed 101`, its next character (after a death or an ended
episode) with 102, and so on. A bot that gets past 112 continues with 113,
114, ... Every bot in a batch therefore plays the same dungeon for its Nth
character, whichever model drives it.

What a seed fixes, and what it does not:

- The same seed with the same role, race, gender and alignment and the same
  actions gives the same game. Levels are built from (seed, branch, depth),
  so a level is the same whenever it is reached.
- The character choices are part of the game, so a batch fixes them too.
  Batch 3 plays a human lawful female Valkyrie (what all eight batch-2 bots
  chose freely). Pick the character from the menus, not "pick for me", which
  draws from the random stream.
- Monster generation still follows the hero's experience level, and every
  different action changes what follows.

## Batch 3 roster

| Bot | Model | Seeds |
| --- | --- | --- |
| b3hk1, b3hk2, b3hk3, b3hk4 | Haiku 5.5 | Set A in order |
| b3sn1, b3sn2 | Sonnet 5.5 | Set A in order |
| b3op1, b3op2 | Opus 5.5 | Set A in order |

## Batch 4 roster (2026-12-06, main at the PR 4 merge d355ab8)

| Bot | Model | Seeds |
| --- | --- | --- |
| b4hk1, b4hk2, b4hk3, b4hk4 | Haiku 5.5 | Set A in order |
| b4sn1, b4sn2 | Sonnet 5.5 | Set A in order |
| b4op1, b4op2 | Opus 5.5 | Set A in order |

Same character and brief as batch 3. The brief is kept verbatim in
`doc/nh-sdk/playtest-brief.md` so later batches can reuse it word for word.
