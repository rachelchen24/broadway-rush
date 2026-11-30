# Every input we tested, and why it was kept or cut

Printable version: `presentation/print/12_decisions_table.png` (page 13 of the PDF). Numbers come from `process.md` (Nov 17–23, 2026) and `data/processed/backtest_*`.

## How each input was judged

- **Rolling backtest.** Each of 9 test months (Nov 2025 – Oct 2026, minus the locked ones) is predicted by a model trained only on earlier months. Nothing from the future leaks in.
- **Identical reports.** Every version is scored on the same 1,693 line counts and 41 stated ticket counts, so differences come from the model, not from which reports happened to be scored.
- **Drop-one test.** Start from all 37 line inputs (average miss 4.68 people). Remove one group, refit all 9 months and re-score. If the error goes **up** without the group, it was helping.
- **Noise check.** A difference counts as real only if it beats month-to-month noise (|t| ≥ 2 across the 9 months) and shows up in most months, not one lucky month.
- **Baseline.** Everything is compared with a per-show lookup table (each show's typical line by hour), a simple, honest benchmark.
- **Locked months.** Dec 2025, Apr 2026 and Aug 2026 were never looked at while choosing. They were scored once, at the very end: **4.60 vs 5.67 people** (model vs lookup), better in all 3 months and no worse than the test months (4.53). So the choices weren't tuned to luck.

## Line model: kept (14 inputs)

| Input | What it is | Why it stayed |
|---|---|---|
| Hours before opening | when the line count was taken | the shape of the morning; the core input |
| Which show | a code per show | removing it scored slightly better (−0.08) but within noise (t = −1.0); kept so each show keeps its own level |
| Day of the week | Mon–Sun | **the one clear win:** +0.13 people worse without it, worse in 7 of 9 months (t = 2.45) |
| Recent line reports (2) | the show's typical line in recent weeks, plus a flag when there are few reports | +0.06 worse without it, 6 of 9 months |
| Grosses (2) | % of seats sold and average ticket price, last week | +0.02 worse without; a demand signal |
| Schedule (3) | two shows today, how many shows play, how many rush shows play | +0.02 worse without; competition for the same rushers |
| Show facts (3) | play or musical, seat count, weeks since first report | within noise alone, but the best set needed it |
| NYU calendar (1) | classes, finals or break | within noise alone; NYU + show facts + schedule together gave the best set (4.61 vs 4.68 for 7 inputs) |

## Line model: cut (23 inputs)

| Input | What it is | Why it went |
|---|---|---|
| Subway riders + season (4) | MTA Midtown ridership vs last year, tourist and attendance season indexes | **clearly worse with it:** −0.08 (t = −2.25) |
| Previews / days since opening (2) | from weekly grosses | **clearly worse with it:** −0.05 (t = −3.36), only 2 of 9 months better |
| Holidays and events (6) | school breaks, federal holidays, Thanksgiving, Christmas–New Year, Broadway Week, Tonys | **clearly worse with it:** −0.04 (t = −2.49), only 1 of 9 months better |
| Star casting (6) | stars in the cast, their Wikipedia page views, final 2 weeks, star leaving, limited run, cast change | −0.04 without; within noise |
| TKTS board (1) | share of the last 14 days on the discount board | −0.03 without; the board's history is patchy |
| Times Square traffic (4) | pedestrian counts vs last year, hotel occupancy (Times Square Alliance) | −0.02 without; within noise |
| Weather (3) | feels-like temperature, rain and snow, 7–10 am | a best-case test using the real weather added nothing (4.73 either way), and no past forecasts existed for a fair test |

**Why cutting helps:** with about 6,500 line points across 85 shows, every extra input is another chance for the trees to chase noise. The lean 14 scored 4.52 vs 4.58 for all 37 on identical reports.

## Ticket model and other choices

| Choice | What was tried | Result |
|---|---|---|
| Ticket inputs | the original 4 (weekend, % seats sold, seats, musical) vs 4 more (two-show day, stars, star leaving, TKTS) | the extras didn't help (11.8 vs 11.1 tickets off); kept the original 4 |
| Tickets per person | 1.0, 1.4 or 1.8 tickets per person in line | 1.0 best; more only added error |
| Special days | removed galas, opening nights and one-off events | ticket error 15.3 → 11.7 |
| Sold-out clues | "sold out at T" + a line count within 2 h before = at most that many tickets (26 days) | ticket error −11% (11.1 → 9.9), better in 7 of 8 months (t = −3.17) |
| Tree settings | 7 variations of leaves, minimum data per leaf, L2 and learning rate | all within noise (4.59–4.62); kept the defaults instead of picking a lucky one |
| Ticket number shown on the site | model vs lookup table | the lookup is closer on stated counts (5.2 vs 9.9; locked months 4.1 vs 8.9), so the site shows it; the model is right more often on "got one at #N" days (92% vs 75%) and still drives the chance |

## What makes this rigorous (one-liners for the poster)

- 37 inputs tested one group at a time, on identical reports, in time order.
- Kept only what beat month-to-month noise; cut what made it worse, even if it sounded smart (stars, holidays, tourism).
- 3 months locked away until the end and scored once, with no drop in accuracy.
- Always compared against a simple baseline, and the site uses the baseline where it wins.
