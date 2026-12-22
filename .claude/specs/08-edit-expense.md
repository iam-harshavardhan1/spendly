# Spec: Edit Expense

## Overview
Step 8 lets a logged-in user fix a mistake in one of their own expenses. Each
row in the dashboard's transaction table gets an "Edit" link that opens the
shared expense form from Step 7, pre-filled with the saved values. Submitting
runs the same validation as adding and updates the row in place. Ownership is
checked in SQL on every read and write, so a user can never see or change
someone else's expense by guessing an id in the URL.

## Depends on
- Step 3: Login / Logout (`session["user_id"]`)
- Step 5: Backend routes for profile page
- Step 7: Add Expense (`expense_form.html`, `validate_expense_form`, `login_required`, `CATEGORIES`)

## Routes
- `GET /expenses/<int:id>/edit` — form pre-filled with the expense — logged-in, owner only
- `POST /expenses/<int:id>/edit` — validate and update, redirect to `/profile` — logged-in, owner only

An id that doesn't exist, or belongs to another user, returns 404 for both
(the same response either way, so ids can't be probed).

## Database changes
No database changes.

## Templates
- **Modify:** `templates/profile.html` — new last column in the transaction table with an "Edit" link per row
- **Reuse:** `templates/expense_form.html` — no structural change; title "Edit expense", button "Save changes"

## Files to change
- `app.py` — real `edit_expense` view
- `database/queries.py` — `get_recent_transactions` also returns `id`; new
  `get_expense_by_id(expense_id, user_id)` and `update_expense(expense_id, user_id, amount, category, date, description)`
- `templates/profile.html` — Edit link column
- `static/css/style.css` — row action link style

## Files to create
- `tests/test_08_edit_expense.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (unchanged here)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Every query filters by both `id` and `user_id` (`WHERE id = ? AND user_id = ?`)
- `get_expense_by_id` returns raw values (amount as a number, date as `YYYY-MM-DD`) so they drop straight into the form
- `update_expense` returns `True` only if a row was actually changed
- Reuse `validate_expense_form` — no second copy of the rules
- On a validation error the form is shown again with the user's new values and a 400 status; the saved row is unchanged

## Tests to write
File: `tests/test_08_edit_expense.py`

| Case | Expected |
|---|---|
| `get_expense_by_id` own expense | dict with raw values |
| `get_expense_by_id` other user's / missing | `None` |
| `update_expense` own / other user's | `True` / `False`, other user's row unchanged |
| GET logged out | 302 to `/login` |
| GET own expense | 200, values pre-filled, "Save changes" button |
| GET other user's / missing | 404 |
| POST valid | 302 to `/profile`, row updated, success flash |
| POST invalid | 400, row unchanged |
| POST to other user's expense | 404, row unchanged |
| Dashboard | every row has an Edit link to its own id |

## Definition of done
- [ ] Each transaction on the dashboard has an Edit link
- [ ] Changing "Movie tickets" from ₹500 to ₹650 shows "Expense updated." and the new total ₹3,950.00
- [ ] Bad input keeps what was typed and leaves the saved row alone
- [ ] Visiting `/expenses/<someone else's id>/edit` gives a 404
- [ ] `pytest` passes
