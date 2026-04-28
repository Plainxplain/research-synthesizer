# AGENTS.md

## Project overview
This is a small Flask application for research synthesis. The web app entrypoint is `app.py`. Core synthesis, vault scanning, prompt persistence, and model calls live in `engine.py`.

## Key files
- `app.py` — Flask routes and UI flow
- `engine.py` — synthesis logic and file handling
- `config.yml` — local configuration
- `projects.json` — project metadata store
- `templates/` — HTML templates
- `static/` — static assets
- `README.md` and `SPEC.md` — human documentation

## Environment
- Run from the repo root
- Use the local virtual environment if present
- This project depends on an Anthropic API key loaded via environment variables
- Store secrets in `.env`, not in version control

## Setup
- Create and activate a virtual environment
- Install dependencies
- Add `ANTHROPIC_API_KEY` to `.env`
- Configure `config.yml`

`config.yml` should include at least:
- `vault_path`
- `synthesiser_folder`
- `model`
- `model_context_window`

## Running
There appear to be two run paths:
- `uv run flask run` which serves on the default Flask port
- `python app.py` which appears to run on port 5002

When editing this project, preserve whichever path the repo is already using and do not silently switch between them.

## Constraints
- Preserve the current Flask structure unless explicitly asked to refactor it
- Do not hardcode secrets
- Do not commit `.env`, `.venv`, or local data
- Be careful with relative-path file access, especially `config.yml`
- Assume the vault path is critical to the main workflow
