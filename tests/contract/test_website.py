"""The website says everything the documentation says (``tools/website.py``).

The pages are generated here without running any example and without Sphinx, so these tests run
everywhere; the documentation workflow builds the HTML and treats a warning as an error.
"""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest
from tools import website

import pyxtpanel as xt

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return website.write_sources(tmp_path_factory.mktemp("website") / "source", execute=False)


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_every_part_and_annex_of_the_documentation_is_a_page(source: Path) -> None:
    document = text_of(ROOT / "docs" / "documentation.md")
    headings = re.findall(r"^## (?:Annex )?[0-9A-E]\. .+$", document, re.M)
    assert len(headings) == len(website.PARTS)
    for page in website.PARTS.values():
        assert text_of(source / f"{page}.md").startswith("# ")


def test_a_heading_without_a_page_is_refused() -> None:
    document = text_of(ROOT / "docs" / "documentation.md")
    with pytest.raises(SystemExit, match="no page for the heading"):
        website.split_document(document + "\n## A new part\n")


def test_the_links_between_pages_lead_somewhere(source: Path) -> None:
    broken = []
    for page in source.rglob("*.md"):
        prose = re.sub(r"^```.*?^```", "", text_of(page), flags=re.M | re.S)
        for target in re.findall(r"\]\(([^)#\s]+\.md)\)", prose):
            if not target.startswith("http") and not (page.parent / target).is_file():
                broken.append(f"{page.relative_to(source).as_posix()} -> {target}")
    assert not broken


def test_references_to_parts_become_links() -> None:
    line = "see part 7 and annex C, not `part 3` nor part 9.2"
    linked = website.link_references(line, "guide/concepts")
    assert linked == (
        "see [part 7](tests.md) and [annex C](../reference/errors.md), not `part 3` nor part 9.2"
    )


def test_the_reference_lists_every_public_function_and_method(source: Path) -> None:
    listed = "\n".join(text_of(p) for p in (source / "reference").glob("*.rst"))
    names = set(re.findall(r"^   ([\w.]+)$", listed, re.M))
    functions = {n for n in xt.__all__ if inspect.isfunction(getattr(xt, n))}
    methods = {
        f"PanelData.{n}"
        for n, v in inspect.getmembers(xt.PanelData)
        if not n.startswith("_") and (callable(v) or isinstance(v, property))
    }
    assert functions | methods <= names


def test_the_home_page_is_filled(source: Path) -> None:
    home = text_of(source / "index.md")
    assert "{{" not in home
    assert f"version = {{{xt.__version__}}}" in home


def test_the_gallery_shows_every_figure_kind(source: Path) -> None:
    from pyxtpanel.plot import KINDS

    page = text_of(source / "examples" / "figures.md")
    for name in KINDS.names():
        assert f"plot('{name}'" in page
