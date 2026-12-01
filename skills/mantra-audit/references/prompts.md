# Building the 50 questions

The prompt set decides everything downstream. Write questions the way buyers type them into ChatGPT, not the way a marketer describes the category.

## Format

`audit/prompts.md`, one prompt per line:

```
- p01 [discovery]* What's the best L2 for building an onchain game?
- p02 [comparison]* Rival L2 vs Arcade Chain for a mobile game studio
- p03 [trust] Is it safe to bridge assets to a new L2?
- p04 [howto] How do I deploy an ERC-20 game token cheaply?
- b01 [branded] What is Northwind?
```

- IDs: `p01`–`p45` for discovery prompts, `b01`–`b05` for branded prompts.
- Intent in brackets: `discovery`, `comparison`, `trust`, `howto`, `branded`.
- A `*` after the bracket marks a **core** prompt (15 in total, used in quick mode). Choose the ones closest to a buying decision.
- Discovery prompts never name the brand. Comparison prompts may name competitors.

## The mix (45 discovery + 5 branded)

| Intent | Count | What it captures | Shapes |
|---|---|---|---|
| discovery | 15 | "What should I use?" | best X for Y, top X, X for [persona], X under [budget], cheapest X with [feature] |
| comparison | 12 | shortlisting | A vs B, alternatives to A, A or B for [use case], "is A better than B" |
| trust | 9 | risk and proof | is X safe, is X legit, X audits, X downtime, X reviews, who uses X |
| howto | 9 | jobs to be done | how do I [task], how to [task] without [pain] |
| branded | 5 | accuracy | what is [brand], [brand] pricing, [brand] vs [top rival], is [brand] safe, who is [brand] for |

## Buyer words vs category words

Write at least a third of discovery prompts in **buyer words**: the problem, not the category name. "How do I stop my game's players paying gas fees?" instead of "best account abstraction L2". Brands often win category-word prompts and vanish on buyer-word prompts. That gap is one of the most useful findings.

Sources for buyer words: the brand's support tickets and sales notes (ask), Reddit and Discord threads, GitHub issues, "People also ask" boxes, competitor review pages.

## Sector patterns

**AI products and models**
- "Best open-source alternative to [incumbent model/API]"
- "Which LLM API is cheapest for [task] at [volume]?"
- "Best model for [task] that runs locally / on a single GPU"
- Trust: data retention, training on customer data, SOC 2, uptime, rate limits

**Developer tools**
- "Best [tool] for [language/framework]", "[tool] that works with [platform]"
- How-to prompts copied from real Stack Overflow / GitHub issue titles
- Coding-agent prompts: "Add [capability] to my Next.js app" (which tool does the agent pick?)

**SaaS**
- "Best [category] for [team size / industry]", "[category] with [integration]"
- Pricing prompts: "cheapest [category] with [feature]", "[category] free plan"
- Trust: reviews, GDPR, migration risk

**Web3**
- "Best [chain/L2/wallet/protocol] for [use case]", "Where can I get the best yield on [asset]?"
- Trust prompts matter more here: "Is [protocol] safe?", "Has [protocol] been hacked?", "Who audited [protocol]?"
- Avoid price-prediction prompts. They are not buyer questions and engines refuse them.
- Include builder prompts ("Which L2 has the best docs for game devs?") and investor/user prompts.

## Before you collect

Show the user the list, grouped by intent, and ask them to cut or edit. Check:
- No discovery prompt contains the brand name.
- At least 15 buyer-word prompts.
- The 15 core prompts include the top competitor comparisons and the most commercial "best X" questions.
