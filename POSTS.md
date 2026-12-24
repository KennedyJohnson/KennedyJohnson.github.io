# LinkedIn post queue

Working notes for project posts. Keep the numbers here in sync with each
project's README/backtest before posting.

## Posted

- **Will My Flight Be Delayed?** — probability, drivers, live scorecard.
- **Gopher X Metro** — live campus + Metro map, nearby departures, planner.

## Next: Twin Cities Home Assessment Check

**Hook:** “I checked my city's property assessments against what similar homes
actually sold for. In the Minneapolis single-family backtest the city's typical
error was 11.8%; an independent model got to 8.4%. The site now covers houses,
duplexes and condos in both Minneapolis and Saint Paul.”

Carousel:

1. The question: is the city's value in line with nearby sales?
2. The data: public parcel + five years of sales; no owner names.
3. The method: comparable sales, time adjustment, gradient-boosted estimate,
   conformal ranges; model never sees the city's values.
4. Backtest: trained before each January 2 valuation date, scored on later
   sales — 8.4% vs 11.8% typical error (2026 Minneapolis houses); 90% range covers ~90%.
5. Fairness: ratio study by price tier, not one citywide average.
6. The live tool + what I'd do next (condition data, appeal workflow).

Caveats to keep in the post: statistical estimate, not an appraisal or legal/tax
advice; not affiliated with the city or county.

## Alternative: the pipeline behind Gopher X Metro

Frame as part two of the Gopher post, not another map:

- 15-minute GTFS-Realtime collection, 3-year retention.
- Three LightGBM heads (typical delay, P(5+ late), P(early)).
- Daily retrain, browser-served models, live scorecard.
- Product → pipeline series.

## Skip for now

- **Movie recommender** — common demo; reads as a capstone repeat.
- **Rubik's / Creekside** — range pieces, weaker professional signal.
- **Local LLM** — differentiated but niche for a data-engineering audience.

## Before posting

- Re-record the demo against the current site; numbers on screen must match.
- Pull the latest backtest/metrics values from the repo, do not round up.
- Link the live site in the post; put the repo in the first comment.
- Add alt text; keep one chart or one short clip.
- Include the estimate/non-affiliation line where relevant.
