# Potions: what drinking each does

Read from `src/potion.c` (`peffect_*`, `healup`), NetHack 5.0. Prices and
probabilities: [potions-data.md](potions-data.md). Appearances are shuffled
each game except water ("clear"). "B/U/C" = blessed / uncursed / cursed.
`bcsign` is +1 blessed, 0 uncursed, -1 cursed.

## Healing

| Potion | HP healed | Max HP raised by (only when it would overheal) | Also |
|---|---|---|---|
| healing | `8 + d(4 + 2*bcsign, 4)`: B 8+6d4, U 8+4d4, C 8+2d4 | 1 (not when cursed) | cures blindness unless cursed; cures sickness only when blessed |
| extra healing | `16 + d(4 + 2*bcsign, 8)`: B 16+6d8, U 16+4d8, C 16+2d8 | B 5, U 2, C 0 | cures sickness unless cursed; cures blindness and hallucination; blessed also heals wounded legs |
| full healing | 400 (all) | B 8, U 4, C 0 | cures sickness unless cursed; cures blindness and hallucination; blessed restores one lost level |

Drinking healing at full HP is how to raise max HP with these potions.

## The rest

| Potion | Effect when drunk |
|---|---|
| gain level | gain one experience level (blessed: to a random point in the new level). Cursed: you rise through the ceiling to the level above ("You rise up, through the ceiling!") |
| gain ability | uncursed: +1 to one random attribute; blessed: +1 to all; cursed: nothing ("Ulch! That potion tasted foul!") |
| restore ability | restores lowered attributes (uncursed: one, blessed: all) and lost levels (uncursed: one, blessed: all); cursed: nothing |
| gain energy | max energy up by `d(3, 6)` blessed, `d(2, 6)` uncursed, and current energy by three times that; cursed lowers both by `d(1, 6)` and three times that |
| speed | very fast for `100 + 60*bcsign` to that +9 turns; unless cursed, also makes you intrinsically fast ("Your quickness feels very natural."); if your legs are wounded it only heals them |
| see invisible | see invisible for 750 to 849 turns; blessed has a chance (1 in 10 or better) to make it permanent; unless cursed cures blindness. Tastes like fruit juice, which is a different potion |
| invisibility | invisible for `d(6 - 3*bcsign, 100) + 100` turns; blessed makes it permanent 1 time in 30 (15 if already invisible); cursed also aggravates monsters. Shopkeepers will not let an invisible customer in |
| levitation | float for 10 to 149 turns (blessed: 250 to 299, and you can stop early with `>`); cursed: you float up, through the up stairs if you stand on them, else hit your head on the ceiling (`rnd(10)` damage, less with a helmet), and you cannot stop early. While levitating you cannot pick things up or go down stairs |
| monster detection | shows monsters on the level once; blessed instead gives monster detection for 100 to 199 turns |
| object detection | shows objects on the level |
| enlightenment | shows your attributes, Luck, intrinsics and more in a text window; blessed also +1 Int and Wis; cursed: nothing ("You have an uneasy feeling...") |
| sleeping | fall asleep for `25 - 12*bcsign` to that +9 turns unless you resist sleep or have free action |
| paralysis | frozen for `25 - 12*bcsign` to that +9 turns unless free action |
| blindness | blind for `250 - 125*bcsign` to that +199 turns |
| confusion | confused for `16 - 8*bcsign` to that +6 turns |
| hallucination | hallucinate for `600 - 300*bcsign` to that +199 turns |
| booze | unless blessed, confused for `d(2 + hunger state, 8)` turns (worse when hungry); heals 1 HP; `10 * (2 + bcsign)` nutrition; cursed: you also pass out for 1 to 15 turns |
| sickness | "This stuff tastes like poison." Uncursed or cursed: lose 3 to 6 points of a random attribute and `rnd(10)` HP (+5 if cursed), which can kill you at low HP; with poison resistance only 1 point and 1 or 2 HP. Blessed: 1 HP. Healers are unaffected |
| acid | `d(1 or 2, 8 or 4)` damage unless acid resistant; cures stoning |
| oil | unlit: "That was smooth!"; lit: burns your face |
| polymorph | you polymorph into a random monster ("You feel a little strange.") |
| fruit juice | nutrition (blessed more) |
| water | uncursed: nothing ("This tastes like water."); blessed (holy): cures sickness and lycanthropy for non-chaotic heroes, burns undead, demons and chaotic heroes; cursed (unholy): the reverse |

## Other ways to use potions

- Dipping (`#dip`) an object into a potion: holy water blesses it,
  unholy water curses it, uncursed water dilutes potions.
- Throwing a potion at a monster breaks it and the vapours affect both of
  you in some cases.
- Smelling the vapours when a potion breaks near you gives a hint of what
  it was.
