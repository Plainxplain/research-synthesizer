import json
import pytest
import app as flask_app
import engine


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Redirect PROJECTS_FILE so tests never touch the real projects.json
    tmp_projects = tmp_path / "projects.json"
    tmp_projects.write_text("[]")
    monkeypatch.setattr(flask_app, "PROJECTS_FILE", str(tmp_projects))

    # Redirect vault_path so engine never scans the real Obsidian vault
    monkeypatch.setitem(engine.CONFIG, "vault_path", str(tmp_path))

    flask_app.app.config["TESTING"] = True
    flask_app.app.config["SECRET_KEY"] = "test"

    with flask_app.app.test_client() as c:
        yield c
