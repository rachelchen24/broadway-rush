# Broadway Rush: presentation cheat sheet

**Pitch:** Rush seats are $40–50 vs $150+ full price, but you never know which box office is worth the 6 am trip. No dataset of rush lines existed, so I built one from Reddit and predicted, for each show and day, how long the line gets, how many rush tickets there are, your chance at each arrival time, and when to show up.

## Numbers to know cold
| | |
|---|---|
| Comments scanned → reports | **155,470 → 15,102** (only ~5.7% of comments held a report) |
| AI extraction cost | **$3.18** total (Claude Haiku, Batches API + caching, hard $8 cap in code) |
| Clean line counts the model trains on | **~6,700** across ~85 shows |
| Inputs tested → kept | **37 → 14** (line model) |
| Locked months, line miss | **4.60 people** vs 5.67 lookup (better in all 3 months) |
| Real lines inside 80% range | **87%** vs 63% lookup |
| Tickets, miss on stated counts | 8.9 model vs **4.1 lookup** → site shows the lookup's number |
| "Got one at #N": estimate ≥ N | **92%** model vs 75% lookup |
| "Always yes" baseline | **87%** of reported attempts got a ticket |

## How it works
1. **Line** — LightGBM (gradient-boosted trees): people in line at each time before opening. Most labels are real counts, so trees fit.
2. **Tickets** — Bayesian negative binomial (NumPyro). Most labels are bounds ("got one at #7" = at least 7; "sold out" + line count = at most), so it uses a **censored likelihood** instead of discarding them.
3. **Join (Monte Carlo)** — MCMC gives 1,200 posterior draws (4 chains × 300); each simulates that morning's ticket count. Chance = share of those 1,200 simulated mornings where your spot in line gets a ticket (line side computed exactly per draw, not sampled = less noise). Arrival time = latest time that still hits the target chance.

   *Say it:* "The chance of a ticket is a Monte Carlo estimate: 1,200 posterior draws each simulate that morning's tickets, and the chance is the share of those mornings where your spot gets one."

**Testing:** rolling backtest (each month predicted from earlier months only) · lookup-table baseline · drop-one input tests, kept only what beat month-to-month noise (|t| ≥ 2) · 3 months (Dec '25, Apr '26, Aug '26) **locked** until the end, scored once.

## Likely questions → short answers
- **Is Reddit reliable?** Self-reported, so I measured the AI extraction on 50 held-out human-reviewed comments: 94% right on report vs none, 83–95% on key fields. Checked every site's terms; skipped StubHub etc.
- **All 155K relevant?** No: that's what I *scanned*. The cleaning funnel shows every cut.
- **How did you clean?** A 2nd AI pass could only keep, fix or drop (never add), every change logged. Biggest catch: replies copying the parent's numbers. Re-extracting with more context scored *worse* (it invented reports), tested for 2¢ first.
- **Why not a yes/no classifier?** 87% of reported attempts are wins: "always yes" scores 87% knowing nothing. So I model line and tickets separately.
- **Why two models?** Different label shapes. Line and tickets barely correlate (0.09 within a show): different questions.
- **Overfitting?** Time-ordered tests, drop-one tests, locked months with no drop (4.53 dev → 4.60 locked). 14 inputs beat all 37.
- **What mattered?** Day of week (clear win) and recent line reports. Stars, holidays, subway, Times Square made it *worse*: too little data for extra inputs.
- **Why lose to lookup on tickets?** People post counts when they're small ("only 6!"), so stated counts favor guessing low. On "got one at #N" days the lookup was too low 25% of the time vs 8% for the model. So: lookup for the number, model for the chance.
- **Is the chance a real simulation?** Yes, Monte Carlo: 1,200 simulated mornings per show-day from the posterior. For each, the chance the line ahead of you is short enough is exact (negative binomial CDF), then averaged.
- **Did the Bayesian fit converge?** Worst R-hat 1.009, 0 divergences; code refuses to publish an unconverged fit.
- **Surprise?** Oh, Mary!, Mar 4 2026: 9 in line → 79 an hour and a half later. Looked fake; was a real $5 day. Never delete data because it looks weird. One-off special days are listed in a file and kept out of training.
- **More data?** Added 7 subreddits + BroadwayWorld: +66 line reports, scores didn't move. Stopped spending.
- **More time?** A live test (predictions saved *before* the rush), more ticket labels, learn tickets per person.

## Own the weak spots first
Ground truth is Reddit (wins over-posted) · tickets are the weak side (15 stated counts in locked months) · not yet checked on real trips · full predictions only for shows with an in-person line and enough reports.
