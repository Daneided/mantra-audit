# Scoring

## What the script measures

`score.py` counts an answer as **naming** a brand when its name, an alias or its domain appears as a whole word, unless the sentence contains a `not_confused_with` term.

Per answer:
- `named`: tracked brands in order of first mention.
- `position`: the brand's place in that order (1 = first), or null.
- `own_cited`: whether the brand's domain is among the cited URLs.
- `domains`: every domain linked or cited.
- `recommended`: filled by you (below). It is kept across reruns.

Summary rates (all as % of answers):
- **Brand visibility**: answers naming the brand. This is the headline number.
- **Top competitor visibility**: the competitor with the highest rate.
- **Share of voice**: a brand's mentions ÷ all tracked-brand mentions.
- **Average position** when named.
- **Own-site citation rate**.
- Per engine, per intent, and buyer-word vs category-word if prompts are tagged so.
- **Up for grabs**: prompts where no tracked brand was named on any engine.
- **Lost**: prompts where a competitor was named and the brand wasn't.

Rates exclude branded prompts, which always name the brand.

## The `recommended` list

Read each discovery answer and list, in order, the brands it presents as a good choice: a pick, a "best for", or a top option in a list it endorses. A brand mentioned only as a cautionary example, a former option or "also exists" is named, not recommended. Leave `[]` when the answer recommends nothing.

Rerun `score.py` afterwards. It adds `recommended_rate` and `first_pick_rate` per brand.

## Why each prompt was lost

Label every lost prompt with one reason. The counts drive the fix list.

| Label | Meaning | Usual fix |
|---|---|---|
| `no-page` | No page on the brand's site answers this question | New page |
| `not-cited-source` | The sources AI cites (lists, reviews, threads, aggregators) don't include the brand | Listings, outreach, community |
| `weak-page` | A page exists but is thin, vague, JS-only or not crawlable | Page edit or technical fix |
| `buyer-words` | The brand wins with category words but not with the buyer's phrasing | Rewrite pages in buyer language |
| `wrong-facts` | AI excludes or misdescribes the brand because of outdated info | Correct the source |

## Noise

- With one sample, a difference of 1 or 2 answers between brands is noise. Say so.
- Compare engines only when each has at least 15 answers.
- Never extrapolate to "AI market share". The result describes this prompt set, on these engines, on this day.
