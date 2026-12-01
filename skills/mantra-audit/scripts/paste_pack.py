#!/usr/bin/env python3
"""Write audit/paste-pack.md: every prompt, ready to paste into each AI app, with the file to save each answer in.

Usage: python3 paste_pack.py audit [--core] [--engines chatgpt,perplexity,gemini,aio]
"""
import argparse
from pathlib import Path

from common import engine_label, load_brand, load_prompts

HOWTO = {
    "chatgpt": "chatgpt.com → Temporary Chat (top right). Make sure search is on.",
    "perplexity": "perplexity.ai in a private window, logged out.",
    "gemini": "gemini.google.com → New chat. Turn off Gemini Apps Activity if you can.",
    "aio": "google.com in a private window. Save the AI Overview at the top if there is one; if not, save the text NO AI OVERVIEW.",
    "aimode": "google.com → AI Mode tab, private window.",
    "copilot": "copilot.microsoft.com, private window.",
    "claude": "claude.ai → Incognito chat, web search on.",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audit", type=Path)
    ap.add_argument("--core", action="store_true", help="only the core (*) prompts: quick mode")
    ap.add_argument("--engines", default="chatgpt,perplexity,gemini,aio")
    a = ap.parse_args()

    brand = load_brand(a.audit)
    prompts = [p for p in load_prompts(a.audit) if p["core"] or not a.core]
    engines = [e.strip() for e in a.engines.split(",") if e.strip()]

    out = [f"# Paste pack: {brand['brand']}", ""]
    out += [
        f"{len(prompts)} prompts × {len(engines)} engines = {len(prompts) * len(engines)} answers"
        + (" (quick mode: core prompts only)." if a.core else "."),
        "",
        "## How to collect",
        "",
        "1. Use the app or website, not an API, in a temporary or private chat so your history doesn't change the answer.",
        "2. Paste the prompt exactly as written. One prompt per chat.",
        "3. Copy the whole answer with the app's copy button (it keeps the links).",
        "4. Paste it into the file shown, answer only, without the question.",
        "5. Core prompts (★): if you have time, run them two more times in fresh chats and save as `<id>-2.md` and `<id>-3.md`.",
        "",
    ]
    for e in engines:
        out += [f"## {engine_label(e)}", "", f"*{HOWTO.get(e, 'Use a fresh, private chat.')}*", ""]
        for p in prompts:
            star = " ★" if p["core"] else ""
            out += [f"- [ ] **{p['id']}**{star} → `audit/answers/{e}/{p['id']}.md`", "", "  ```", f"  {p['text']}", "  ```", ""]
    for e in engines:
        (a.audit / "answers" / e).mkdir(parents=True, exist_ok=True)
    (a.audit / "paste-pack.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {a.audit / 'paste-pack.md'}: {len(prompts)} prompts × {len(engines)} engines")


if __name__ == "__main__":
    main()
