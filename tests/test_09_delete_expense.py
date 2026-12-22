import pytest

from database.db import create_user, get_db
from database.queries import delete_expense, insert_expense

DEMO_USER = 1
ELECTRICITY_ID = 3  # 3rd seeded expense: ₹1,200 Bills


@pytest.fixture
def other_expense_id(temp_db):
    other_user = create_user("Other User", "other@example.com", "secret")
    return insert_expense(other_user, 999.0, "Shopping", "2026-04-04", "Not yours")


def exists(expense_id):
    conn = get_db()
    r = conn.execute("SELECT 1 FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    conn.close()
    return r is not None


# ------------------------------------------------------------------ #
# Query helper                                                        #
# ------------------------------------------------------------------ #

def test_delete_expense_own(temp_db):
    assert delete_expense(ELECTRICITY_ID, DEMO_USER) is True
    assert not exists(ELECTRICITY_ID)


def test_delete_expense_other_or_missing(other_expense_id):
    assert delete_expense(other_expense_id, DEMO_USER) is False
    assert delete_expense(9999, DEMO_USER) is False
    assert exists(other_expense_id)


# ------------------------------------------------------------------ #
# POST /expenses/<id>/delete                                          #
# ------------------------------------------------------------------ #

def test_delete_requires_login(client, temp_db):
    res = client.post(f"/expenses/{ELECTRICITY_ID}/delete")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]
    assert exists(ELECTRICITY_ID)


def test_delete_get_not_allowed(logged_in_client):
    assert logged_in_client.get(f"/expenses/{ELECTRICITY_ID}/delete").status_code == 405
    assert exists(ELECTRICITY_ID)


def test_delete_own(logged_in_client):
    res = logged_in_client.post(f"/expenses/{ELECTRICITY_ID}/delete")
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/profile")
    assert not exists(ELECTRICITY_ID)

    html = logged_in_client.get("/profile").get_data(as_text=True)
    assert "Expense deleted." in html
    assert "Electricity bill" not in html
    assert "₹2,600.00" in html  # 3,800 - 1,200


def test_delete_other_users_expense_404(logged_in_client, other_expense_id):
    assert logged_in_client.post(f"/expenses/{other_expense_id}/delete").status_code == 404
    assert exists(other_expense_id)


def test_delete_missing_404(logged_in_client):
    assert logged_in_client.post("/expenses/9999/delete").status_code == 404


def test_dashboard_has_delete_forms(logged_in_client):
    html = logged_in_client.get("/profile").get_data(as_text=True)
    for expense_id in range(1, 9):
        assert f'action="/expenses/{expense_id}/delete"' in html
    assert html.count("data-confirm=") == 8


def test_delete_everything_shows_empty_state(logged_in_client):
    for expense_id in range(1, 9):
        logged_in_client.post(f"/expenses/{expense_id}/delete")
    html = logged_in_client.get("/profile").get_data(as_text=True)
    assert "₹0.00" in html
    assert "No transactions yet." in html
