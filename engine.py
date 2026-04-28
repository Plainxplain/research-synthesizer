import os
import yaml
from datetime import date, datetime

with open("config.yml") as f:
    CONFIG = yaml.safe_load(f)

FACTORY_DEFAULT_PROMPT = """You are a research synthesiser for an explainer video producer.

You will receive one or more markdown source files. Your job is to produce a structured brief.

Start with a single line in this exact format:
Title: <short topic name, 3–6 words>

Then produce exactly three sections:

## What's going on
What the sources collectively say. Where they agree, where they disagree, what they don't cover. A few sentences to a few paragraphs — enough to orient, not a source-by-source summary.

## What's the explainer
The core claim the explainer would be built around. The main misunderstanding or false assumption most people hold. Where the explanation should start (the entry point).

## Candidate angles
2–3 possible framings or narrative approaches. Each stated in one or two sentences — enough to compare and choose, not a full outline.

Stay inside this structure. No preamble, no summary, no sign-off. Be specific — avoid generic filler."""


def list_vault_files() -> list[dict]:
    """Return metadata for all markdown files in the vault, newest first."""
    vault_path = CONFIG["vault_path"]
    files = []
    for root, _, filenames in os.walk(vault_path):
        for name in filenames:
            if name.endswith(".md"):
                path = os.path.join(root, name)
                rel = os.path.relpath(path, vault_path)
                stat = os.stat(path)
                size = stat.st_size
                if size >= 1024:
                    size_display = f"{size / 1024:.1f} KB"
                else:
                    size_display = f"{size} B"
                files.append({
                    "path": path,
                    "name": name,
                    "rel": rel,
                    "folder": os.path.dirname(rel),
                    "size": size,
                    "size_display": size_display,
                    "mtime": stat.st_mtime,
                })
    return sorted(files, key=lambda f: f["mtime"], reverse=True)


def read_sources(paths: list[str]) -> list[dict]:
    """Read and return file contents as list of {name, content} dicts."""
    sources = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            sources.append({"name": os.path.basename(path), "content": f.read()})
    return sources


def estimate_tokens(sources: list[dict]) -> int:
    """Estimate total input tokens using characters / 4."""
    total_chars = sum(len(s["content"]) for s in sources)
    return total_chars // 4


def check_context_limit(estimated_tokens: int) -> bool:
    """Return True if within safe context limit, False if over."""
    reserved_output_tokens = 2000
    safe_limit = CONFIG["model_context_window"] - reserved_output_tokens
    return estimated_tokens <= safe_limit


def synthesise(sources: list[dict], prompt: str, model: str) -> str:
    """Call the Claude API with all sources and return the raw response text."""
    import anthropic
    from dotenv import load_dotenv
    load_dotenv()

    client = anthropic.Anthropic()
    user_content = "\n\n---\n\n".join(
        f"# {s['name']}\n\n{s['content']}" for s in sources
    )
    message = client.messages.create(
        model=model,
        max_tokens=2000,
        system=prompt,
        messages=[{"role": "user", "content": user_content}],
    )
    return message.content[0].text


def extract_title(response: str) -> tuple[str, str]:
    """Parse 'Title: <value>' from the first line; return (title, body).

    If the first line matches the expected format, strip it and the following
    blank line from the body. Falls back to 'Research Brief' if not found.
    """
    import re
    lines = response.splitlines()
    if lines and re.match(r"^Title:\s*.+", lines[0], re.IGNORECASE):
        title = re.sub(r"^Title:\s*", "", lines[0], flags=re.IGNORECASE).strip()
        # Drop the title line and any immediately following blank line
        rest = lines[1:]
        if rest and rest[0].strip() == "":
            rest = rest[1:]
        body = "\n".join(rest)
    else:
        title = "Research Brief"
        body = response
    return title, body


def slugify(title: str) -> str:
    """Convert a title to a lowercase hyphenated slug."""
    import re
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug or "brief"


def build_frontmatter(title: str, sources: list[dict], model: str) -> str:
    """Return a YAML frontmatter block as a string."""
    source_names = [s["name"] for s in sources]
    fm = {
        "title": title,
        "date": str(date.today()),
        "sources": source_names,
        "model": model,
    }
    return "---\n" + yaml.dump(fm, default_flow_style=False, allow_unicode=True) + "---\n"


def save_brief(frontmatter: str, body: str, title: str) -> str:
    """Save the brief to the Synthesiser folder; return the saved file path."""
    synthesiser_folder = os.path.join(CONFIG["vault_path"], CONFIG["synthesiser_folder"])
    os.makedirs(synthesiser_folder, exist_ok=True)
    now = datetime.now()
    filename = f"{now.strftime('%Y-%m-%d')}_{now.strftime('%H%M')}_{slugify(title)}.md"
    filepath = os.path.join(synthesiser_folder, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(frontmatter + "\n" + body)
    return filepath


def load_prompt() -> str:
    """Return the active prompt: custom if set in config, else factory default."""
    return CONFIG.get("custom_prompt") or FACTORY_DEFAULT_PROMPT


def save_prompt(prompt: str) -> None:
    """Persist a custom prompt to config.yml."""
    CONFIG["custom_prompt"] = prompt
    with open("config.yml", "w") as f:
        yaml.dump(CONFIG, f, default_flow_style=False, allow_unicode=True)


def reset_prompt() -> None:
    """Remove custom prompt from config.yml, reverting to factory default."""
    CONFIG.pop("custom_prompt", None)
    with open("config.yml", "w") as f:
        yaml.dump(CONFIG, f, default_flow_style=False, allow_unicode=True)
