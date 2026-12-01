# Findings to fixes

## Priority formula

For each candidate action:

- **Reach**: how many lost or up-for-grabs prompts it could move. Weight comparison and trust prompts ×1.5 and core prompts ×1.5 (they compound).
- **Impact**: High if reach ≥ 6 weighted prompts or it unblocks everything else (crawler access, JS-only pages); Medium if 3–5; Low if under 3.
- **Effort**: Low (under a day), Medium (under a week), High (more than a week or needs third parties).

| | Low effort | Medium effort | High effort |
|---|---|---|---|
| **High impact** | P1 | P1 | P2 |
| **Medium impact** | P2 | P2 | P3 |
| **Low impact** | P3 | P3 | drop |

Technical blockers (`robots-ai`, `cdn-ai`, `no-js-text` failures) are always P1: nothing else works until engines can read the site.

## Action types

| Area | Typical actions |
|---|---|
| Technical SEO | robots/CDN access, pre-rendering, canonicals, sitemap, llms.txt |
| Entity & brand | one canonical description used everywhere, About and pricing pages in plain text, Organization/Product schema, consistent profiles |
| Content | "X vs Y", "alternatives to X", "best X for [persona]" pages, buyer-question pages, how-to guides, docs pages for the jobs buyers ask about |
| AI citations | listings and profiles on the sources AI cites, corrections to wrong facts on third-party pages |
| Authority | independent lists and reviews, community answers, original data (benchmarks, dashboards, reports) that others cite |

## Drafting checklist

Every draft in `audit/fixes/` must:

- Answer the target question in the first two sentences, in the buyer's words.
- State only facts the user has confirmed or that appear on their live site. Mark anything uncertain `[CONFIRM]`.
- Be fair to competitors on comparison pages. Name where they're stronger. Engines and readers both discount one-sided pages.
- Include the structured data it needs (FAQPage, Product, HowTo) as a separate snippet.
- For outreach and community replies: disclose the author's affiliation, keep it short, never ask for paid placement.
- For web3: no price claims, no yield promises, no "safe" without linking the audits.
- List which prompt IDs it targets at the top.
