#!/usr/bin/env python3
"""Check how PostHog is installed on a page: static fetch always, headless browser when available.

Original to this repository (the page checks follow PostHog/skills
posthog-debugger, MIT). Python 3.9, standard library only; Playwright is optional.

    python3 ph_page_check.py --url https://<client domain>/ --expected-host <the client's proxy host, if it has one>

Static mode (always): fetches the page HTML like curl would (a read; no form is submitted) and
reports the PostHog script sources, the init token (masked), the api_host, GTM container ids and
other tag markers found in the HTML. Browser mode (`--browser`, optional): if the `playwright`
package and a browser are installed, loads the page headless, lists PostHog network hosts and runs
ph_inspect.js. If Playwright is not available the browser checks are reported `unknown`; they are
never reported as pass.

Statuses are plain words: pass, fail, unknown, not_applicable. No emojis. Tokens are masked.
Exit codes: 0 no fail, 1 at least one fail, 2 the page could not be fetched.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STANDARD_HOSTS = ("us.i.posthog.com", "eu.i.posthog.com", "app.posthog.com", "us.posthog.com", "eu.posthog.com")
PH_PATHS = ("/e/", "/capture/", "/s/", "/flags/", "/decide/", "/batch/", "/array/phc_")


def mask(token):
    token = token or ""
    return token[:8] + "... (" + str(len(token)) + " chars)" if len(token) > 8 else "unknown"


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "analytics-check/1.0", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(4_000_000).decode("utf-8", "replace")


def analyze_html(html, expected_host=None):
    """Return a list of (check, status, evidence) from the page HTML. Pure function, no network."""
    results = []
    scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html, re.I)
    ph_scripts = [s for s in scripts if "posthog" in s.lower() or "/array/phc_" in s]
    inline_init = re.search(r"posthog\.init\(\s*['\"](phc_[A-Za-z0-9]+)['\"]\s*,\s*\{(.*?)\}\s*\)", html, re.S)
    token = inline_init.group(1) if inline_init else None
    api_host = None
    if inline_init:
        m = re.search(r"api_host\s*:\s*['\"]([^'\"]+)['\"]", inline_init.group(2))
        api_host = m.group(1) if m else None
    if not token:
        m = re.search(r"/array/(phc_[A-Za-z0-9]+)/", html)
        token = m.group(1) if m else None
    found = bool(ph_scripts or inline_init or token or "_POSTHOG_REMOTE_CONFIG" in html)
    results.append(("posthog_present_in_html", "pass" if found else "unknown",
                    "script sources: %s; init token: %s" % (ph_scripts[:3] or "none", mask(token) if token else "none")
                    + ("" if found else " (it may be injected by GTM after load: static HTML cannot see that)")))
    if api_host:
        host = urllib.parse.urlsplit(api_host if "//" in api_host else "//" + api_host).hostname
        kind = "standard PostHog cloud" if host in STANDARD_HOSTS else "custom host or proxy"
        if expected_host:
            ok = host == expected_host
            results.append(("api_host_is_expected_proxy", "pass" if ok else "fail",
                            "api_host %s (%s); expected %s" % (host, kind, expected_host)))
        else:
            results.append(("api_host_is_expected_proxy", "unknown",
                            "api_host %s (%s); no --expected-host given, so it was not compared" % (host, kind)))
    else:
        results.append(("api_host_is_expected_proxy", "unknown", "no api_host in the inline init (it may be set by a tag or a bundle)"))
    gtm = sorted(set(re.findall(r"GTM-[A-Z0-9]{4,8}", html)))
    results.append(("gtm_containers", "pass" if gtm else "unknown", "found: " + (", ".join(gtm) if gtm else "none in the HTML")))
    other = []
    if "connect.facebook.net" in html or "fbq(" in html:
        other.append("meta pixel")
    if "analytics.tiktok.com" in html or "ttq.load" in html:
        other.append("tiktok pixel")
    if re.search(r"\bAW-\d{6,}", html):
        other.append("google ads tag id")
    if "googletagmanager.com/gtag/js" in html:
        other.append("gtag.js")
    results.append(("other_tags_in_html", "pass", ", ".join(other) if other else "none seen in the HTML (tags added by GTM do not show here)"))
    if "?__posthog_debug" in html:
        results.append(("debug_param_in_html", "unknown", "page source mentions the debug parameter"))
    return results


def browser_checks(url):
    """Optional headless check. Returns (status, evidence, details)."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return "unknown", "playwright is not installed on this runtime; browser-only checks were not run", None
    hosts = set()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.on("request", lambda r: hosts.add(urllib.parse.urlsplit(r.url).hostname or "")
                    if any(p in r.url for p in PH_PATHS) else None)
            page.goto(url, wait_until="networkidle", timeout=45000)
            details = page.evaluate(open(os.path.join(HERE, "ph_inspect.js")).read())
            browser.close()
    except Exception as exc:  # a browser that cannot start is an unknown, not a failure of the site
        return "unknown", "browser could not run: " + exc.__class__.__name__ + ": " + str(exc)[:200], None
    details = dict(details or {})
    details["posthog_network_hosts"] = sorted(h for h in hosts if h)
    return "pass", "ran ph_inspect.js headless", details


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a page's PostHog install (static, optional headless).")
    ap.add_argument("--url", required=True)
    ap.add_argument("--expected-host", help="host the site should send PostHog traffic to (the client's proxy, if it has one)")
    ap.add_argument("--browser", action="store_true", help="also try headless Playwright if installed (optional)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--html-file", help="analyse a saved HTML file instead of fetching (offline use)")
    args = ap.parse_args(argv)
    try:
        html = open(args.html_file, encoding="utf-8").read() if args.html_file else fetch(args.url)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print("FETCH ERROR: " + exc.__class__.__name__ + ": " + str(exc)[:200], file=sys.stderr)
        return 2
    results = analyze_html(html, args.expected_host)
    details = None
    if args.browser:
        status, evidence, details = browser_checks(args.url)
        results.append(("browser_inspection", status, evidence))
        if details:
            for issue in details.get("issues", []):
                results.append(("browser_issue", "fail", issue))
            for note in details.get("unknown", []):
                results.append(("browser_note", "unknown", note))
    else:
        results.append(("browser_inspection", "unknown", "not requested (optional); run with --browser if Playwright is installed"))
    failed = [r for r in results if r[1] == "fail"]
    if args.format == "json":
        print(json.dumps({"url": args.url, "results": [dict(check=c, status=s, evidence=e) for c, s, e in results],
                          "browser": details}, indent=2))
    else:
        print("PostHog page check: " + args.url)
        for check, status, evidence in results:
            print("  %-28s %-8s %s" % (check, status, evidence))
        if details:
            print("  browser details: " + json.dumps(details))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
