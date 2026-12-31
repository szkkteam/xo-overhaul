# Slice 6: what a campaign can afford (2026-12-22)

Question 10 of `docs/design/slice-6-spec.md`. A rough model, about ±50 %: data for prices and funding, assumptions for mission counts, salvage and payroll. Normal difficulty.

| $M, cumulative, low / mid / high | day 90 | day 150 | day 240 | day 300 |
|---|---|---|---|---|
| Income incl. start cash | 10 / 13 / 16 | 16 / 22 / 30 | 26 / 41 / 58 | 37 / 64 / 93 |
| Upkeep and salaries | 3.4 / 4.2 / 4.8 | 6.4 / 8 / 9.2 | 13 / 16 / 18 | 17 / 22 / 25 |
| Soldier gear, aircraft, bases, kept loot | 2.1 / 3.5 / 4.6 | 4.8 / 7.9 / 10 | 11 / 18 / 23 | 15 / 26 / 33 |
| **Left** | 4.5 / 4.9 / 6.5 | 4.3 / 6.3 / 10 | 2.4 / 7.2 / 16 | 4.2 / 16 / 34 |
| Hulls at the spec's prices | 10 / 11 / 15 | 7 / 11 / 17 | 3 / 8 / 14 | 4 / 12 / 20 |
| Hulls at the prices below | 5 / 6 / 8 | 5 / 7 / 11 | 3 / 7 / 13 | 4 / 11 / 19 |

Assumed: 60 % of "left" goes to machines, +25 % per hull for guns, plates and rebuilds. Missions flown (mid): 10 / 17 / 28 / 38.

**Coordinator's decision**
1. Prices: Hunter $400,000, Scimitar $500,000, Spiritwolf $450,000, Siege $700,000, Timberwolf $800,000, Enforcer $1,500,000. This replaces the "Price at least" column of section D.
2. The early brake is **build time**, not a higher price: the first Hunters should come one after the other (target about 2 by day 90, 4 by day 150).
3. Upkeep is no brake at vanilla's $5,000 a month (12 hulls = $60,000). It rises with the hull, through `Expense` on the strategy actor: Hunter 10,000 up to Enforcer 50,000. An armada of 12 then costs about as much as a second small base, and stays possible.
4. `SellPrice` of a hull at most half its price.

**Format facts:** `Expense` = monthly upkeep · `Cash` = price to hire or buy · UFO salvage = the `Cargo` slot of the alien aircraft profile · battlefield salvage = GC `RecoveredItems` · crash bounty = the override tagged `bounty` in the crash-site mission definition · start money 3,000,000 × `starting_funds` of the difficulty · region income per month = flat + (100 - panic) × variable (`FlatVariableIncomeModel.cs`).
