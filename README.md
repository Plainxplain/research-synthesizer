# Research Synthesiser

The middle tool in a three-part content workflow:

**Source Manager** → collect | **Research Synthesiser** → think | **Producer** → make

Reads up to 5 Markdown files from your Obsidian vault, sends them in a single Claude API call, and saves a structured brief to a `Synthesiser/` folder in the vault.

## What it produces

A Markdown file with YAML frontmatter (title, date, sources, model) and three sections:

1. **What's going on** — what the sources collectively say, where they disagree, what they don't cover
2. **What's the explainer** — the core claim, the main misunderstanding, the entry point
3. **Candidate angles** — 2–3 possible framings or narrative approaches

## Setup

```bash
uv sync
```

Set your Anthropic API key and vault path in `config.yml`.

## Usage

```bash
uv run flask run
```

Open `http://localhost:5000`, select up to 5 source files, and click Generate.

The brief saves automatically to `Synthesiser/` in your vault.

## Notes

- 5-file cap is a usability/coherence limit, not overflow control
- Token overflow is estimated before submission — if sources are too large, remove some (no truncation)
- Default model: `claude-sonnet-4-6`
- One API call per run, one fixed output format
- System prompt is configurable globally via `config.yml`
