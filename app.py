import uuid
import json
import os
from datetime import date
from flask import Flask, render_template, request, jsonify, redirect, url_for

import engine

app = Flask(__name__)

PROJECTS_FILE = os.path.join(os.path.dirname(__file__), "projects.json")


# ---------------------------------------------------------------------------
# Project persistence
# ---------------------------------------------------------------------------

def load_projects() -> list[dict]:
    if not os.path.exists(PROJECTS_FILE):
        return []
    with open(PROJECTS_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_projects(projects: list[dict]) -> None:
    with open(PROJECTS_FILE, "w", encoding="utf-8") as f:
        json.dump(projects, f, indent=2, ensure_ascii=False)


def find_project(projects: list[dict], project_id: str) -> dict | None:
    return next((p for p in projects if p["id"] == project_id), None)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    projects = load_projects()
    return render_template("projects.html", projects=projects)


@app.route("/projects", methods=["POST"])
def create_project():
    name = request.form.get("name", "").strip()
    if not name:
        return redirect(url_for("index"))
    projects = load_projects()
    projects.append({
        "id": str(uuid.uuid4()),
        "name": name,
        "created": str(date.today()),
        "sources": [],
        "brief": None,
    })
    save_projects(projects)
    return redirect(url_for("index"))


@app.route("/projects/<project_id>")
def project_detail(project_id):
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        return redirect(url_for("index"))
    vault_files = engine.list_vault_files()
    safe_token_limit = engine.CONFIG["model_context_window"] - 2000
    return render_template(
        "project.html",
        project=project,
        vault_files=vault_files,
        safe_token_limit=safe_token_limit,
    )


@app.route("/projects/<project_id>/save", methods=["POST"])
def save_project(project_id):
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        return redirect(url_for("index"))
    project["sources"] = request.form.getlist("sources")
    save_projects(projects)
    return redirect(url_for("index"))


@app.route("/projects/<project_id>/delete", methods=["POST"])
def delete_project(project_id):
    projects = load_projects()
    projects = [p for p in projects if p["id"] != project_id]
    save_projects(projects)
    return redirect(url_for("index"))


@app.route("/projects/<project_id>/generate", methods=["POST"])
def generate(project_id):
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        return jsonify({"error": "Project not found."}), 404

    selected = request.json.get("sources", [])
    if not selected:
        return jsonify({"error": "No sources selected."}), 400

    sources = engine.read_sources(selected)
    estimated_tokens = engine.estimate_tokens(sources)
    if not engine.check_context_limit(estimated_tokens):
        return jsonify({"error": "Estimated input exceeds the context limit. Deselect some sources."}), 400

    prompt = engine.load_prompt()
    model = engine.CONFIG["model"]
    response = engine.synthesise(sources, prompt, model)

    title, body = engine.extract_title(response)
    frontmatter = engine.build_frontmatter(title, sources, model)
    saved_path = engine.save_brief(frontmatter, body, title)

    # Persist sources and brief into the project
    project["sources"] = selected
    project["brief"] = {
        "title": title,
        "body": body,
        "saved_path": saved_path,
        "generated_at": str(date.today()),
    }
    save_projects(projects)

    return jsonify({
        "title": title,
        "body": body,
        "saved_path": saved_path,
    })


@app.route("/extract")
def extract():
    return render_template("extract.html")


@app.route("/youtube")
def youtube():
    return render_template("youtube.html")


@app.route("/rss")
def rss():
    return render_template("rss.html")


@app.route("/feeds")
def feeds():
    return render_template("feeds.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/settings", methods=["GET"])
def settings():
    prompt = engine.load_prompt()
    is_custom = bool(engine.CONFIG.get("custom_prompt"))
    return render_template(
        "settings.html",
        prompt=prompt,
        is_custom=is_custom,
        default_prompt=engine.FACTORY_DEFAULT_PROMPT,
    )


@app.route("/settings/save", methods=["POST"])
def settings_save():
    prompt = request.form.get("prompt", "").strip()
    if prompt:
        engine.save_prompt(prompt)
    return redirect(url_for("settings"))


@app.route("/settings/reset", methods=["POST"])
def settings_reset():
    engine.reset_prompt()
    return redirect(url_for("settings"))


if __name__ == "__main__":
    app.run(debug=True, port=5002)
