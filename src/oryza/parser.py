"""Reader extraction, fallback conversion, and numbered link indexing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urljoin

import trafilatura
from bs4 import BeautifulSoup
from markdownify import markdownify


@dataclass(frozen=True)
class Page:
    title: str
    markdown: str
    links: list[tuple[int, str, str]]


_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+[^)]*)?\)")


def _fallback(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"
    for node in soup.select("script, style, nav, footer, aside, noscript, svg, iframe"):
        node.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    return title, markdownify(str(root), heading_style="ATX", strip=["img"]).strip()


def parse_page(html: str, base_url: str, reader_mode: bool = True) -> Page:
    """Extract readable Markdown and attach sequential references to links."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"
    extracted = ""
    if reader_mode:
        extracted = trafilatura.extract(
            html,
            url=base_url,
            output_format="markdown",
            include_links=True,
            include_tables=True,
            include_comments=False,
            include_formatting=True,
        ) or ""
    # Short extraction results usually indicate an index page or sparse markup.
    if not reader_mode or len(extracted.strip()) < 120:
        title, extracted = _fallback(html)

    # Repeated destinations share one number in the quick-jump list.
    links: list[tuple[int, str, str]] = []
    seen: dict[str, int] = {}

    def annotate(match: re.Match[str]) -> str:
        label, raw_url = match.group(1).strip(), match.group(2).strip()
        absolute = urljoin(base_url, raw_url)
        if not absolute.startswith(("http://", "https://")):
            return match.group(0)
        number = seen.get(absolute)
        if number is None:
            number = len(links) + 1
            seen[absolute] = number
            links.append((number, label or absolute, absolute))
        return f"[{label}]({absolute}) [{number}]"

    rendered = _LINK_RE.sub(annotate, extracted)
    return Page(
        title or "Untitled page",
        rendered.strip() or "_This page has no readable content._",
        links,
    )
