# Deadly and disabling conditions

Read from `src/timeout.c` (the dialogues and `nh_timeout`), `src/pray.c`
(`in_trouble`, `fix_worst_trouble`), `src/eat.c`, `src/potion.c`,
`src/uhitm.c` (`passive`) and `src/mhitu.c`, NetHack 5.0. The status line
shows most of these (`game.obs.conditions`: `Stone`, `Slime`, `Strngl`,
`FoodPois`, `TermIll`, `Blind`, `Conf`, `Stun`, `Hallu`, `Lev`, ...).
Every condition marked "major trouble" can be fixed by a prayer that the
god hears ([prayer.md](prayer.md)).

## Turning to stone (`Stone`), major trouble

- Causes: a cockatrice's or chickatrice's touch or bite, 1 time in 3 you
  hear its hissing, then 1 in 10 you start turning to stone (always at
  new moon) (`src/uhitm.c` `mhitm_ad_ston`); eating a cockatrice or
  chickatrice egg; some thrown things.
- Instant death, no countdown: hitting a cockatrice or chickatrice with
  your bare hands (no weapon and no gloves), kicking one without boots
  (`passive`), eating its corpse or Medusa's ([hunger-and-eating.md](hunger-and-eating.md)),
  and wielding or touching its corpse without gloves.
- The countdown is 5 turns: "You are slowing down.", "Your limbs are
  stiffening.", "Your limbs have turned to stone.", "You have turned to
  stone.", "You are a statue."
- Cures: eat a lizard corpse or an acidic corpse (acid blob and others), drink
  a potion of acid, pray, cast stone to flesh on yourself, polymorph.

## Turning into slime (`Slime`), major trouble

- Cause: green slime's touch, or eating green slime. 10 turns.
- Cures: pray, burn it away (fire: a wand, spell, scroll of fire,
  fire trap), polymorph, unchanging prevents it.

## Strangulation (`Strngl`), major trouble

- Cause: putting on an amulet of strangulation, or a creature that
  strangles. 6 turns, then death. Unless you are breathless.
- Cure: remove the amulet (`R`) if it is not cursed; pray.

## Food poisoning and terminal illness (`FoodPois`, `TermIll`), major trouble

- Food poisoning from tainted corpses kills in 10 to 19 turns.
- Terminal illness from a monster's disease attack (`diseasemu`) lasts 20
  to `Con + 19` turns ("You feel very sick.").
- Cures: pray; apply an uncursed unicorn horn (may take several tries);
  drink a non-cursed potion of extra healing or full healing, a blessed
  potion of healing, or blessed (holy) water if you are not chaotic; eat a
  non-cursed eucalyptus leaf. Vomiting cures food poisoning but not
  illness.

## Lycanthropy, major trouble

- Cause: a were-creature's bite in animal form ("You feel feverish."), or
  eating a were-creature in human form.
- Effect: from time to time you turn into the animal, dropping your
  weapon and breaking out of body armour.
- Cures: pray; eat a sprig of wolfsbane; drink holy water (non-chaotic).

## Hunger: Weak and Fainting, major trouble

See [hunger-and-eating.md](hunger-and-eating.md).

## Low hit points, major trouble

HP at most 5, or at most 1/5 of max HP (XL 1 to 5; 1/6 to 1/9 at higher
levels). See [prayer.md](prayer.md).

## Helplessness

You cannot act while paralysed, asleep, fainted or frozen, and monsters
get +4 to hit you. Common causes early on:

- Hitting a floating eye in melee without killing it, when you can see it
  and it can see, 2 times in 3: "You are frozen by the floating eye's gaze!" You are paralysed for
  `(eye's level + 1)d70` turns, about 100 for a level 2 eye and up to 210
  (or exactly 127, one time in four when Wisdom is 12 or less). Reflection,
  free action, being blind, or the eye being blind protects you
  (`passive`, `AD_PLYS`). Anything that wanders by kills you.
- A gelatinous cube's touch (passive and active), a potion of sleeping,
  a sleeping gas trap, a homunculus bite, unless you resist sleep.
- Fainting from hunger.

## Minor conditions

- Blindness (`Blind`): from yellow lights exploding, potions, cream pies.
  You cannot see the map update; with telepathy you see minds. A cure:
  potion of healing, unicorn horn, waiting.
- Confusion (`Conf`): your movement goes in random directions sometimes and
  reading scrolls has other effects. Wait it out or use a unicorn horn.
- Stun (`Stun`): every move goes in a random direction. Do not fight near
  water or lava. Wait or use a unicorn horn.
- Hallucination (`Hallu`): monsters and objects show as random ones, so
  the map letters lie. `#terrain` and `obs.terrain` are not available.
  Wait or use a unicorn horn.
- Wounded legs: you cannot kick and carry less.
