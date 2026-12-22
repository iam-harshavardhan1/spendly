# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Activate virtual environment (Windows Git Bash)
source venv/Scripts/activate

# Install dependencies
pip install -r requirements.txt

# Run the development server (http://localhost:5001, debug mode on)
python app.py

# Run tests
pytest
pytest -v                        # verbose
pytest tests/test_file.py        # single file
```

## Architecture
**Spendly** is a personal expense tracker built with Flask + SQLite + Jinja2 + vanilla JS.

All routes are defined in `app.py` (single file). The app has landing, auth, terms and privacy pages, a `/profile` dashboard with a date-range filter, and full expense CRUD (`/expenses/add`, `/expenses/<id>/edit`, `POST /expenses/<id>/delete`). Feature specs live in `.claude/specs/`.

**Key files:**
- `app.py` — Flask app, all routes, `login_required` and expense form validation
- `database/db.py` — SQLite connection, schema, user creation and demo seed data
- `database/queries.py` — query helpers for the dashboard and expense CRUD (every expense query filters by `user_id`)
- `templates/expense_form.html` — shared add/edit expense form
- `templates/base.html` — master Jinja2 template (blocks: `title`, `head`, `content`, `scripts`)
- `static/css/style.css` — design system using CSS custom properties (`--ink-*`, `--accent`, `--accent-2`, `--paper-*`)
- `static/js/main.js` — YouTube modal on the landing page; confirm prompt for `form[data-confirm]`

**Data flow (planned):** User registers/logs in → Flask validates + stores in SQLite → authenticated routes unlock expense CRUD → expenses stored and filtered by category/date.

**Currency:** Indian Rupee (₹).

**Database:** SQLite file `spendly.db` in the project root, created and seeded with the demo user (demo@spendly.com / demo123) on first run. Connections use `sqlite3.Row` and have foreign keys enabled.

**Tests:** `tests/conftest.py` has a `temp_db` fixture (fresh seeded database per test) and `logged_in_client` (signed in as the demo user), so tests never touch `spendly.db`.
