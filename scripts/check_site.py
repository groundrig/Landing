#!/usr/bin/env python3
"""Validate the Groundrig landing site for GitHub Pages."""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REQUIRED = [
    SITE / "index.html",
    SITE / "styles.css",
    SITE / "favicon.svg",
    SITE / ".nojekyll",
]
TEXT_GLOBS = [
    "README.md",
    "site/**/*",
    "scripts/**/*",
    ".github/**/*",
]
FORBIDDEN_DASHES = ("\u2014", "\u2013")
FORBIDDEN_SNIPPETS = (
    "github.com/groundrig/Groundrig",
    "github.com/groundrig/groundrig",
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        mapping = {key: value or "" for key, value in attrs}
        if "id" in mapping and mapping["id"]:
            self.ids.add(mapping["id"])
        for attr in ("href", "src"):
            if attr in mapping:
                self.refs.append((attr, mapping[attr]))


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def iter_text_files() -> list[Path]:
    files: list[Path] = []
    for pattern in TEXT_GLOBS:
        files.extend(path for path in ROOT.glob(pattern) if path.is_file())
    return sorted(set(files))


def is_external(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https", "mailto"} or url.startswith("//")


def resolve_local(url: str, base: Path) -> Path | None:
    parsed = urlparse(url)
    path = unquote(parsed.path)
    if path in {"", ".", "./"}:
        return SITE / "index.html"
    if path.startswith("/"):
        return None
    target = (base / path).resolve()
    try:
        target.relative_to(SITE.resolve())
    except ValueError:
        return None
    if target.is_dir():
        index = target / "index.html"
        return index if index.exists() else target
    return target


def main() -> int:
    errors: list[str] = []

    for path in REQUIRED:
        if not path.exists():
            fail(errors, f"missing required file: {path.relative_to(ROOT)}")

    html_path = SITE / "index.html"
    css_path = SITE / "styles.css"
    if html_path.exists() and css_path.exists():
        html = html_path.read_text(encoding="utf-8")
        css = css_path.read_text(encoding="utf-8")
        parser = PageParser()
        parser.feed(html)

        if 'href="./styles.css"' not in html:
            fail(errors, "index.html must link styles with href=\"./styles.css\"")
        if 'href="./favicon.svg"' not in html:
            fail(errors, "index.html must link the favicon with href=\"./favicon.svg\"")
        if re.search(r"""(?:href|src)=["']/(?!/)""", html):
            fail(errors, "index.html uses a root-absolute local URL")
        if re.search(r"""url\((['"]?)/""", css):
            fail(errors, "styles.css uses a root-absolute local URL")

        for attr, url in parser.refs:
            if not url or url.startswith("data:"):
                continue
            if is_external(url):
                fail(errors, f"unexpected external {attr}: {url}")
                continue
            parsed = urlparse(url)
            if parsed.path.startswith("/"):
                fail(errors, f"root-absolute {attr}: {url}")
                continue
            if parsed.fragment and (parsed.path in {"", ".", "./"} or url.startswith("#")):
                if parsed.fragment not in parser.ids:
                    fail(errors, f"broken hash link: {url}")
                continue
            target = resolve_local(url, SITE)
            if target is None or not target.exists():
                fail(errors, f"broken local {attr}: {url}")
            if parsed.fragment and parsed.fragment not in parser.ids:
                fail(errors, f"broken hash link: {url}")

        for fragment_id in ("content", "surfaces", "workflow", "patterns", "guardrails"):
            if fragment_id not in parser.ids:
                fail(errors, f"missing section id: {fragment_id}")

    for path in iter_text_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT)
        for dash in FORBIDDEN_DASHES:
            if dash in text:
                fail(errors, f"{rel} contains a forbidden dash character")
        if path.name != "check_site.py":
            for snippet in FORBIDDEN_SNIPPETS:
                if snippet in text:
                    fail(errors, f"{rel} links to the private Groundrig repository")

    if errors:
        print("Site check failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("Site check passed:")
    print("  - required HTML, CSS, favicon, and .nojekyll files exist")
    print("  - relative asset links resolve")
    print("  - local hash links resolve")
    print("  - no em-dashes or en-dashes in site, workflow, script, or README files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
