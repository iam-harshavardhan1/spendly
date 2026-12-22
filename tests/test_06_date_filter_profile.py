from database.queries import (
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
)

DEMO_USER = 1


# ------------------------------------------------------------------ #
# Query helpers with a date range                                     #
# ------------------------------------------------------------------ #

def test_stats_full_range(temp_db):
    stats = get_summary_stats(DEMO_USER, date_from="2026-04-01", date_to="2026-04-03")
    assert stats["transaction_count"] == 3
    assert stats["total_spent"] == "₹1,770.00"
    assert stats["top_category"] == "Bills"


def test_only_date_from(temp_db):
    rows = get_recent_transactions(DEMO_USER, date_from="2026-04-07")
    assert len(rows) == 3


def test_only_date_to(temp_db):
    rows = get_recent_transactions(DEMO_USER, date_to="2026-04-02")
    assert len(rows) == 2
    assert rows[0]["date"] == "02 Apr 2026"


def test_empty_range_returns_zeros(temp_db):
    args = dict(date_from="2025-01-01", date_to="2025-01-31")
    assert get_summary_stats(DEMO_USER, **args) == {
        "total_spent": "₹0.00", "transaction_count": 0, "top_category": "—"
    }
    assert get_recent_transactions(DEMO_USER, **args) == []
    assert get_category_breakdown(DEMO_USER, **args) == []


def test_filtered_breakdown_sums_to_100(temp_db):
    cats = get_category_breakdown(DEMO_USER, date_from="2026-04-05", date_to="2026-04-08")
    assert {c["name"] for c in cats} == {"Health", "Entertainment", "Shopping", "Other", "Food"}
    assert sum(c["pct"] for c in cats) == 100


def test_no_dates_matches_step_5(temp_db):
    assert get_summary_stats(DEMO_USER)["transaction_count"] == 8


# ------------------------------------------------------------------ #
# /profile route                                                      #
# ------------------------------------------------------------------ #

def test_profile_custom_range(logged_in_client):
    res = logged_in_client.get("/profile?from=2026-04-01&to=2026-04-03")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "₹1,770.00" in html
    assert "Electricity bill" in html
    assert "Movie tickets" not in html
    assert "01 Apr 2026 – 03 Apr 2026" in html


def test_profile_invalid_date_is_ignored(logged_in_client):
    res = logged_in_client.get("/profile?from=not-a-date")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "₹3,800.00" in html
    assert "All Time" in html


def test_profile_from_after_to_falls_back(logged_in_client):
    res = logged_in_client.get("/profile?from=2026-04-08&to=2026-04-01")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "Start date must be on or before end date" in html
    assert "₹3,800.00" in html


def test_profile_shows_presets(logged_in_client):
    html = logged_in_client.get("/profile").get_data(as_text=True)
    for label in ("This Month", "Last 3 Months", "Last 6 Months", "All Time"):
        assert label in html


def test_profile_requires_login(client, temp_db):
    res = client.get("/profile?from=2026-04-01")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]
