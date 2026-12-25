#!/usr/bin/env python3
"""Sanity checks for index.html (stdlib only).

  * every inline <script> matches a sha256 hash in the page's CSP, so an edit
    to the quick-exit script can't silently disable it
  * every target="_blank" link carries rel="noopener noreferrer"
  * every in-page link (href="#...") points at an id that exists
  * block tags (div, section, main, nav, header, footer) are balanced
  * nothing loads from another site (no external script, stylesheet, image,
    frame or media), and the page never touches document.cookie
  * every outside link uses https://

Usage: python3 tools/check_page.py [path]   (exit 1 on any problem)
Prints the hash to paste into the CSP when the script changed.
"""
import base64
import hashlib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BLOCKS = {"div", "section", "main", "nav", "header", "footer"}
# Tags and attributes that make the browser fetch something when the page loads.
LOADERS = {
    "script": ("src",), "link": ("href",), "img": ("src", "srcset"),
    "iframe": ("src",), "embed": ("src",), "object": ("data",),
    "audio": ("src",), "video": ("src", "poster"), "source": ("src", "srcset"),
}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.csp = None
        self.scripts = []
        self.ids = set()
        self.anchors = []
        self.blank_links = []
        self.external_loads = []
        self.plain_http = []
        self.stack = []
        self.problems = []
        self._in_script = False
        self._script = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy":
            self.csp = a.get("content", "")
        if tag == "a":
            href = a.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                self.anchors.append(href[1:])
            if a.get("target") == "_blank":
                self.blank_links.append((href, set((a.get("rel") or "").split())))
        if tag in LOADERS:
            for attr in LOADERS[tag]:
                url = (a.get(attr) or "").strip()
                if tag == "link" and (a.get("rel") or "").lower() in {"canonical", "alternate"}:
                    continue
                if re.match(r"(https?:)?//", url, re.I):
                    self.external_loads.append(f"<{tag} {attr}={url}>")
        for attr in ("href", "src", "action"):
            if (a.get(attr) or "").lower().startswith("http://"):
                self.plain_http.append(a[attr])
        if tag == "script" and "src" not in a:
            self._in_script, self._script = True, []
        if tag in BLOCKS:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag == "script" and self._in_script:
            self.scripts.append("".join(self._script))
            self._in_script = False
        if tag in BLOCKS:
            if not self.stack or self.stack[-1][0] != tag:
                opened = self.stack[-1] if self.stack else None
                self.problems.append(f"line {self.getpos()[0]}: </{tag}> closes {opened}")
            else:
                self.stack.pop()

    def handle_data(self, data):
        if self._in_script:
            self._script.append(data)


def check(path: Path) -> list:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    problems = list(parser.problems)
    problems += [f"unclosed <{tag}> from line {line}" for tag, line in parser.stack]
    allowed = set(re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", parser.csp or ""))
    if parser.scripts and parser.csp is None:
        problems.append("inline scripts present but no Content-Security-Policy meta")
    for body in parser.scripts:
        digest = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()
        if parser.csp is not None and digest not in allowed:
            problems.append(f"inline script hash not in CSP; use 'sha256-{digest}'")
    for href, rel in parser.blank_links:
        if not {"noopener", "noreferrer"} <= rel:
            problems.append(f'target="_blank" link without rel="noopener noreferrer": {href}')
    for load in parser.external_loads:
        problems.append(f"loads something from another site: {load}")
    for url in parser.plain_http:
        problems.append(f"plain http:// link (use https://): {url}")
    if any("document.cookie" in body for body in parser.scripts):
        problems.append("an inline script touches document.cookie")
    for anchor in parser.anchors:
        if anchor not in parser.ids:
            problems.append(f"link to #{anchor} but no element has that id")
    return problems


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "index.html")
    problems = check(path)
    for problem in problems:
        print(problem)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
