# Poster plan (24 × 36 in, portrait). NYU CDS Project Expo, Dec 7, 2026

The physical poster is printouts pasted on a board plus a little of Rachel's own writing. The digital draft in `poster.html` (Nov 23) is the reference for wording and numbers.

**The story in one line:** *No data on rush lines existed, so I built it from 155,470 Reddit comments with an AI reader I tested like a model. Then I predicted the line and beat a fair baseline on months the model never saw.*

Judges score on Data cleaning 8, Data processing 10, Visualization 7, Presentation 10, Results 7 and Creativity 8 (SPEC §1.1). Every piece below says which of those it earns.

---

## 1. Visuals, ranked by how much they help you win

| # | Visual | Why it wins points | Status | Print size |
|---|---|---|---|---|
| 1 | **The app: a show page** (prediction + "how the line builds" chart), with a **QR code** to the live site beside it | Results + Presentation. It's a working product that judges can try on their phones. This is the hook. | Screenshot to take after your UI edits; QR needs the Vercel link | Biggest: ~10 × 8 in, centered near the top |
| 2 | **Line error by month: model vs lookup table, locked months in pink** (`2_line_error_by_month.png`) | Data processing. It answers "is bias/overfitting accounted for?" in one picture: tested in time order, beats a baseline, locked months scored once (4.60 vs 5.67). | ✅ exists | ~10 × 5.6 in |
| 3 | **Pipeline diagram:** Reddit → AI reader → checked against hand labels → joined with other public sources (grosses, schedules, weather, ...) → two models → your chance → website | Creativity + Data processing. Shows the whole system at a glance; judges read this first. | 📝 to make | ~22 in wide strip, or a tall column |
| 4 | **Cleaning funnel:** 155,470 comments → 18,741 observations → 10,039 clean dated reports → 6,526 line points / 801 ticket days (`0_cleaning_funnel.png`, numbers to update) | Data cleaning (the exact rubric question: "what cleaning was done?") | ✅ exists, needs current numbers | ~7 × 7 in |
| 5 | **One real comment → what the AI pulled out**, as a before/after card | Creativity + Data cleaning. The most memorable thing on the poster; makes "LLM extraction" concrete. | 📝 to make (short quote, no username) | ~7 × 4 in |
| 6 | **How rush lines build** (median + middle half by hours before opening, `1_line_growth.png`) | Visualization: a clear relationship in the data that anyone gets in 2 seconds | ✅ exists (refresh with Nov 25 data) | ~7 × 4 in |
| 7 | **Busiest shows × day of week heatmap** (from Nerd stats) | Visualization. Eye-catching and relatable ("which show, which day?") | 📝 to export as a print image | ~7 × 6 in |
| 8 | **Testing every input by removing it** (`3_what_mattered.png`) | Data processing: feature selection done honestly (37 inputs tested, 14 kept) | ✅ exists | ~7 × 4.5 in |
| 9 | **Two ticket tests, two winners** (`4_tickets_two_tests.png`) | Data processing: reporting bias found and handled. Judges like honesty. | ✅ exists | ~7 × 4 in (optional if space is tight) |

**If you only have room for six:** 1, 2, 3, 4, 5, 6. Charts 7–9 are strong but say "more of the same" to a judge walking by.

## 2. Things that aren't printouts (these make it yours)

- **Headline + question** across the top: "Is it worth getting up at 6 am for a $40 Broadway ticket?" Big, and readable from 10 feet.
- **4 big number tiles:** 155K comments read · 15,102 rush reports · 4.60 vs 5.67 people (beats the baseline on locked months) · ~$3 total AI cost.
- **Your two paragraphs** (see §3).
- **A real rush trip.** If you rush on Dec 6, paste the ticket stub or a photo next to what the site predicted for that show and day (arrival time, chance). A real-world check is the one thing the "Results" criterion asks for that the poster doesn't have yet, and it's a great conversation starter. Leave an empty ~5 × 5 in slot for it.
- **Audience interaction (Presentation, 10 pts):** a small "Which show would you rush?" box with sticky dots, or "Scan the QR code and find your show". It gives you an opener with every judge.
- **"What I'd do next"**, 3 bullets: e.g. use TKTS once there's enough history, a weekly auto-update, real-trip reports from users.
- **Footer credits:** data sources. **The Times Square Alliance credit is required.** Code link: github.com/rachelchen24/broadway-rush.
- **Your name, NYU CDS, Project Expo 2026** in the corner.

## 3. Your writing (2 short paragraphs, your voice)

Write these yourself. Prompts to answer, ~60–80 words each:

1. **Why this exists:** your first rush (or the one that failed), what was frustrating about guessing, and the moment you realized no data existed. End on the question the project answers.
2. **What surprised me / what I learned:** pick 1–2. Ideas from your process:
   - most of the work was building the dataset;
   - an AI reader has to be tested like any model (the prompt fix that took precision from 67% to 80%);
   - a simple lookup table is hard to beat, and more inputs made it worse;
   - people only post ticket counts when they're small.

Everything else should be short labels and one-line captions under each chart (the caption = the takeaway, e.g. "Beat the baseline in all 3 locked months").

## 4. Layout sketch (3 columns, read top to bottom)

```
┌──────────────────────────────────────────────────────────────┐
│ BROADWAY RUSH         Is it worth getting up at 6 am...?  Name│
│ [155K comments] [15,102 reports] [4.60 vs 5.67] [~$3 AI]      │
├──────────────────────────────────────────────────────────────┤
│ (3) PIPELINE DIAGRAM: comments → AI → checks → models → app   │
├────────────────────┬────────────────────┬────────────────────┤
│ Paragraph 1 (why)  │ (1) THE APP        │ (2) LINE ERROR BY  │
│ (5) comment → data │     screenshot     │     MONTH (proof)  │
│ (4) cleaning funnel│     + QR code      │ (8) inputs tested  │
│                    │ (6) how lines build│ (9) ticket tests   │
│ (7) busiest heatmap│ Real trip slot     │ Paragraph 2 (learn)│
│                    │ "Which show?" dots │ What I'd do next   │
├────────────────────┴────────────────────┴────────────────────┤
│ Data sources · Times Square Alliance credit · code link       │
└──────────────────────────────────────────────────────────────┘
```

Left = data (cleaning points), middle = product + results, right = proof (processing points).

## 5. Printing notes

- The charts are 250 dpi PNGs, sharp up to about 10 in wide. For the big app screenshot I'll export at 2–3× resolution.
- Charts have the site's dark purple background. That's a lot of ink on a home printer, so a print shop (or NYU's) is safer. If you'd rather print at home, I can make light-background print versions; your call.
- Matte paper glares less under expo lights. Cut with a ruler and blade, and mount with spray adhesive or double-sided tape.

## 6. To finalize before printing

**You:**
1. **Pick the visuals**: OK the list above or change it.
2. **Finish your UI edits first** (Nerd stats, Rush board), then tell me so I take the site screenshots last.
3. **Commit, push and redeploy**, then send me the live link for the QR code.
4. **Decide the "data as of" date** for the poster numbers. I suggest **Nov 25**, the last Reddit refresh (15,102 reports). Model results (4.60 vs 5.67 etc.) are final and won't change.
5. **The Dec 6 rush** (optional): note your arrival time and spot in line.

**Me (once you say go):**
1. Regenerate charts 2, 4, 6, 8, 9 with the current numbers and an explicit "data through Nov 25" label.
2. Make the pipeline diagram (3), the comment → data card (5) and the heatmap print (7).
3. Make the QR code from your live link.
4. Take hi-res site screenshots after your UI edits.
5. Put everything in `presentation/print/`, sized for the slots above, plus a one-page checklist of what goes where.
6. Update `poster.html`'s numbers to match, so the digital version agrees with the printed one.
