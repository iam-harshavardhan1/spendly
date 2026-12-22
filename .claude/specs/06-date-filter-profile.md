# Spec: Date Filter on Profile

## Overview
Step 6 lets a logged-in user narrow the profile dashboard to a period of time.
Right now the summary stats, recent transactions and category breakdown always
cover every expense the user has ever logged. This step adds an optional date
range, passed as query-string parameters on `GET /profile`, and applies it to
all three sections at once so the numbers on the page always agree with each
other. A filter bar above the stats row offers four quick presets (This Month,
Last 3 Months, Last 6 Months, All Time) and a custom range with two date inputs.

## Depends on
- Step 1: Database setup
- Step 3: Login / Logout (`session["user_id"]`)
- Step 5: Backend routes for profile page (`database/queries.py` helpers)

## Routes
No new routes. `GET /profile` — logged-in — now reads two optional query parameters:
- `from` — `YYYY-MM-DD`, inclusive start date
- `to` — `YYYY-MM-DD`, inclusive end date

Rules for the parameters:
- Either one may be given on its own (open-ended range).
- A value that is not a real `YYYY-MM-DD` date is ignored.
- If `from` is later than `to`, the filter is dropped, the page shows all time,
  and an error flash explains why.

## Database changes
No database changes. `expenses.date` is already stored as `YYYY-MM-DD` text, so
string comparison with `>=` / `<=` sorts correctly.

## Templates
- **Modify:** `templates/profile.html`
  - Add a filter bar between the header and the stats row
  - Preset links; the active preset (or "Custom") is highlighted
  - A small GET form with `from` / `to` date inputs and an Apply button
  - A "Showing: <label>" line so the user always knows which period is on screen
  - Empty-state text changes to "No transactions in this period." when a filter is active

## Files to change
- `app.py` — parse and validate the dates, build the preset links, pass the range to every query helper
- `database/queries.py` — `get_summary_stats`, `get_recent_transactions`,
  `get_category_breakdown` accept optional `date_from` / `date_to`
- `templates/profile.html` — filter bar
- `static/css/style.css` — filter bar styles
- `tests/conftest.py` — shared temporary-database fixture for route tests

## Files to create
- `tests/test_06_date_filter_profile.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only — the date clause is built from fixed SQL pieces, values go in params
- Passwords hashed with werkzeug (unchanged here)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles (the existing category bar width is the one exception)
- One private helper builds the date clause so the three queries can't drift apart
- Calling the helpers with no dates must behave exactly like Step 5 (existing tests keep passing)
- Presets are calculated from today's date:
  - This Month → 1st of this month to today
  - Last 3 Months → 1st of the month two months ago to today
  - Last 6 Months → 1st of the month five months ago to today
  - All Time → no parameters

## Tests to write
File: `tests/test_06_date_filter_profile.py`

| Area | Case | Expected |
|---|---|---|
| query helpers | range covering 01–03 Apr 2026 | 3 transactions, total ₹1,770.00, top category Bills |
| query helpers | only `date_from` = 2026-04-07 | 3 transactions |
| query helpers | only `date_to` = 2026-04-02 | 2 transactions |
| query helpers | range with no expenses | zeros and empty lists, no error |
| query helpers | filtered breakdown | percentages still sum to 100 |
| route | `/profile?from=2026-04-01&to=2026-04-03` | 200, shows ₹1,770.00, hides "Movie tickets" |
| route | invalid date text | ignored, all 8 expenses shown |
| route | `from` after `to` | all time shown + error flash |
| route | logged out | 302 to `/login` |

## Definition of done
- [ ] `/profile` with no parameters looks and behaves exactly as before
- [ ] Clicking each preset updates stats, transactions and categories together
- [ ] A custom range of 2026-04-01 → 2026-04-03 for the demo user shows 3 transactions totalling ₹1,770.00
- [ ] The active preset is highlighted and the "Showing" line names the period
- [ ] A garbage date in the URL doesn't crash the page
- [ ] `from` later than `to` shows a clear error and falls back to all time
- [ ] `pytest` passes
