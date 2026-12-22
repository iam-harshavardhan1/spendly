from datetime import datetime

from database.db import get_db


def _date_filter(date_from=None, date_to=None):
    """Build the extra WHERE clause and params for an optional date range.

    Returns ("", []) when no dates are given, so callers behave exactly as
    before. Only fixed SQL text is returned; the dates go in params.
    """
    clause = ""
    params = []
    if date_from:
        clause += " AND date >= ?"
        params.append(date_from)
    if date_to:
        clause += " AND date <= ?"
        params.append(date_to)
    return clause, params


def get_user_by_id(user_id):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    name = row["name"]
    initials = "".join(w[0].upper() for w in name.split()[:2])
    member_since = datetime.strptime(
        row["created_at"][:10], "%Y-%m-%d"
    ).strftime("%B %Y")

    return {
        "name": name,
        "email": row["email"],
        "initials": initials,
        "member_since": member_since,
    }


def get_summary_stats(user_id, date_from=None, date_to=None):
    date_sql, date_params = _date_filter(date_from, date_to)
    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) as total, COUNT(*) as cnt
            FROM expenses
            WHERE user_id = ?""" + date_sql + """
            GROUP BY category
            ORDER BY total DESC
            """,
            (user_id, *date_params),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return {"total_spent": "₹0.00", "transaction_count": 0, "top_category": "—"}

    transaction_count = sum(row["cnt"] for row in rows)
    grand_total = sum(row["total"] for row in rows)
    top_category = rows[0]["category"]

    return {
        "total_spent": f"₹{grand_total:,.2f}",
        "transaction_count": transaction_count,
        "top_category": top_category,
    }


def get_recent_transactions(user_id, limit=10, date_from=None, date_to=None):
    date_sql, date_params = _date_filter(date_from, date_to)
    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT id, date, description, category, amount
            FROM expenses
            WHERE user_id = ?""" + date_sql + """
            ORDER BY date DESC, created_at DESC
            LIMIT ?
            """,
            (user_id, *date_params, limit),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    return [
        {
            "id": row["id"],
            "date": datetime.strptime(row["date"], "%Y-%m-%d").strftime("%d %b %Y"),
            "description": row["description"],
            "category": row["category"],
            "amount": f"₹{row['amount']:,.2f}",
        }
        for row in rows
    ]


def get_category_breakdown(user_id, date_from=None, date_to=None):
    date_sql, date_params = _date_filter(date_from, date_to)
    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT category, SUM(amount) as total
            FROM expenses
            WHERE user_id = ?""" + date_sql + """
            GROUP BY category
            ORDER BY total DESC
            """,
            (user_id, *date_params),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    grand_total = sum(row["total"] for row in rows)
    raw_pcts = [round(row["total"] / grand_total * 100) for row in rows]
    diff = 100 - sum(raw_pcts)
    raw_pcts[0] += diff  # absorb rounding remainder in largest category

    return [
        {
            "name": row["category"],
            "amount": f"₹{row['total']:,.2f}",
            "pct": pct,
        }
        for row, pct in zip(rows, raw_pcts)
    ]


def insert_expense(user_id, amount, category, date, description=None):
    """Save a new expense for user_id and return its id."""
    conn = get_db()
    try:
        cursor = conn.execute(
            """
            INSERT INTO expenses (user_id, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, amount, category, date, description),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_expense_by_id(expense_id, user_id):
    """Return one expense as raw values, or None if it isn't this user's."""
    conn = get_db()
    try:
        row = conn.execute(
            """
            SELECT id, amount, category, date, description
            FROM expenses
            WHERE id = ? AND user_id = ?
            """,
            (expense_id, user_id),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def update_expense(expense_id, user_id, amount, category, date, description=None):
    """Update one of the user's expenses. Returns True if a row changed."""
    conn = get_db()
    try:
        cursor = conn.execute(
            """
            UPDATE expenses
            SET amount = ?, category = ?, date = ?, description = ?
            WHERE id = ? AND user_id = ?
            """,
            (amount, category, date, description, expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()


def delete_expense(expense_id, user_id):
    """Delete one of the user's expenses. Returns True if a row was removed."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()
