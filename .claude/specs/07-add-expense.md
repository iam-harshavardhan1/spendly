# Spec: Add Expense

## Overview
Step 7 lets a logged-in user record a new expense. The `/expenses/add` route is
currently a placeholder string; this step turns it into a real form page that
validates the input on the server, saves the row to `expenses` for the
signed-in user, and sends them back to the dashboard with a success message.
The form is built as a shared template so Step 8 (Edit Expense) can reuse it
instead of duplicating the markup, and the validation lives in one function
for the same reason.

## Depends on
- Step 1: Database setup (`expenses` table)
- Step 3: Login / Logout (`session["user_id"]`)
- Step 5: Backend routes for profile page (`database/queries.py`)
- Step 6: Date filter (profile page layout)

## Routes
- `GET /expenses/add` — show the empty form (date defaults to today) — logged-in
- `POST /expenses/add` — validate and save, then redirect to `/profile` — logged-in

Logged-out users are redirected to `/login` for both.

## Database changes
No database changes.

## Templates
- **Create:** `templates/expense_form.html` — shared add/edit form (amount,
  category select, date, description); title, button text and form action come
  from the route
- **Modify:** `templates/profile.html` — "+ Add expense" button in the header

## Files to change
- `app.py` — `login_required` decorator, `CATEGORIES` list, `validate_expense_form()`, real `add_expense` view
- `templates/profile.html` — add button
- `static/css/style.css` — form page and button styles

## Files to create
- `templates/expense_form.html`
- `tests/test_07_add_expense.py`
- `database/queries.py` gains `insert_expense(user_id, amount, category, date, description)` → new id

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (unchanged here)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- `user_id` always comes from the session, never from the form
- Validation (server side, all errors shown at once):
  - amount: required, a number, greater than 0, at most 10,00,000; stored rounded to 2 decimals
  - category: must be one of Food, Transport, Bills, Health, Entertainment, Shopping, Other
  - date: required, a real `YYYY-MM-DD` date, not in the future
  - description: optional, at most 200 characters, blank stored as NULL
- On a validation error the form is shown again with the user's values kept and
  a 400 status; nothing is written to the database
- Category values in the `<select>` match the badge classes already in `style.css`

## Tests to write
File: `tests/test_07_add_expense.py`

| Case | Expected |
|---|---|
| `insert_expense` helper | row saved for that user, returns new id |
| GET logged out | 302 to `/login` |
| GET logged in | 200, form with all 7 categories, today's date pre-filled |
| POST valid | 302 to `/profile`, row saved, success flash, shows on dashboard |
| POST amount 0 / negative / text | 400, error shown, nothing saved |
| POST unknown category | 400, nothing saved |
| POST future date / bad date | 400, nothing saved |
| POST 201-char description | 400 |
| POST blank description | saved with NULL description |
| POST with a forged `user_id` field | ignored, row belongs to the session user |

## Definition of done
- [ ] "+ Add expense" on the dashboard opens the form
- [ ] Saving ₹250 / Food / today / "Chai" returns to the dashboard with "Expense added." and the row at the top
- [ ] Total spent and category breakdown update straight away
- [ ] Bad input keeps what was typed and lists every problem
- [ ] Logged-out users can't reach the form
- [ ] `pytest` passes
