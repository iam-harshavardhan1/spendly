from datetime import date, timedelta

import pytest

from database.db import get_db
from database.queries import insert_expense

TODAY = date.today().isoformat()


def valid_form(**overrides):
    form = {"amount": "250", "category": "Food", "date": TODAY, "description": "Chai"}
    form.update(overrides)
    return form


def expense_count():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    conn.close()
    return count


def last_expense():
    conn = get_db()
    row = conn.execute("SELECT * FROM expenses ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return row


# ------------------------------------------------------------------ #
# Query helper                                                        #
# ------------------------------------------------------------------ #

def test_insert_expense_saves_row(temp_db):
    new_id = insert_expense(1, 99.5, "Transport", "2026-04-10", "Auto")
    row = last_expense()
    assert row["id"] == new_id
    assert (row["user_id"], row["amount"], row["category"]) == (1, 99.5, "Transport")
    assert (row["date"], row["description"]) == ("2026-04-10", "Auto")


# ------------------------------------------------------------------ #
# GET /expenses/add                                                   #
# ------------------------------------------------------------------ #

def test_add_form_requires_login(client, temp_db):
    res = client.get("/expenses/add")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_add_form_renders(logged_in_client):
    res = logged_in_client.get("/expenses/add")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    for cat in ("Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"):
        assert f'value="{cat}"' in html
    assert f'value="{TODAY}"' in html


def test_profile_links_to_add_form(logged_in_client):
    html = logged_in_client.get("/profile").get_data(as_text=True)
    assert 'href="/expenses/add"' in html


# ------------------------------------------------------------------ #
# POST /expenses/add                                                  #
# ------------------------------------------------------------------ #

def test_add_valid_expense(logged_in_client):
    before = expense_count()
    res = logged_in_client.post("/expenses/add", data=valid_form())
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/profile")
    assert expense_count() == before + 1

    row = last_expense()
    assert (row["user_id"], row["amount"], row["category"]) == (1, 250.0, "Food")

    html = logged_in_client.get("/profile").get_data(as_text=True)
    assert "Expense added." in html
    assert "Chai" in html
    assert "₹4,050.00" in html  # 3,800 seed + 250


@pytest.mark.parametrize("amount", ["0", "-50", "abc", "", "nan", "2000000"])
def test_add_rejects_bad_amount(logged_in_client, amount):
    before = expense_count()
    res = logged_in_client.post("/expenses/add", data=valid_form(amount=amount))
    assert res.status_code == 400
    assert expense_count() == before


def test_add_rejects_unknown_category(logged_in_client):
    res = logged_in_client.post("/expenses/add", data=valid_form(category="Crypto"))
    assert res.status_code == 400
    assert "choose a category" in res.get_data(as_text=True)


@pytest.mark.parametrize("bad_date", [
    (date.today() + timedelta(days=1)).isoformat(),
    "2026-02-30",
    "yesterday",
    "",
])
def test_add_rejects_bad_date(logged_in_client, bad_date):
    before = expense_count()
    res = logged_in_client.post("/expenses/add", data=valid_form(date=bad_date))
    assert res.status_code == 400
    assert expense_count() == before


def test_add_rejects_long_description(logged_in_client):
    res = logged_in_client.post("/expenses/add", data=valid_form(description="x" * 201))
    assert res.status_code == 400


def test_add_keeps_values_on_error(logged_in_client):
    res = logged_in_client.post("/expenses/add", data=valid_form(amount="-1", description="Keep me"))
    html = res.get_data(as_text=True)
    assert 'value="Keep me"' in html
    assert '<option value="Food" selected>' in html


def test_add_blank_description_stored_as_null(logged_in_client):
    logged_in_client.post("/expenses/add", data=valid_form(description="   "))
    assert last_expense()["description"] is None


def test_add_ignores_forged_user_id(logged_in_client):
    logged_in_client.post("/expenses/add", data=valid_form(user_id="999"))
    assert last_expense()["user_id"] == 1


def test_add_rounds_amount(logged_in_client):
    logged_in_client.post("/expenses/add", data=valid_form(amount="10.555"))
    assert last_expense()["amount"] == 10.56
