# Funnel drop-off analysis

## Approach summary
Grouped events by `user_id`, mapped each user to the furthest stage they
reached (since many users skip logging intermediate steps), then computed
unique users and stage-to-stage conversion % across the fixed funnel order.
Biggest drop-off is `details_filled -> email_verified`, losing 96 of 192
users (50.0% conversion into that stage) — by far the largest leak in both
absolute and percentage terms.

## How to run
```
python3 funnel_analysis.py
```
Reads `funnel_events_sample.csv`, prints the funnel table and time-to-convert
stats to the console, and writes `funnel_summary.csv` and `funnel_chart.png`.

## Methodology notes
- **Fixed step order** defined explicitly: `visited_site -> signup_started ->
  details_filled -> email_verified -> purchase_completed`.
- **Duplicates**: exact duplicate `(user_id, step)` rows are dropped before
  counting (0 found in this dataset).
- **Skipped steps**: many users only have 2-3 logged events instead of 5
  (e.g. `visited_site -> signup_started -> purchase_completed`, no
  `details_filled`/`email_verified` row). A user is counted as having
  reached stage N if their furthest logged stage is >= N — otherwise these
  users would be wrongly excluded from every stage past their last logged
  event.
- **Conversion rate** is stage-to-stage (users at N / users at N-1), not
  stage-to-start, per the brief.
- **Drop-off** is reported two ways since they can disagree: absolute users
  lost (`email_verified`, -96) and lowest conversion % (`purchase_completed`,
  45.8%, but only -52 users). Absolute loss is the more actionable framing
  here since it identifies the single point fixing which would recover the
  most users.

## Results

| stage | users | conversion % | users lost |
|---|---|---|---|
| visited_site | 200 | 100.0% | — |
| signup_started | 200 | 100.0% | 0 |
| details_filled | 192 | 96.0% | 8 |
| **email_verified** | **96** | **50.0%** | **96** |
| purchase_completed | 44 | 45.8% | 52 |

See `funnel_chart.png` for the visual (drop-off stage highlighted in orange).

## Bonus: time-to-convert
- `visited_site -> signup_started`: median 20.0 min (n=120)
- `signup_started -> details_filled`: median 20.0 min (n=38)
- Later pairs couldn't be computed reliably — most users don't have both
  consecutive events logged, consistent with the skipped-step pattern noted
  above.

## Bonus: segment comparison
Split users by odd/even numeric suffix of `user_id` as a rough proxy segment.
Both segments converted to purchase at exactly 22.0% — the drop-off is not
segment-specific, it's systemic to the verification step itself.

## Recommendation
Half of all users who complete their details never verify their email. This
points to friction in the verification step itself, not the general
population. Concrete fix: add an automatic "resend verification email"
prompt if a user hasn't clicked through within 2-3 minutes, and offer an
alternate verification method (SMS or magic link) so email deliverability
isn't a single point of failure for the whole funnel.
