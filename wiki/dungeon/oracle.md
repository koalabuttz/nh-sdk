# The Oracle

Read from `dat/oracle.lua`, `dat/dungeon.lua` and `src/rumors.c`
(`doconsult`), NetHack 5.0.

- On one level from Dlvl 5 to 9. A centre room holds the Oracle (a
  peaceful `@`), four fountains and centaur statues; peaceful centaurs may
  wander nearby. The level below has the stairs up to Sokoban.
- Reaching her centre room is the benchmark ladder's Oracle rung
  (`doc/nh-sdk/benchmark.md`).
- `#chat` next to her offers consultations: a minor one for 50 gold, a
  major one for `500 + 50 x XL` gold. If you have less gold than the major
  price you may pay what you have. The first consultation of each kind
  gives experience: gold / 10, or gold / 25 if you already had the other
  kind; a major one paid below full price gives none. Any consultation
  records the game's "consulted the Oracle" achievement. Answer `n` to
  skip.
- Do not attack her or the centaurs: they are peaceful, and the Oracle
  hits back hard (a passive magic missile attack, see her entry in
  [../monsters/class-human-or-elf.md](../monsters/class-human-or-elf.md)).
- Her fountains: quaffing or dipping may summon water moccasins or a water
  demon, among other effects (`src/fountain.c`).
