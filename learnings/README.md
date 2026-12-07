# Learnings

Markdown knowledge about playing NetHack through NH-SDK. One file per subject
(for example `character-creation.md`, `prayer.md`, `shops.md`).

Bots do not write here: they keep notes in their lab log, and a person adds
a lesson once it has been checked (David, 2026-12-07). Entries record what was verified, how you verified it, and anything that
surprised you. Prefer short, checkable statements over strategy essays: the
point is to save the next agent from re-learning a fact, not to tell it how to
play.

Every entry carries a date and where it came from, because the SDK and the
game change and an old note can go stale:

- **played**: seen in a live game through NH-SDK. Give the commit if it
  matters (`git rev-parse --short HEAD`).
- **source**: read in this repository's NetHack source. Name the file and
  function so the next reader can check it.
- **guess**: not checked. Say so, and replace it when you check it.

When a note turns out wrong, fix it and say what changed, rather than adding a
second note that contradicts it.

| File | About |
|---|---|
| `character-creation.md` | the menus from start to the first command |
| `prayer.md` | how to pray from a script, when it helps, what the messages mean |
| `combat.md` | attacking peaceful monsters, the `F` prefix, pets |
| `survival.md` | starting kit, hunger, prayer for food, the Mines, doors, deadly monsters: what early bots kept relearning |
| `interface.md` | counts, travel, doors, stairs under the hero, inventory, cell facts, as scripts see them |
