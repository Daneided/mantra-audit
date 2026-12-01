#!/usr/bin/env python3
"""Score collected AI answers: who gets named, in what order, which sources are cited.

Usage:
  python3 score.py audit                          # writes audit/results.json and prints the scoreboard
  python3 score.py audit --compare old/results.json   # also prints what moved since a previous run

Reads audit/brand.json, audit/prompts.md and audit/answers/<engine>/<id>[-n].md.
Keeps any `recommended` lists you filled in a previous results.json.
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from common import engine_label, fail, load_brand, load_json, load_prompts

URL_RE = re.compile(r"https?://[^\s<>\"'`)\]]+", re.I)
FILE_RE = re.compile(r"^([a-z]\d{2,3})(?:-(\d+))?\.(md|txt)$", re.I)
# a sentence ends at . ! ? followed by whitespace, or at a newline; "rival.xyz" and "v1.2" stay whole
SENTENCE_RE = re.compile(r"(?:[^\n.!?]|[.!?](?=\S))+[.!?]*")
NO_ANSWER = {"no ai overview", "no answer", "n/a"}


def term_pattern(term: str) -> re.Pattern:
    return re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.I)


def brand_matchers(brand: dict) -> dict:
    """name -> {patterns, domain, skip_terms}; the first key is the audited brand."""
    out = {}
    entries = [dict(brand, name=brand["brand"], primary=True)] + [dict(c, primary=False) for c in brand["competitors"]]
    for e in entries:
        terms = {e["name"], *e.get("aliases", [])}
        if e.get("domain"):
            terms.add(e["domain"])
        skip = []
        if e["primary"]:
            for nc in brand.get("not_confused_with", []):
                skip += [t.lower() for t in nc.get("terms", [])]
                if nc.get("domain"):
                    skip.append(nc["domain"].lower())
        out[e["name"]] = {
            "patterns": [term_pattern(t) for t in sorted(terms, key=len, reverse=True) if t],
            "domain": (e.get("domain") or "").lower().removeprefix("www."),
            "skip": skip,
        }
    return out


def domain_of(url: str) -> str:
    host = urlparse(url.rstrip(".,;:")).hostname or ""
    return host.lower().removeprefix("www.")


def first_mention(text: str, m: dict):
    """Index of the first valid mention, or None. Mentions in sentences with a not_confused_with term don't count."""
    best = None
    for s in SENTENCE_RE.finditer(text):
        sent = s.group(0)
        if m["skip"] and any(t in sent.lower() for t in m["skip"]):
            continue
        for p in m["patterns"]:
            hit = p.search(sent)
            if hit:
                idx = s.start() + hit.start()
                best = idx if best is None else min(best, idx)
        if best is not None and best < s.start():
            break
    return best


def score_answer(text: str, matchers: dict, own: str) -> dict:
    hits = {name: first_mention(text, m) for name, m in matchers.items()}
    named = [n for n, i in sorted(((n, i) for n, i in hits.items() if i is not None), key=lambda x: x[1])]
    domains = []
    for u in URL_RE.findall(text):
        d = domain_of(u)
        if d and d not in domains:
            domains.append(d)
    primary = next(iter(matchers))
    return {
        "named": named,
        "position": named.index(primary) + 1 if primary in named else None,
        "own_cited": any(d == own or d.endswith("." + own) for d in domains),
        "domains": domains,
    }


def pct(n, d):
    return round(100 * n / d, 1) if d else 0.0


def collect(audit: Path, prompts: dict, matchers: dict, own: str, previous: dict):
    answers, skipped = [], []
    root = audit / "answers"
    if not root.exists():
        fail(f"{root} not found. Collect answers first (see references/collecting.md).")
    for edir in sorted(p for p in root.iterdir() if p.is_dir()):
        for f in sorted(edir.iterdir()):
            m = FILE_RE.match(f.name)
            if not m:
                continue
            pid, sample = m.group(1).lower(), int(m.group(2) or 1)
            if pid not in prompts:
                skipped.append(f"{edir.name}/{f.name}")
                continue
            text = f.read_text(encoding="utf-8", errors="replace").strip()
            key = f"{edir.name}/{pid}/{sample}"
            row = {
                "key": key, "engine": edir.name, "id": pid, "sample": sample,
                "intent": prompts[pid]["intent"], "core": prompts[pid]["core"],
                "no_answer": not text or text.lower().strip(" .") in NO_ANSWER,
            }
            row.update(score_answer(text, matchers, own) if not row["no_answer"] else
                       {"named": [], "position": None, "own_cited": False, "domains": []})
            row["recommended"] = previous.get(key, {}).get("recommended")
            answers.append(row)
    return answers, skipped


def summarise(answers: list, brand_names: list, prompts: dict) -> dict:
    primary = brand_names[0]
    scored = [a for a in answers if not a["no_answer"] and a["intent"] != "branded"]
    n = len(scored)
    named = Counter(b for a in scored for b in a["named"])
    total_mentions = sum(named.values())
    brands = {
        b: {"named": named[b], "rate": pct(named[b], n), "share_of_voice": pct(named[b], total_mentions)}
        for b in brand_names
    }
    comps = brand_names[1:]
    top = max(comps, key=lambda b: named[b]) if comps else None
    positions = [a["position"] for a in scored if a["position"]]

    rec = [a for a in scored if a.get("recommended") is not None]
    if rec:
        for b in brand_names:
            brands[b]["recommended_rate"] = pct(sum(b in a["recommended"] for a in rec), len(rec))
            brands[b]["first_pick_rate"] = pct(sum(bool(a["recommended"]) and a["recommended"][0] == b for a in rec), len(rec))

    def slice_by(key):
        groups = defaultdict(list)
        for a in scored:
            groups[a[key]].append(a)
        return {
            k: {"answers": len(v), "you": pct(sum(primary in a["named"] for a in v), len(v)),
                "top_competitor": pct(sum(top in a["named"] for a in v), len(v)) if top else 0.0}
            for k, v in sorted(groups.items())
        }

    per_prompt = defaultdict(list)
    for a in scored:
        per_prompt[a["id"]].append(a)
    prompt_rows, lost, open_ = [], [], []
    for pid, rows in sorted(per_prompt.items()):
        you = sum(primary in a["named"] for a in rows)
        others = Counter(b for a in rows for b in a["named"] if b != primary)
        prompt_rows.append({"id": pid, "intent": prompts[pid]["intent"], "core": prompts[pid]["core"],
                            "text": prompts[pid]["text"], "answers": len(rows), "you": you,
                            "competitors": dict(others.most_common())})
        if not you and others:
            lost.append(pid)
        if not you and not others:
            open_.append(pid)

    lost_domains = Counter(d for a in scored if a["id"] in lost for d in a["domains"])
    all_domains = Counter(d for a in scored for d in a["domains"])
    return {
        "answers": n,
        "no_answer": sum(a["no_answer"] for a in answers),
        "prompts": len({a["id"] for a in scored}),
        "engines": sorted({a["engine"] for a in scored}),
        "brand": primary,
        "top_competitor": top,
        "brands": brands,
        "avg_position": round(sum(positions) / len(positions), 1) if positions else None,
        "own_cited_rate": pct(sum(a["own_cited"] for a in scored), n),
        "by_engine": slice_by("engine"),
        "by_intent": slice_by("intent"),
        "by_prompt": prompt_rows,
        "lost": lost,
        "up_for_grabs": open_,
        "top_domains": all_domains.most_common(15),
        "top_domains_on_lost": lost_domains.most_common(10),
        "untracked_hint": "Read answers for brands recommended but not tracked; add any that appear 2+ times.",
    }


def print_board(s: dict, prompts: dict):
    b, top = s["brand"], s["top_competitor"]
    print(f"\n{s['answers']} answers · {s['prompts']} prompts · engines: {', '.join(engine_label(e) for e in s['engines'])}")
    if s["no_answer"]:
        print(f"({s['no_answer']} empty answers excluded, e.g. no AI Overview shown)")
    print("\nBrand                          named   rate   share of voice")
    for name, v in sorted(s["brands"].items(), key=lambda x: -x[1]["named"]):
        mark = "→" if name == b else " "
        print(f"{mark} {name[:28]:<28} {v['named']:>6} {v['rate']:>5}%   {v['share_of_voice']:>5}%")
    print(f"\nAverage position when named: {s['avg_position'] or '-'} · own site cited in {s['own_cited_rate']}% of answers")
    print("\nBy engine                      you   " + (top or "")[:20])
    for e, v in s["by_engine"].items():
        print(f"  {engine_label(e)[:28]:<28} {v['you']:>5}%  {v['top_competitor']:>5}%")
    print("\nBy intent")
    for i, v in s["by_intent"].items():
        print(f"  {i:<28} {v['you']:>5}%  {v['top_competitor']:>5}%")
    if s["lost"]:
        print(f"\nLost ({len(s['lost'])}): competitor named, you not")
        for pid in s["lost"][:12]:
            print(f"  {pid}  {prompts[pid]['text'][:80]}")
    if s["up_for_grabs"]:
        print(f"\nUp for grabs ({len(s['up_for_grabs'])}): no tracked brand named")
        for pid in s["up_for_grabs"][:12]:
            print(f"  {pid}  {prompts[pid]['text'][:80]}")
    if s["top_domains_on_lost"]:
        print("\nMost cited on lost prompts: " + ", ".join(f"{d} ({c})" for d, c in s["top_domains_on_lost"]))


def print_compare(s: dict, old: dict):
    o = old.get("summary", {})
    if not o:
        return
    b = s["brand"]
    was, now = o.get("brands", {}).get(b, {}).get("rate", 0), s["brands"][b]["rate"]
    print(f"\nSince {old.get('date', 'last run')}: visibility {was}% → {now}% ({now - was:+.1f} pts)")
    for e, v in s["by_engine"].items():
        pv = o.get("by_engine", {}).get(e)
        if pv:
            print(f"  {engine_label(e):<28} {pv['you']}% → {v['you']}%")
    before = {p["id"]: p["you"] for p in o.get("by_prompt", [])}
    won = [p["id"] for p in s["by_prompt"] if p["you"] and not before.get(p["id"])]
    gone = [p["id"] for p in s["by_prompt"] if not p["you"] and before.get(p["id"])]
    print(f"  newly named on: {', '.join(won) or '-'}")
    print(f"  no longer named on: {', '.join(gone) or '-'}")
    print("  Differences of 1–2 answers are within normal run-to-run variation.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audit", type=Path)
    ap.add_argument("--compare", type=Path, help="a previous results.json")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    brand = load_brand(a.audit)
    prompts = {p["id"]: p for p in load_prompts(a.audit)}
    matchers = brand_matchers(brand)
    out_path = a.audit / "results.json"
    previous = {r["key"]: r for r in load_json(out_path, {}).get("answers", [])} if out_path.exists() else {}

    answers, skipped = collect(a.audit, prompts, matchers, matchers[brand["brand"]]["domain"], previous)
    if not answers:
        fail("no answer files found under audit/answers/<engine>/<id>.md")
    summary = summarise(answers, list(matchers), prompts)
    result = {"date": date.today().isoformat(), "brand": brand["brand"], "domain": brand["domain"],
              "summary": summary, "answers": answers}
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    if not a.quiet:
        print_board(summary, prompts)
        if skipped:
            print(f"\nSkipped {len(skipped)} files with ids not in prompts.md: {', '.join(skipped[:5])}")
        if a.compare:
            print_compare(summary, load_json(a.compare))
        print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
