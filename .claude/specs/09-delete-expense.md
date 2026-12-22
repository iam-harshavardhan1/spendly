# Spec: Delete Expense

## Overview
Step 9 completes expense management by letting a logged-in user remove one of
their own expenses from the dashboard. Each transaction row gets a "Delete"
button next to "Edit". Because deleting changes data, it is a `POST` form, not
a link, so a page preload or a crawler can never delete anything by visiting a
URL. A browser confirm prompt ("Delete this expense? This can't be undone.")
guards against slips; the prompt is wired up in `main.js` through a
`data-confirm` attribute rather than an inline `onclick`. The server checks
ownership in SQL, exactly like Step 8.

## Depends on
- Step 3: Login / Logout (`session["user_id"]`)
- Step 7: Add Expense (`login_required`)
- Step 8: Edit Expense (row actions column, expense `id` in transactions)

## Routes
- `POST /expenses/<int:id>/delete` — delete the expense, redirect to `/profile` — logged-in, owner only

`GET` on this URL is no longer allowed (405). An id that doesn't exist or isn't
the user's returns 404.

## Database changes
No database changes.

## Templates
- **Modify:** `templates/profile.html` — a small `POST` form with a "Delete" button in each row's actions cell, carrying `data-confirm`

## Files to change
- `app.py` — real `delete_expense` view (POST only)
- `database/queries.py` — new `delete_expense(expense_id, user_id)` → `True` if a row was removed
- `templates/profile.html` — Delete button
- `static/js/main.js` — confirm prompt for any form with `data-confirm`
- `static/css/style.css` — danger hover colour for the Delete button
- `CLAUDE.md` — architecture note no longer calls the expense routes stubs

## Files to create
- `tests/test_09_delete_expense.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (unchanged here)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles and no inline JavaScript
- `DELETE ... WHERE id = ? AND user_id = ?` — one query does the ownership check and the delete
- Success flash: "Expense deleted."
- The confirm script is generic (`form[data-confirm]`) so later features can reuse it

## Tests to write
File: `tests/test_09_delete_expense.py`

| Case | Expected |
|---|---|
| `delete_expense` own | `True`, row gone |
| `delete_expense` other user's / missing | `False`, other row still there |
| POST logged out | 302 to `/login`, row still there |
| GET on the delete URL | 405 |
| POST own | 302 to `/profile`, row gone, success flash, totals drop |
| POST other user's / missing | 404, nothing deleted |
| Dashboard | each row has a POST delete form with `data-confirm` |
| Deleting every expense | dashboard shows the empty state, ₹0.00 |

## Definition of done
- [ ] Each transaction row has Edit and Delete
- [ ] Clicking Delete asks for confirmation; Cancel keeps the row
- [ ] Confirming on "Electricity bill" shows "Expense deleted." and total ₹2,600.00
- [ ] Visiting the delete URL in the address bar doesn't delete anything
- [ ] Another user's expense can't be deleted
- [ ] `pytest` passes
