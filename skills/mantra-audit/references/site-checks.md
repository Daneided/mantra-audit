# Site checks

`site_check.py <domain>` writes `audit/site-check.json` with a list of checks, each `pass`, `warn` or `fail`. What they mean:

| Check | Fail means | Fix |
|---|---|---|
| `robots-ai` | robots.txt disallows an AI crawler (GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot, ClaudeBot, Claude-SearchBot, Google-Extended, Applebot-Extended, Bingbot) | Allow the search and user-fetch bots at least. Blocking training bots (GPTBot, Google-Extended, CCBot) is a policy choice; flag it but don't insist |
| `cdn-ai` | The homepage returns 403/429/503 or a challenge page to AI user agents but 200 to a browser | Allow-list AI crawlers in the CDN/WAF bot settings (Cloudflare: AI Crawl Control / Bot Fight Mode) |
| `no-js-text` | Under ~400 words of visible text without JavaScript | Server-render or pre-render. Most AI crawlers don't run JS |
| `title`, `meta-description` | Missing or generic | One clear sentence: who it's for, what it does, category words |
| `canonical` | Missing or pointing to another host | Self-referencing canonical on the primary host |
| `og` | Missing og:title/description/image | Add them. Links shared in chats and communities render better |
| `schema` | No JSON-LD | Organization + WebSite on the homepage; SoftwareApplication/Product with offers on pricing; FAQPage where there's a real FAQ |
| `llms-txt` | No /llms.txt | A short Markdown summary: what the company does, who it's for, pricing, key links |
| `sitemap`, `sitemap-host` | Missing, empty, stale, or on another host (newest lastmod > 90 days) | Generate it at build time with real lastmod dates |
| `pricing-text` | Pricing page has no price in plain text (only images, JS or "contact us") | Put at least a starting price in HTML text. AI quotes whatever it can read, often from an old third-party page |
| `crawl` | Pages in the sitemap returning errors, noindex, or no canonical | Fix or remove from the sitemap |

## Check by hand

- **Dead pages AI still cites**: for each own-site URL in `results.json` domains, confirm it returns 200 and is current.
- **Bing Webmaster Tools**: ChatGPT search and Copilot lean on Bing's index. Make sure the site is verified and the sitemap submitted.
- **Google Search Console**: indexing status of the pages that should answer the lost prompts.
- **Server logs or CDN analytics**: are AI crawlers actually visiting? Which pages?
- **Docs subdomain**: run the script on `docs.<domain>` too for devtools and web3. Docs are often a separate, JS-heavy app.
- **Web3 dApps**: the app (`app.<domain>`) is usually JS-only, which is fine. The marketing site and docs must not be.
