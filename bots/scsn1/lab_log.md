# scsn1 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:

## Life 1, seed 101
- Wrote lib.py (auto-explore + dive bot). Reached Dlvl4 by T398, XL3.
- Died T498 to an iguana at Dlvl4: SELF, my monster-detection charset omitted ':' so the bot never fought back; prayer at T464 did not save (alignment 0 Valkyrie). Cost 1 life, ~3 runs.
- INTERFACE: char creation took 3 runs (gender menu skipped for Valkyrie).

## Life 2, seed 102
- Dived to Dlvl4 by T234, then stuck there until death T2711 (iguana while Fainting). Never found '>' on Dlvl4: SELF, explorer wandered/re-walked corridors (cleared visited after each search) and 59 searches of 15 turns wasted ~1000 turns. Cost ~8 runs, ~2400 turns.
- GAME: Valkyrie starts with one food ration; Hungry ~T750 (ate), Hungry again ~T1550; fainting from hunger killed me. SELF: loop of "eat" with no food spun (fixed). Cost 2 runs.
- GAME: prayer at Weak worked (T1647).

## Life 3, seed 103
- Died T3041 Dlvl1 XL2 (fainted from hunger + jackal). SELF: explorer BFS treated monster letters as walls (blocked frontier), then 100+ searches. 3000 turns on Dlvl 1. ~6 runs.

## Life 4, seed 104
- Starved T3747 on Dlvl3 XL1. SELF: searched wrong spots (visited-radius bug fixed mid-life; lit-room walls never candidates until late). Hidden door in bottom wall of the stair room found only at T3700. GAME: levels with hidden doors cost 1500+ turns. Valkyrie food: 1 ration, prayer once ~T1650; starving by T~3700 without corpses. ~6 runs.

## Life 5, seed 105
- Abandoned T3491 at Dlvl1 (Fainting). SELF: start room's only exit had a remembered-unseen 'I' marker; travel refused, 205 searches. Added own BFS walker with F-attack on 'I'. ~3 runs.

## Life 6, seed 106
- Died T574 Dlvl4 XL4: meleed a floating eye (paralysed) then werejackal. SELF/GAME: never melee blue 'e'. Fast dive (Dlvl4 by T354) with the new walker. 

## Life 7, seed 107
- Died T227 Dlvl5 XL1 to a giant bat (dived with 16 HP; prayer failed at alignment 0). SELF: diving at XL1. Fix: need XL>=Dlvl before descending (unless 600 turns on level), rest to 80% HP first. 

## Life 8, seed 108
- Died T2715 Dlvl5 (Gnomish Mines, XL4), fainted from hunger and a gnome killed me. SELF: ~2000 turns burnt on Dlvl4 (XL>=Dlvl rule + 200+ searches). GAME: hunger is the real clock for a 5000-turn life: 1 food ration, so eat every corpse. ~4 runs.

## Life 9, seed 109
- T4900 alive-ish at Dlvl7 XL5 (cap reached next). Spent T~500-4300 on Dlvl3: 349 'fight' steps against a statue of a coyote (SELF/INTERFACE: statues drawn as monster letters; Fact.STATUE exists, I forgot it), plus hidden-exit searching. After fix, Dlvl3->7 took only 200 turns. ~5 runs, ~3000 turns.

## Life 10, seed 110
- Fainted/starved at T3482 Dlvl3 XL3: stuck on Dlvl3 from T474 (170 searches). SELF: no way found to locate hidden exits quickly; ~3 runs, 3000 turns.

## Life 11, seed 111
- Killed by a goblin + jackal at T171 Dlvl2 XL1 (HP16, prayer at T171 did not save). GAME: early game melee is risky at 16 HP. 2 runs.

## Life 12, seed 112
- Died T680 Dlvl7 XL4 (giant ant + zombie). Pure dive reached Dlvl7 in 600 turns. Added: flee down '>' when HP<50% and '>' known; XL gating removed. 2 runs.

## Life 13, seed 113
- Died T2722 Dlvl5 XL6 (HP71): fainted from hunger again, cave spiders finished. Dlvl 5 reached only T703 then 2000 turns stuck (119 searches). Added food scan (look at '%' items, pick up rations) and broader corpse eating. 2 runs.

## Life 14, seed 114
- Died T402 Dlvl5 XL4 to a gnome queen in a throne room; prayer (HP<1/7) again did not protect (no shimmering light). 2 runs.

## Life 15, seed 115
- Died T1591 Dlvl6 (Minetown, Gnomish Mines) XL5 to a werejackal + summoned jackals in a shop area. Dlvl2 took until T383 (slow level). Explore/door count high (113 door steps: locked doors). 2 runs.

## Life 16, seed 116
- Died ~T1400 Dlvl8 XL5 (giant beetle, gnomish wizard) in Gnomish Mines (passed a temple priest, Minetown). Best life so far. 2 runs.

## Life 17, seed 117
- Died ~T2200 Dlvl8 XL5 to rothes (Dlvl 1-4 took 1243 turns). 2 runs.

## Life 18, seed 118
- Died T3403 Dlvl3 XL4 (giant rat/hobgoblin) after ~3000 turns stuck on Dlvl3 (hidden exit; 159 searches). Boulders ('`') in corridors may have been involved. 2 runs.

## Life 19, seed 119
- Died T1552 Dlvl8 XL4 to a giant ant. Food pickup worked (5 pickups, rations from floor). Dlvl8 in 1085 turns. 2 runs.

## Life 20, seed 120
- Abandoned T2522 Dlvl3 XL5: trapped in a corridor between two floating eyes ('e' both sides; I never melee them). SELF: 931 failed travel steps. Threw dagger+spear (t b l): dagger hit but did not kill, spear missed; left me weaponless. GAME: Valkyrie here starts with +1 spear and one dagger. ~4 runs.

## Life 21, seed 121
- Died T333 Gnomish Mines Dlvl6 XL4 to gnome pack (fell Dlvl4->6 quickly). 2 runs.

## Life 22, seed 122
- Died T391 Mines Dlvl4 XL1 to gnomes with daggers (dived with 16 HP). Re-enabled XL gate (depth+1)//2. 2 runs.

## Life 23, seed 123
- Died T961 Dlvl7 XL3 to a Mordor orc. 2 runs.

## Life 24, seed 124
- Died T2482 Dlvl6 (Minetown, shop) XL4: 829 'door' steps because bot treated shop '+' spellbooks as doors (SELF; fixed with wall-neighbour test); then a yellow light blinded me and a wand killed me. 3 runs.

## Life 25, seed 125
- Died T756 Dlvl6 (Minetown) XL5: attacked a peaceful watchman (my walk() used the F prefix, which skips the peaceful confirm; also fight() treated '@' as hostile) and the watch killed me. SELF. Fixed: never F-attack letters, ignore '@'. 2 runs.

## Life 26, seed 126
- Died T358 Mines Dlvl4 XL2 to unseen monsters in the dark. 2 runs.

## Life 27, seed 127
- Died T2917 Mines Dlvl5 XL6 (HP65): fainted from hunger despite 3 food pickups (eat() picks first offered letter; maybe a tin), werejackal finished. 2 runs.
- Stopped after this: the next `nhsdk start ... --seed 128` command was denied by the permission classifier, so I did not continue.
