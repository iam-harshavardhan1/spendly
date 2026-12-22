import pytest

import database.db as db_module
from app import app as flask_app


@pytest.fixture
def app():
    flask_app.config["TESTING"] = True
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point every get_db() call at a fresh file seeded with the demo user.

    get_db() reads DB_PATH each time it connects, so patching the module
    variable is enough for both database.db and database.queries.
    """
    monkeypatch.setattr(db_module, "DB_PATH", str(tmp_path / "test.db"))
    db_module.init_db()
    db_module.seed_db()
    yield


@pytest.fixture
def logged_in_client(client, temp_db):
    """Test client already signed in as the seeded demo user (id 1)."""
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Demo User"
    return client
