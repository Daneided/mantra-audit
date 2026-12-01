# Collecting answers

## Engines

| Engine | Folder | How |
|---|---|---|
| Claude | `claude` | automatic, clean session (below) |
| ChatGPT | `chatgpt` | by hand: Temporary Chat, web search on |
| Perplexity | `perplexity` | by hand: logged out or incognito |
| Gemini | `gemini` | by hand: a new chat with Gemini Apps Activity off if possible |
| Google AI Overviews | `aio` | by hand: google.com in a private window; save the AI Overview if one appears, otherwise save `NO AI OVERVIEW` |

Optional: `copilot`, `aimode` (Google AI Mode), `grok`. Add them if the user's buyers use them.

## Claude, automatically

A subagent of the current session is not a clean user. It inherits the user's CLAUDE.md files and memory, which may name the brand. Use a fresh process from an empty folder, one prompt at a time:

```bash
cd "$(mktemp -d)" && claude -p "<prompt> Answer as you would for any user asking this. Search the web if you normally would. List the URLs you used at the end."
```

Save the reply **word for word** to `audit/answers/claude/<id>.md`. Remove only text that is clearly not part of the answer (setup notes), and note what you removed at the top of the file.

If you can't start a clean process, give the user the commands to run, or skip Claude. Never answer the prompts yourself: you already know the brand, so your answers would be contaminated.

Label this engine "Claude (CLI with web search)" in the report: close to claude.ai, but not identical.

## By hand

Run `scripts/paste_pack.py audit` (add `--core` for quick mode) and give the user `audit/paste-pack.md`. Tell them:

1. Use the consumer app or website, not an API. API answers differ from what buyers see.
2. Use a temporary or incognito chat so their history doesn't change the answer. Never ask while logged in as someone who works on the brand without temporary mode.
3. Copy each answer with the app's copy button, which keeps links, and paste it into the file named in the pack.
4. Answer files must contain the answer only. Leave the question out.

## Samples

AI answers vary from run to run. For the 15 core prompts, collect 3 samples per engine where possible, each in a fresh chat: `p07.md`, `p07-2.md`, `p07-3.md`. The scorer groups samples by prompt and reports how many of the runs named each brand.

## Quick mode

Quick mode is the 15 core prompts on Claude + one hand-collected engine (usually ChatGPT). Label every number in the report "quick mode: directional only".

## Country

If the brand sells in several markets, ask the user to run 5 core prompts from a second country (VPN or colleague) into `audit/answers/<engine>-<country>/`. Report differences separately.
