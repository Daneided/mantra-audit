"""Shared helpers for the Mantra Audit scripts. Python 3 standard library only."""
import json
import re
import sys
from pathlib import Path

INTENTS = ("discovery", "comparison", "trust", "howto", "branded")
ENGINE_NAMES = {
    "claude": "Claude",
    "chatgpt": "ChatGPT",
    "perplexity": "Perplexity",
    "gemini": "Gemini",
    "aio": "AI Overviews",
    "aimode": "Google AI Mode",
    "copilot": "Copilot",
    "grok": "Grok",
}
PROMPT_RE = re.compile(r"^\s*[-*]\s*([a-z]\d{2,3})\s*\[(\w+)\](\*?)\s*(.+?)\s*$", re.I)


def engine_label(folder: str) -> str:
    base, _, country = folder.partition("-")
    name = ENGINE_NAMES.get(base, base.replace("_", " ").title())
    return f"{name} ({country.upper()})" if country else name


def fail(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def load_json(path: Path, default=None):
    if not path.exists():
        if default is not None:
            return default
        fail(f"{path} not found")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail(f"{path} is not valid JSON: {e}")


def load_brand(audit: Path) -> dict:
    brand = load_json(audit / "brand.json")
    for key in ("brand", "domain"):
        if not brand.get(key):
            fail(f"brand.json needs '{key}'")
    comps = []
    for c in brand.get("competitors", []):
        if isinstance(c, str):
            c = {"name": c.split(".")[0].title(), "domain": c}
        comps.append(c)
    brand["competitors"] = comps
    return brand


def load_prompts(audit: Path) -> list:
    path = audit / "prompts.md"
    if not path.exists():
        fail(f"{path} not found")
    prompts, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = PROMPT_RE.match(line)
        if not m:
            continue
        pid, intent, star, text = m.group(1).lower(), m.group(2).lower(), m.group(3), m.group(4)
        if intent not in INTENTS:
            fail(f"prompts.md line {n}: unknown intent '{intent}' (use {', '.join(INTENTS)})")
        if pid in seen:
            fail(f"prompts.md line {n}: duplicate id {pid}")
        seen.add(pid)
        prompts.append({"id": pid, "intent": intent, "core": bool(star), "text": text})
    if not prompts:
        fail("prompts.md has no prompts. Format: '- p01 [discovery]* What is the best ...?'")
    return prompts
