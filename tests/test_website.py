"""Static checks for the GitHub Pages documentation site.

RU: Статические проверки сайта документации — страницы, ссылки, отсутствие JS.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

WEBSITE_DIR = Path(__file__).resolve().parent.parent / "docs" / "website"
PAGES = (
    "index.html",
    "quickstart.html",
    "api.html",
    "examples.html",
    "deployment.html",
    "faq.html",
    "404.html",
)
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "data:", "#")


class _LinkCollector(HTMLParser):
    """Collect ``href``/``src`` values from an HTML document."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.links.append(value)


def _links(page: Path) -> list[str]:
    parser = _LinkCollector()
    parser.feed(page.read_text(encoding="utf-8"))
    return parser.links


def test_required_pages_exist() -> None:
    for name in PAGES:
        assert (WEBSITE_DIR / name).is_file(), f"missing page: {name}"


def test_internal_links_resolve() -> None:
    for name in PAGES:
        for link in _links(WEBSITE_DIR / name):
            if link.startswith(EXTERNAL_PREFIXES):
                continue
            target = link.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            assert (WEBSITE_DIR / target).exists(), f"{name}: broken link {link}"


def test_site_has_no_client_side_javascript() -> None:
    assert not (WEBSITE_DIR / "js").exists(), "docs site must stay JS-free"
    for name in PAGES:
        text = (WEBSITE_DIR / name).read_text(encoding="utf-8")
        assert "<script" not in text.lower(), f"{name}: unexpected <script>"


def test_sitemap_is_valid_xml() -> None:
    root = ET.parse(WEBSITE_DIR / "sitemap.xml").getroot()
    assert root.tag.endswith("urlset")
    locations = [node.text for node in root.iter() if node.tag.endswith("loc")]
    assert len(locations) >= len(PAGES) - 1
