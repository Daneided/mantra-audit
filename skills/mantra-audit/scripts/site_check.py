#!/usr/bin/env python3
"""Check whether AI engines can read a site: crawler access, JS-only pages, metadata, schema, llms.txt, sitemap, pricing.

Usage: python3 site_check.py example.com [--crawl 30] [--out audit/site-check.json]

Read-only: it sends ordinary GET requests, a few per AI user agent, and up to --crawl pages from the sitemap.
"""
import argparse
import ipaddress
import json
import socket
import zlib
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
# (robots token, user agent sent, kind). Search and user-fetch bots decide whether you can be cited; training bots are a policy choice.
AI_BOTS = [
    ("OAI-SearchBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot", "search"),
    ("ChatGPT-User", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot", "user"),
    ("GPTBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot", "training"),
    ("PerplexityBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", "search"),
    ("Perplexity-User", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)", "user"),
    ("Claude-SearchBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)", "search"),
    ("Claude-User", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +https://www.anthropic.com)", "user"),
    ("ClaudeBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)", "training"),
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "search"),
    ("Google-Extended", None, "training"),
    ("Bingbot", "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "search"),
    ("Applebot-Extended", None, "training"),
    ("CCBot", None, "training"),
]
PRICE_RE = re.compile(r"(?:[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?(?:USD|EUR|GBP|USDC)\b|\bfree\b)", re.I)
CHALLENGE_RE = re.compile(r"cf-chl|challenge-platform|just a moment|attention required|captcha|access denied", re.I)


class Page(HTMLParser):
    """Collects visible text, title, meta, links and JSON-LD from one HTML document."""
    SKIP = {"script", "style", "noscript", "template", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.links, self.jsonld, self.meta = [], [], [], {}
        self.title, self.canonical, self.h1 = "", "", 0
        self._skip, self._in_title, self._ld = 0, False, None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in self.SKIP:
            self._skip += 1
            if tag == "script" and "ld+json" in a.get("type", ""):
                self._ld = []
        elif tag == "title":
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href", "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
            if tag == "script" and self._ld is not None:
                self.jsonld.append("".join(self._ld))
                self._ld = None
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        elif self._in_title:
            self.title += data
        elif not self._skip:
            self.text.append(data)

    @property
    def words(self):
        return len(" ".join(self.text).split())

    def schema_types(self):
        types = []

        def walk(x):
            if isinstance(x, dict):
                t = x.get("@type")
                types.extend(t if isinstance(t, list) else [t] if t else [])
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        for raw in self.jsonld:
            try:
                walk(json.loads(raw))
            except json.JSONDecodeError:
                types.append("INVALID_JSON")
        return sorted(set(types))


CTX = ssl.create_default_context()
MAX_BYTES = 3_000_000
SITE = {"host": ""}  # set in main(); every fetch must stay on this site or its subdomains


def allowed(url):
    """Only http(s), only the audited site and its subdomains, never private, loopback or link-local addresses."""
    u = urlparse(url)
    host = (u.hostname or "").lower()
    root = SITE["host"].removeprefix("www.")
    if u.scheme not in ("http", "https") or not host:
        return False
    if root and not (host == root or host.endswith("." + root)):
        return False
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
    except (socket.gaierror, ValueError):
        return False
    return True


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise urllib.error.HTTPError(newurl, 403, "redirect to a disallowed URL", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX), SafeRedirect)


def read_body(r):
    raw = r.read(MAX_BYTES)
    if r.headers.get("Content-Encoding") == "gzip":
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        raw = d.decompress(raw, MAX_BYTES)  # hard cap on decompressed size
    return raw


def fetch(url, ua=BROWSER_UA, timeout=15):
    """Returns (status, final_url, headers, body_text). status 0 = network error or disallowed URL."""
    if not allowed(url):
        return 0, url, {}, "disallowed URL"
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Encoding": "gzip"})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            raw = read_body(r)
            return r.status, r.geturl(), dict(r.headers), raw.decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read(200_000).decode("utf-8", "replace")
        except Exception:
            pass
        return e.code, url, dict(e.headers or {}), body
    except Exception as e:
        return 0, url, {}, str(e)


def parse(html):
    p = Page()
    try:
        p.feed(html)
    except Exception:
        pass
    return p


def check(results, cid, status, msg, **data):
    results.append({"check": cid, "status": status, "message": msg, **data})
    icon = {"pass": "✓", "warn": "!", "fail": "✗", "info": "·"}[status]
    print(f"  {icon} {cid:<18} {msg}")


def robots_checks(base, results):
    status, _, _, body = fetch(urljoin(base, "/robots.txt"))
    sitemaps = []
    if status != 200 or "<html" in body[:500].lower():
        check(results, "robots-ai", "warn", f"no robots.txt (HTTP {status}); every crawler is allowed by default")
        return sitemaps
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    sitemaps = [l.split(":", 1)[1].strip() for l in body.splitlines() if l.lower().startswith("sitemap:")]
    blocked = {kind: [] for kind in ("search", "user", "training")}
    for token, _, kind in AI_BOTS:
        if not rp.can_fetch(token, urljoin(base, "/")):
            blocked[kind].append(token)
    if blocked["search"] or blocked["user"]:
        check(results, "robots-ai", "fail", "robots.txt blocks AI search/user bots: " + ", ".join(blocked["search"] + blocked["user"]), blocked=blocked)
    elif blocked["training"]:
        check(results, "robots-ai", "warn", "robots.txt blocks training bots only (policy choice): " + ", ".join(blocked["training"]), blocked=blocked)
    else:
        check(results, "robots-ai", "pass", "robots.txt allows the major AI crawlers")
    return sitemaps


def cdn_checks(base, results):
    ok_status, _, _, ok_body = fetch(base)
    browser_challenged = bool(CHALLENGE_RE.search(ok_body[:5000]))
    bad = []
    for token, ua, kind in AI_BOTS:
        if not ua or kind == "training":
            continue
        status, _, _, body = fetch(base, ua=ua)
        if status in (401, 403, 429, 503) or (status == 200 and not browser_challenged and CHALLENGE_RE.search(body[:5000])):
            bad.append(f"{token} (HTTP {status})")
        time.sleep(0.3)
    if bad and ok_status == 200:
        check(results, "cdn-ai", "fail", "browser gets 200 but these AI agents are blocked or challenged: " + ", ".join(bad), blocked=bad)
    elif bad:
        check(results, "cdn-ai", "warn", f"site returned {ok_status} to a browser too; AI agents: " + ", ".join(bad))
    else:
        check(results, "cdn-ai", "pass", "AI user agents get the same response as a browser")


def page_checks(base, results):
    status, final, headers, html = fetch(base)
    if status != 200:
        check(results, "homepage", "fail", f"homepage returned HTTP {status}")
        return None
    p = parse(html)
    host = urlparse(final).hostname
    robots_meta = (p.meta.get("robots", "") + " " + headers.get("X-Robots-Tag", "")).lower()
    if "noindex" in robots_meta:
        check(results, "noindex", "fail", "homepage is set to noindex")
    words = p.words
    if words < 150:
        check(results, "no-js-text", "fail", f"only {words} words of text without JavaScript; most AI crawlers will see an empty page", words=words)
    elif words < 400:
        check(results, "no-js-text", "warn", f"{words} words of text without JavaScript; thin for AI to quote", words=words)
    else:
        check(results, "no-js-text", "pass", f"{words} words readable without JavaScript", words=words)
    t = p.title.strip()
    check(results, "title", "pass" if 15 <= len(t) <= 70 else "warn", f"title ({len(t)} chars): {t[:80] or 'missing'}")
    d = p.meta.get("description", "").strip()
    check(results, "meta-description", "pass" if 70 <= len(d) <= 170 else "warn", f"meta description ({len(d)} chars): {d[:90] or 'missing'}")
    can = p.canonical
    if not can:
        check(results, "canonical", "warn", "no canonical link")
    elif urlparse(urljoin(final, can)).hostname != host:
        check(results, "canonical", "warn", f"canonical points to another host: {can}")
    else:
        check(results, "canonical", "pass", f"canonical: {can}")
    og = [k for k in ("og:title", "og:description", "og:image") if not p.meta.get(k)]
    check(results, "og", "warn" if og else "pass", "missing " + ", ".join(og) if og else "Open Graph title, description and image set")
    types = p.schema_types()
    if not types:
        check(results, "schema", "warn", "no JSON-LD structured data")
    else:
        check(results, "schema", "fail" if "INVALID_JSON" in types else "pass", "JSON-LD types: " + ", ".join(types), types=types)
    check(results, "h1", "pass" if p.h1 == 1 else "warn", f"{p.h1} <h1> elements")
    return p, final


def llms_check(base, results):
    status, _, headers, body = fetch(urljoin(base, "/llms.txt"))
    is_text = status == 200 and "<html" not in body[:300].lower()
    check(results, "llms-txt", "pass" if is_text else "warn",
          f"/llms.txt found ({len(body.split())} words)" if is_text else "no /llms.txt (optional, but cheap and read by some agents)")


def sitemap_urls(base, sitemaps, limit=2000, max_files=20):
    queue = [u for u in (sitemaps or [urljoin(base, "/sitemap.xml")]) if allowed(u)]
    urls, lastmods, seen = [], [], set()
    while queue and len(urls) < limit and len(seen) < max_files:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        status, _, _, body = fetch(sm)
        if status != 200:
            continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
        lastmods += re.findall(r"<lastmod>\s*([\d-]{10})", body)
        if "<sitemapindex" in body:
            queue += [u for u in locs if allowed(u)]
        else:
            urls += [u for u in locs if urlparse(u).scheme in ("http", "https")]
    return urls, lastmods


def sitemap_check(base, sitemaps, results):
    offsite = [u for u in sitemaps if not allowed(u)]
    if sitemaps and len(offsite) == len(sitemaps):
        check(results, "sitemap-host", "fail", "robots.txt points to a sitemap on another host: " + ", ".join(offsite[:3]))
        sitemaps = []
    urls, lastmods = sitemap_urls(base, sitemaps)
    if not urls:
        check(results, "sitemap", "fail", "no sitemap found (robots.txt Sitemap: line or /sitemap.xml)")
        return []
    newest = max(lastmods) if lastmods else None
    stale = newest and time.strftime("%Y-%m-%d", time.gmtime(time.time() - 90 * 86400)) > newest
    check(results, "sitemap", "warn" if (stale or not newest) else "pass",
          f"{len(urls)} URLs; newest lastmod {newest or 'missing'}" + (" (over 90 days old)" if stale else ""), urls=len(urls))
    return urls


def pricing_check(base, home, urls, results):
    cands = [u for u in urls if "pric" in u.lower()]
    if not cands and home:
        cands = [u for u in (urljoin(base, h) for h in home[0].links if "pric" in h.lower()) if allowed(u)]
    if not cands:
        check(results, "pricing-text", "info", "no pricing page found (fine if pricing isn't public)")
        return
    status, _, _, html = fetch(cands[0])
    text = " ".join(parse(html).text) if status == 200 else ""
    hits = PRICE_RE.findall(text)
    check(results, "pricing-text", "pass" if hits else "warn",
          f"{cands[0]}: prices readable as text ({', '.join(sorted(set(hits))[:4])})" if hits
          else f"{cands[0]}: no price in plain text; AI will quote third-party pages instead")


def crawl(urls, n, results):
    issues = []
    for u in urls[:n]:
        if not allowed(u):
            issues.append({"url": u, "issue": "listed in the sitemap but on another host"})
            continue
        status, final, headers, html = fetch(u)
        if status != 200:
            issues.append({"url": u, "issue": f"HTTP {status}"})
            continue
        p = parse(html)
        if "noindex" in (p.meta.get("robots", "") + headers.get("X-Robots-Tag", "")).lower():
            issues.append({"url": u, "issue": "noindex but listed in sitemap"})
        if not p.canonical:
            issues.append({"url": u, "issue": "no canonical"})
        if p.words < 150:
            issues.append({"url": u, "issue": f"{p.words} words without JavaScript"})
        if not p.title.strip():
            issues.append({"url": u, "issue": "no title"})
        time.sleep(0.2)
    done = min(n, len(urls))
    if not done:
        return
    check(results, "crawl", "warn" if issues else "pass",
          f"{done} sitemap pages checked, {len(issues)} issues" + (": " + "; ".join(f"{i['url']} ({i['issue']})" for i in issues[:4]) if issues else ""),
          issues=issues)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--crawl", type=int, default=30)
    ap.add_argument("--out", default="audit/site-check.json")
    a = ap.parse_args()
    base = a.domain if a.domain.startswith("http") else "https://" + a.domain
    base = base.rstrip("/") + "/"
    SITE["host"] = (urlparse(base).hostname or "").lower()
    print(f"Checking {base}")
    results = []
    status, final, _, _ = fetch(base)
    if status == 0:
        print(f"error: could not reach {base}", file=sys.stderr)
        sys.exit(1)
    base = urljoin(final, "/")
    SITE["host"] = (urlparse(base).hostname or SITE["host"]).lower()
    sitemaps = robots_checks(base, results)
    cdn_checks(base, results)
    home = page_checks(base, results)
    llms_check(base, results)
    urls = sitemap_check(base, sitemaps, results)
    pricing_check(base, home, urls, results)
    crawl(urls, a.crawl, results)
    summary = {s: sum(r["status"] == s for r in results) for s in ("fail", "warn", "pass")}
    out = {"site": base, "date": time.strftime("%Y-%m-%d"), "summary": summary, "checks": results}
    try:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        print(f"\n{summary['fail']} fail · {summary['warn']} warn · {summary['pass']} pass → wrote {a.out}")
    except OSError as e:
        print(f"could not write {a.out}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
