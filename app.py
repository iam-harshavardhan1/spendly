import sqlite3
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db
from database.queries import (
    get_user_by_id,
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
    insert_expense,
    get_expense_by_id,
    update_expense,
    delete_expense as delete_expense_row,
)

app = Flask(__name__)
app.secret_key = "dev-secret-key"

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

CATEGORIES = [
    "Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other",
]
MAX_AMOUNT = 1_000_000
MAX_DESCRIPTION = 200


def login_required(view):
    """Send logged-out users to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def validate_expense_form(form):
    """Check a submitted expense form.

    Returns (values, errors). `values` holds the cleaned data ready for the
    database; `errors` is a list of messages (empty when the form is valid).
    """
    errors = []
    raw_amount = form.get("amount", "").strip()
    category = form.get("category", "").strip()
    raw_date = form.get("date", "").strip()
    description = form.get("description", "").strip()

    amount = None
    try:
        parsed = Decimal(raw_amount)
    except InvalidOperation:
        errors.append("Amount must be a number.")
    else:
        if not parsed.is_finite() or parsed <= 0:
            errors.append("Amount must be a number greater than 0.")
        elif parsed > MAX_AMOUNT:
            errors.append("Amount can't be more than ₹10,00,000.")
        else:
            # Decimal rounds 10.555 up to 10.56; float round() would give 10.55
            amount = float(parsed.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    if category not in CATEGORIES:
        errors.append("Please choose a category from the list.")

    if not parse_iso_date(raw_date):
        errors.append("Please enter a valid date.")
    elif raw_date > date.today().isoformat():
        errors.append("Date can't be in the future.")

    if len(description) > MAX_DESCRIPTION:
        errors.append(f"Description can't be longer than {MAX_DESCRIPTION} characters.")

    values = {
        "amount": amount,
        "category": category,
        "date": raw_date,
        "description": description or None,
    }
    return values, errors


def render_expense_form(form_values, errors=(), status=200, **page):
    """Render the shared add/edit form, keeping what the user typed."""
    for message in errors:
        flash(message, "error")
    return render_template(
        "expense_form.html",
        form=form_values,
        categories=CATEGORIES,
        today=date.today().isoformat(),
        **page,
    ), status

def parse_iso_date(value):
    """Return value if it is a real YYYY-MM-DD date, otherwise None."""
    if not value:
        return None
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None
    return value


def months_back_start(today, months):
    """First day of the month `months` months before today's month."""
    month_index = today.year * 12 + (today.month - 1) - months
    return date(month_index // 12, month_index % 12 + 1, 1)


def date_presets(today):
    """Quick-select ranges for the profile filter bar, as (label, from, to)."""
    today_iso = today.isoformat()
    return [
        ("This Month", months_back_start(today, 0).isoformat(), today_iso),
        ("Last 3 Months", months_back_start(today, 2).isoformat(), today_iso),
        ("Last 6 Months", months_back_start(today, 5).isoformat(), today_iso),
        ("All Time", None, None),
    ]


def format_range_label(date_from, date_to):
    def fmt(value):
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b %Y")

    if date_from and date_to:
        return f"{fmt(date_from)} – {fmt(date_to)}"
    if date_from:
        return f"From {fmt(date_from)}"
    return f"Up to {fmt(date_to)}"


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([name, email, password, confirm_password]):
            flash("All fields are required.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            flash("Email already registered.", "error")
            return render_template("register.html")

        flash("Account created! Please sign in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        return redirect(url_for("profile"))

    return render_template("login.html")


# ------------------------------------------------------------------ #
# Static pages, logout, dashboard and expenses                        #
# ------------------------------------------------------------------ #

@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user = get_user_by_id(session["user_id"])
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    date_from = parse_iso_date(request.args.get("from"))
    date_to = parse_iso_date(request.args.get("to"))
    if date_from and date_to and date_from > date_to:
        flash("Start date must be on or before end date. Showing all time.", "error")
        date_from = date_to = None

    presets = date_presets(date.today())
    active_label = "Custom"
    for label, p_from, p_to in presets:
        if (p_from, p_to) == (date_from, date_to):
            active_label = label
            break
    range_label = (
        format_range_label(date_from, date_to)
        if active_label == "Custom" else active_label
    )

    user_id = session["user_id"]
    stats = get_summary_stats(user_id, date_from=date_from, date_to=date_to)
    transactions = get_recent_transactions(
        user_id, date_from=date_from, date_to=date_to
    )
    categories = get_category_breakdown(
        user_id, date_from=date_from, date_to=date_to
    )

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        presets=presets,
        active_label=active_label,
        range_label=range_label,
        date_from=date_from or "",
        date_to=date_to or "",
        filtered=bool(date_from or date_to),
    )


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    page = dict(
        page_title="Add expense",
        submit_label="Save expense",
        action=url_for("add_expense"),
    )
    if request.method == "POST":
        values, errors = validate_expense_form(request.form)
        if errors:
            return render_expense_form(request.form, errors, 400, **page)
        insert_expense(session["user_id"], **values)
        flash("Expense added.", "success")
        return redirect(url_for("profile"))

    return render_expense_form({"date": date.today().isoformat()}, **page)


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(id):
    expense = get_expense_by_id(id, session["user_id"])
    if expense is None:
        abort(404)

    page = dict(
        page_title="Edit expense",
        submit_label="Save changes",
        action=url_for("edit_expense", id=id),
    )
    if request.method == "POST":
        values, errors = validate_expense_form(request.form)
        if errors:
            return render_expense_form(request.form, errors, 400, **page)
        update_expense(id, session["user_id"], **values)
        flash("Expense updated.", "success")
        return redirect(url_for("profile"))

    # Show 450.0 as "450" and 10.5 as "10.50" in the amount box
    amount = expense["amount"]
    expense["amount"] = f"{amount:.0f}" if amount == int(amount) else f"{amount:.2f}"
    return render_expense_form(expense, **page)


@app.route("/expenses/<int:id>/delete", methods=["POST"])
@login_required
def delete_expense(id):
    if not delete_expense_row(id, session["user_id"]):
        abort(404)
    flash("Expense deleted.", "success")
    return redirect(url_for("profile"))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
