import pytest

from database.db import create_user, get_db
from database.queries import get_expense_by_id, insert_expense, update_expense

DEMO_USER = 1
MOVIE_TICKETS_ID = 5  # 5th seeded expense: ₹500 Entertainment, 2026-04-06


@pytest.fixture
def other_expense_id(temp_db):
    """An expense that belongs to a second user."""
    other_user = create_user("Other User", "other@example.com", "secret")
    return insert_expense(other_user, 999.0, "Shopping", "2026-04-04", "Not yours")


def row(expense_id):
    conn = get_db()
    r = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    conn.close()
    return r


def edit_form(**overrides):
    form = {"amount": "650", "category": "Entertainment",
            "date": "2026-04-06", "description": "Movie tickets + popcorn"}
    form.update(overrides)
    return form


# ------------------------------------------------------------------ #
# Query helpers                                                       #
# ------------------------------------------------------------------ #

def test_get_expense_by_id_own(temp_db):
    assert get_expense_by_id(MOVIE_TICKETS_ID, DEMO_USER) == {
        "id": MOVIE_TICKETS_ID, "amount": 500.0, "category": "Entertainment",
        "date": "2026-04-06", "description": "Movie tickets",
    }


def test_get_expense_by_id_other_or_missing(other_expense_id):
    assert get_expense_by_id(other_expense_id, DEMO_USER) is None
    assert get_expense_by_id(9999, DEMO_USER) is None


def test_update_expense_own(temp_db):
    assert update_expense(MOVIE_TICKETS_ID, DEMO_USER, 650.0, "Entertainment", "2026-04-06", "x") is True
    assert row(MOVIE_TICKETS_ID)["amount"] == 650.0


def test_update_expense_other_user(other_expense_id):
    assert update_expense(other_expense_id, DEMO_USER, 1.0, "Food", "2026-04-01", "hacked") is False
    assert row(other_expense_id)["description"] == "Not yours"


# ------------------------------------------------------------------ #
# GET /expenses/<id>/edit                                             #
# ------------------------------------------------------------------ #

def test_edit_requires_login(client, temp_db):
    res = client.get(f"/expenses/{MOVIE_TICKETS_ID}/edit")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_edit_form_prefilled(logged_in_client):
    res = logged_in_client.get(f"/expenses/{MOVIE_TICKETS_ID}/edit")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert 'value="500"' in html
    assert '<option value="Entertainment" selected>' in html
    assert 'value="2026-04-06"' in html
    assert 'value="Movie tickets"' in html
    assert "Save changes" in html


def test_edit_other_users_expense_404(logged_in_client, other_expense_id):
    assert logged_in_client.get(f"/expenses/{other_expense_id}/edit").status_code == 404


def test_edit_missing_expense_404(logged_in_client):
    assert logged_in_client.get("/expenses/9999/edit").status_code == 404


# ------------------------------------------------------------------ #
# POST /expenses/<id>/edit                                            #
# ------------------------------------------------------------------ #

def test_edit_valid(logged_in_client):
    res = logged_in_client.post(f"/expenses/{MOVIE_TICKETS_ID}/edit", data=edit_form())
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/profile")
    assert row(MOVIE_TICKETS_ID)["amount"] == 650.0

    html = logged_in_client.get("/profile").get_data(as_text=True)
    assert "Expense updated." in html
    assert "Movie tickets + popcorn" in html
    assert "₹3,950.00" in html  # 3,800 - 500 + 650


def test_edit_invalid_leaves_row(logged_in_client):
    res = logged_in_client.post(f"/expenses/{MOVIE_TICKETS_ID}/edit",
                                data=edit_form(amount="-5", description="Keep typed"))
    assert res.status_code == 400
    assert 'value="Keep typed"' in res.get_data(as_text=True)
    assert row(MOVIE_TICKETS_ID)["amount"] == 500.0


def test_edit_post_other_users_expense_404(logged_in_client, other_expense_id):
    res = logged_in_client.post(f"/expenses/{other_expense_id}/edit", data=edit_form())
    assert res.status_code == 404
    assert row(other_expense_id)["amount"] == 999.0


def test_dashboard_has_edit_links(logged_in_client):
    html = logged_in_client.get("/profile").get_data(as_text=True)
    for expense_id in range(1, 9):
        assert f'href="/expenses/{expense_id}/edit"' in html
