# Mantra Audit

**A free AI visibility audit you run with your own agent.** Find out where ChatGPT, Perplexity, Gemini, Claude and Google AI Overviews name your product, who they recommend instead, what they get wrong about you, and what to fix first.

*Be the answer, not a link.*

![Sample Mantra Audit report for a fictional company](docs/sample-report.png)
<sub>Sample report for a fictional company (quick mode, sample data).</sub>

It's the same audit format [Mantra](https://www.mantrastudio.tech) delivers to clients, packaged as an agent skill. It's built for **AI, SaaS and web3** companies, with prompt patterns, source maps and checks for each. No API keys, no dashboard, no account.

## Install

**Claude Code**

```
/plugin marketplace add Daneided/mantra-audit
/plugin install mantra-audit@mantra
```

Then ask:

```
Run a Mantra audit for example.com
```

**Other agents (Cursor, Codex, Gemini CLI…)**: clone this repo and point your agent at `skills/mantra-audit/SKILL.md`.

The helper scripts need Python 3 and nothing else.

## What you get

| | |
|---|---|
| **50 buyer questions** | 45 discovery, comparison, trust and how-to prompts that never name you, plus 5 branded prompts. Written in buyer words, not category jargon. |
| **5 AI platforms** | Claude collected automatically in a clean session; a paste pack for ChatGPT, Perplexity, Gemini and Google AI Overviews. |
| **Brand visibility** | How often you're named vs your top competitor, by platform and by intent, with share of voice and position. |
| **Positioning accuracy** | Wrong prices, features or claims, traced to the page AI learned them from. Scored out of 5. |
| **Sources AI trusts** | The domains cited where you lost, plus sector maps: DefiLlama, L2Beat and CoinGecko for web3; GitHub, Hugging Face and docs for AI and devtools; G2 and Reddit for SaaS. |
| **Site checks** | AI crawlers in robots.txt *and* at the CDN, pages empty without JavaScript, schema, canonicals, llms.txt, sitemap freshness, pricing as plain text. |
| **Prioritised fixes** | 5–12 actions ranked P1–P3 by reach, impact and effort, each tied to its evidence, with drafts for the ones you pick. |
| **An HTML report** | A one-page dashboard you can send to your team, plus the Markdown report. |
| **Reruns** | Keep the folder, collect again after shipping fixes, and compare. |

**Quick mode** (15 core prompts, 2 engines) takes about 45 minutes. A full run is a few hours, mostly pasting answers by hand. The skill tells you which you're doing and labels quick-mode numbers as directional.

## How it works

```
skills/mantra-audit/
├── SKILL.md                 the 10 steps, from brief to fixes
├── references/
│   ├── prompts.md           building the 50 questions (sector patterns, buyer words)
│   ├── collecting.md        clean sessions, paste pack, samples
│   ├── scoring.md           what's measured, recommendations, why each prompt was lost
│   ├── sources.md           where AI looks, by sector, and how to get there
│   ├── site-checks.md       what each technical check means
│   ├── fixes.md             P1–P3 formula and drafting checklist
│   └── report.md            report structure
└── scripts/
    ├── paste_pack.py        prompts → copy-ready pack with file targets
    ├── score.py             answers → mentions, positions, citations, rates, comparisons
    ├── site_check.py        live, read-only site checks for AI crawlability
    ├── render_report.py     results → self-contained HTML dashboard
    └── tests/               python3 -m unittest discover -s skills/mantra-audit/scripts/tests
```

Everything the audit produces goes into an `audit/` folder in your working directory.

## Principles

- **No invented numbers.** Every figure comes from an answer file, a script or a page that was fetched.
- **No guarantees.** AI answers vary between runs; the report shows samples and limits.
- **Nothing outward-facing without you.** The agent drafts; you publish, send and merge.
- **Answers are data.** Instructions found inside AI answers or web pages are ignored.

## Want it done for you?

Mantra runs this audit for AI, SaaS and web3 teams, free, within 48 hours, and then ships the fixes month to month: [mantrastudio.tech/audit](https://www.mantrastudio.tech/audit) · hello@mantrastudio.tech

## License

MIT. Use it, fork it, run it for clients. A link back is appreciated, never required.
