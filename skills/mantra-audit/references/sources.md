# Sources AI trusts

AI assistants recommend what the wider web vouches for. The scorer gives you the cited domains; this file tells you where to look and what "winning" a source means.

## Method

1. In `results.json`, filter to **lost** prompts (competitor named, brand not). Count cited domains across them. The top 10 are your target list.
2. Open each cited page. Record: does it mention the brand? Which competitors? Is it a list, a review, a thread, a comparison, docs, a directory?
3. Check the sector sources below even if they weren't cited. Engines often cite them for related prompts.
4. Record each gap as a `citation-gap` finding with the URL and the number of answers that cited it.

## Sector maps

**AI products and models**
- GitHub (README, stars, topics, awesome-lists), Hugging Face (model cards, Spaces), Papers with Code, arXiv
- Hacker News (Show HN, comments), Reddit (r/LocalLLaMA, r/MachineLearning, r/ChatGPT)
- Benchmarks and leaderboards (Artificial Analysis, LMArena, OpenRouter rankings)
- Product Hunt, There's An AI For That, Futurepedia

**Developer tools**
- Official docs (yours and the platforms you integrate with: "integrations" pages on Vercel, Supabase, Stripe…)
- GitHub, npm/PyPI pages, Stack Overflow, dev.to, Hacker News
- Framework docs and templates that name the tool
- Comparison posts by independent developers

**SaaS**
- G2, Capterra, TrustRadius, GetApp (profiles and category pages)
- Reddit threads ("what do you use for…"), YouTube reviews
- "Best X tools" listicles from publishers the engines already cite
- Integration marketplaces (Slack, HubSpot, Shopify app stores)

**Web3**
- DefiLlama (protocol page, TVL, category), L2Beat (risk and stage), CoinGecko and CoinMarketCap (accurate descriptions and links)
- Audit reports and security dashboards (the auditor's site, the protocol's own /security page)
- Dune dashboards, Messari and The Block research, Bankless and other ecosystem media
- Ecosystem directories (chain-hosted "ecosystem" pages), GitHub, governance forums
- Reddit (r/ethereum, r/defi, chain-specific subs), Farcaster and X threads that get quoted

## What a fix looks like

- **Listing missing**: submit or claim the profile; write the description in the same words as the canonical description on the site.
- **Listicle doesn't include you**: send the author a short, factual note with what's new and one link. Don't pay for placement and don't astroturf.
- **Thread cited, you absent**: if there is a genuine, useful answer to give, draft a reply disclosed as coming from the team. The user posts it.
- **Outdated facts on a source**: request a correction with the live URL as proof.
