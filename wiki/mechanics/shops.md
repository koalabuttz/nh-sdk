# Shops and prices

Read from `src/shk.c` (`getprice`, `get_cost`, `set_cost`,
`oid_price_adjustment`, `u_entered_shop`, `sellobj`), NetHack 5.0. Base
costs are in the `items/*-data.md` pages, which also group magic items by
base cost.

## Getting in

- A shopkeeper blocks the door if you carry a pick-axe or dwarvish mattock
  ("Will you please leave your pick-axe outside?") or ride a steed. Drop
  the tool outside the door first.
- Inside, everything on the floor belongs to the shopkeeper. Picking an
  item up adds it to your bill; `p` pays. Leaving the shop with unpaid
  items, digging out, or using or eating unpaid items angers the
  shopkeeper, who is a strong fighter far beyond an early character.
  Eating shop food bills you for it ("You owe ... for it!").
- `Iu` lists your unpaid items and `Ix` the used-up ones you owe for (the
  `I` command, `src/invent.c`).

## What you pay when buying (`get_cost`)

Start from the base cost. Weapons and armour add 10 per point of positive
enchantment; food costs 2 to 4 times more while you are Hungry or worse
(`getprice`). Then multiply:

| Condition | Factor |
|---|---|
| The item type is not identified, and the shopkeeper decides to overcharge for this item (1 item in 4, fixed per item: `o_id % 4 == 0`) | x 4/3 |
| Wearing a dunce cap, or a Tourist below XL 15, or a shirt visible with no body armour and no cloak | x 4/3 |
| Charisma 19 or more | x 1/2 |
| Charisma 18 | x 2/3 |
| Charisma 16-17 | x 3/4 |
| Charisma 11-15 | x 1 |
| Charisma 8-10 | x 4/3 |
| Charisma 6-7 | x 3/2 |
| Charisma 5 or less | x 2 |
| Angry shopkeeper | + 1/3 more |

All factors are applied together, rounded to the nearest gold piece.
Unidentified glass "gems" are priced as a real gem of that colour.

## Price identification

Because unidentified items of one appearance share a base cost, a price
narrows down what an item is. For a given item you will see one of two
prices: the normal one and the 4/3 surcharge. Work out your own Charisma
factor, divide the quoted price by it, and compare with the base costs.

Example with Charisma 11 (factor 1): an unidentified scroll offered at 20
or 27 gold (20 x 4/3, rounded) is identify; at 100 or 133 it is one of the
scrolls with base cost 100.

## What you get when selling (`set_cost`)

- Drop the item in the shop; the shopkeeper asks "... offers N gold pieces
  for your <item>. Sell it?" (`y`, `n`, or `a` for all).
- The offer is half the base cost (a third if you wear a dunce cap, are a
  low-level Tourist or show a shirt), and for unidentified items one
  shopkeeper in four (by its id) offers 3/4 of that. Charisma does not
  matter when selling.
- Unidentified gems sell for a pittance whatever they are.
- A shopkeeper only buys what the shop deals in, and only while it has
  gold.

## Other shop facts

- Shop types and what they stock: `src/shknam.c` `shtypes`.
- The shopkeeper fixes the wall or door you dig through and bills you.
