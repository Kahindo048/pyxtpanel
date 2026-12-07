"""Build the documentation website from the files of the repository.

    python -m tools.website              # build/website/html; a Sphinx warning is an error
    python -m tools.website --serve      # build, then serve it on http://127.0.0.1:8000
    python -m tools.website --sources    # only write the pages, in build/website/source

Needs the extras ``plot`` and ``docs``.  Nothing on the site is written twice:

* the user guide and the annexes are the parts of ``docs/documentation.md``, one page each;
* the API reference is listed from the package itself (``__all__``, ``PanelData``, the registry of
  tests), so a new function appears without editing anything;
* the output of the examples, of the home page and the figures of the gallery are produced by running
  the code while the site is built.

Only the pages of ``docs/website`` (home, ecosystem, section introductions) are written for the site.
Everything is generated under ``build/``, which git ignores.
"""

from __future__ import annotations

import argparse
import ast
import functools
import http.server
import inspect
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "docs" / "website"
BUILD = ROOT / "build" / "website"
REPOSITORY = "https://github.com/Kahindo048/pyxtpanel"

#: Page of each part (0 to 9) and annex (A to E) of docs/documentation.md.
PARTS = {
    "0": "getting-started",
    "1": "guide/concepts",
    "2": "guide/declaring",
    "3": "guide/operators",
    "4": "guide/describing",
    "5": "guide/exploring",
    "6": "guide/figures",
    "7": "guide/tests",
    "8": "guide/estimation-packages",
    "9": "validation/method",
    "A": "reference/functions",
    "B": "reference/test-cards",
    "C": "reference/errors",
    "D": "validation/stata-behaviours",
    "E": "validation/journal",
}

#: Other documents of the repository that are pages of the site: source -> page.
COPIES = {
    "CHANGELOG.md": "changelog",
    "docs/stata_map.md": "validation/stata-map",
    "docs/size_power.md": "validation/size-power",
    "docs/performance.md": "validation/performance",
    "docs/performance_tables.md": "validation/performance-tables",
    "docs/performance_stata.md": "validation/performance-stata",
}
#: Titles of the files that are a bare table.
TITLES = {
    "docs/performance_tables.md": "Performance tables",
    "docs/performance_stata.md": "Performance against Stata",
}

_HEADING = re.compile(r"^## (?:Annex )?([0-9A-E])\. (.+)$")
_REFERENCE = re.compile(r"\b([Pp]arts?|[Aa]nnex(?:es)?) ([0-9]|[A-E])\b(?!\.\d)")


# ------------------------------------------------------------------ the documentation, by part


def _outside_code(text: str, change: Callable[[str], str]) -> str:
    """Apply ``change`` to every line that is not inside a fenced code block."""
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
        else:
            out.append(line if fenced else change(line))
    return "\n".join(out)


def split_document(text: str) -> dict[str, tuple[str, str]]:
    """``{key: (title, body)}`` of the parts and annexes; a heading with no page is an error."""
    found: dict[str, tuple[str, list[str]]] = {}
    current: list[str] | None = None
    fenced = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            match = _HEADING.match(line)
            if match is None or match.group(1) not in PARTS:
                raise SystemExit(f"documentation.md: no page for the heading {line!r}")
            key, title = match.group(1), match.group(2)
            title = f"Annex {key}. {title}" if key.isalpha() else f"{key}. {title}"
            current = []
            found[key] = (title, current)
        elif not fenced and line == "# Annexes":
            continue
        elif current is not None:
            current.append(line)
    missing = sorted(set(PARTS) - set(found))
    if missing:
        raise SystemExit(f"documentation.md: parts {missing} are gone; update tools/website.py")
    return {key: (title, "\n".join(body).strip()) for key, (title, body) in found.items()}


def link_references(line: str, page: str) -> str:
    """Turn "part 7" and "annex C" into links, outside code, links and headings."""
    if line.startswith("#"):
        return line

    def link(match: re.Match[str]) -> str:
        target = PARTS[match.group(2)]
        if target == page:
            return match.group(0)
        path = os.path.relpath(f"{target}.md", Path(page).parent).replace("\\", "/")
        return f"[{match.group(0)}]({path})"

    pieces = re.split(r"(`[^`]*`|\[[^\]]*\]\([^)]*\))", line)
    pieces[::2] = [_REFERENCE.sub(link, piece) for piece in pieces[::2]]
    return "".join(pieces)


def part_page(page: str, title: str, body: str) -> str:
    """Return the Markdown of one page: headings one level up, references linked."""
    body = body.replace("```python skip", "```python")
    body = _outside_code(body, lambda line: line[1:] if re.match(r"#{3,} ", line) else line)
    body = _outside_code(body, lambda line: link_references(line, page))
    return f"# {title}\n\n{body}\n"


def copied_page(source: str) -> str:
    """Return a document of the repository with its links pointing to the pages of the site."""
    text = (ROOT / source).read_text(encoding="utf-8")
    page = COPIES[source]
    for other, target in COPIES.items():
        name = Path(other).name
        path = os.path.relpath(f"{target}.md", Path(page).parent).replace("\\", "/")
        text = text.replace(f"]({name})", f"]({path})")
    if source in TITLES:
        text = f"# {TITLES[source]}\n\n{text}"
    if source == "docs/performance.md":
        text += "\n```{toctree}\n:hidden:\n\nperformance-tables\nperformance-stata\n```\n"
    return text


# ------------------------------------------------------------------ API reference


def _heading(title: str, underline: str = "=") -> str:
    return f"{title}\n{underline * len(title)}\n"


def _summary(module: str, names: list[str]) -> str:
    lines = "".join(f"   {name}\n" for name in names)
    return (
        f".. currentmodule:: {module}\n\n"
        f".. autosummary::\n   :toctree: generated\n   :nosignatures:\n\n{lines}"
    )


def _page(title: str, intro: str, groups: list[tuple[str, str, list[str]]]) -> str:
    """An rst page: ``groups`` is ``(heading, module, names)``; empty groups are left out."""
    blocks = [_heading(title), intro + "\n"]
    for heading, module, names in groups:
        if names:
            blocks += [_heading(heading, "-"), _summary(module, names)]
    return "\n".join(blocks)


#: Groups of the functions and methods; a name that is in none goes to the first group.
_GROUPS = {
    "Declaring, selecting, converting": (),
    "Describing": ("xtdescribe", "xtsum", "xttab", "xttrans", "xtcorr", "missing_report"),
    "Operators and transformations": (
        "operate", "transform", "lag", "lead", "diff", "seasonal", "growth", "within", "between",
        "fod", "quasi_demean", "theta_re", "group_mean", "group_count", "group_size", "rolling",
        "cumulative", "align",
    ),
    "Exploring": (
        "attrition", "audit", "autocorr", "balance_cost", "complete_cases", "event_time",
        "gap_types", "gaps", "level_shifts", "residual_variation", "spells", "unbalancedness",
        "usable_equations", "variation", "within_outliers",
    ),
    "Statistical tests": (
        "causality", "cointegration", "cross_section_dependence", "list_tests", "run_test",
        "serial_correlation", "slope_heterogeneity", "test", "unit_root",
    ),
    "Figures": ("plot",),
    "Options": ("get_options", "option_context", "set_options"),
}  # fmt: skip


def grouped(names: list[str]) -> dict[str, list[str]]:
    """Sort names into the groups of the reference; no name is lost."""
    known = {name: group for group, members in _GROUPS.items() for name in members}
    first = next(iter(_GROUPS))
    out: dict[str, list[str]] = {group: [] for group in _GROUPS}
    for name in sorted(names):
        out[known.get(name, first)].append(name)
    return out


def reference_pages() -> dict[str, str]:
    """``{path: rst}`` of the API reference, listed from the package itself."""
    import pyxtpanel as xt
    from pyxtpanel import contract, diagnostics, extend, plot
    from pyxtpanel.diagnostics._core.spec import TESTS

    def functions(module: object) -> list[str]:
        names = module.__all__  # type: ignore[attr-defined]
        return [n for n in names if inspect.isfunction(getattr(module, n))]

    def classes(module: object) -> list[str]:
        names = module.__all__  # type: ignore[attr-defined]
        return [n for n in names if inspect.isclass(getattr(module, n))]

    members = [(n, v) for n, v in inspect.getmembers(xt.PanelData) if not n.startswith("_")]
    properties = [f"PanelData.{n}" for n, v in members if isinstance(v, property)]
    methods = [n for n, v in members if callable(v)]
    panel_groups = [
        (group, "pyxtpanel", [f"PanelData.{n}" for n in names])
        for group, names in grouped(methods).items()
    ]

    families: dict[str, list[str]] = {}
    for name, spec in sorted(TESTS.specs(), key=lambda p: (p[1].family, p[0])):
        families.setdefault(spec.family, []).append(name)
    listed = {name for names in families.values() for name in names}
    labels = {"unitroot": "Unit root", "crosssection": "Cross-sectional dependence"}
    test_groups = [
        (labels.get(family, family.capitalize()), "pyxtpanel.diagnostics", names)
        for family, names in families.items()
    ]
    others = sorted(set(functions(diagnostics)) - listed)
    test_groups.append(("Calling and registering tests", "pyxtpanel.diagnostics", others))

    index = _heading("API reference") + (
        "\nEvery public name of the package, with its parameters and results. "
        "The annexes at the end list the Stata, R and Python equivalents of each function.\n\n"
        ".. toctree::\n   :maxdepth: 1\n\n"
        "   panel-data\n   top-level\n   tests\n   results-errors\n   figures\n   extension\n"
        "   functions\n   test-cards\n   errors\n"
    )
    return {
        "reference/index.rst": index,
        "reference/panel-data.rst": _page(
            "PanelData",
            "The object returned by ``xtset``. It is immutable: every method returns a new object.",
            [("Properties", "pyxtpanel", properties), *panel_groups],
        ),
        "reference/top-level.rst": _page(
            "Top-level functions",
            "Called as ``xt.name(...)`` after ``import pyxtpanel as xt``.",
            [(g, "pyxtpanel", names) for g, names in grouped(functions(xt)).items()],
        ),
        "reference/tests.rst": _page(
            "Statistical tests",
            "The functions of ``pyxtpanel.diagnostics``. The guide says which one answers which "
            "question.",
            test_groups,
        ),
        "reference/results-errors.rst": _page(
            "Results and errors",
            "The classes a user meets: the results and the typed errors. The panel has "
            ":doc:`its own page <panel-data>`.",
            [
                ("Results and errors", "pyxtpanel", sorted(set(classes(xt)) - {"PanelData"})),
                (
                    "Results of the tests",
                    "pyxtpanel.diagnostics",
                    sorted(set(classes(diagnostics)) - {"TestResult"}),
                ),
            ],
        ),
        "reference/figures.rst": _page(
            "Figures",
            "The functions behind ``PanelData.plot``. The figures themselves are drawn by "
            "``pyxtviz``, installed by ``pyxtpanel[plot]``.",
            [("pyxtpanel.plot", "pyxtpanel.plot", [*functions(plot), *classes(plot)])],
        ),
        "reference/extension.rst": _page(
            "For authors of other packages",
            "What estimation and companion packages may rely on: the array contract and "
            "``pyxtpanel.extend``.",
            [
                ("pyxtpanel.contract", "pyxtpanel.contract", classes(contract)),
                ("pyxtpanel.extend", "pyxtpanel.extend", [*functions(extend), *classes(extend)]),
            ],
        ),
    }


# ------------------------------------------------------------------ code that is run for the site


def run(arguments: list[str]) -> str:
    """Run Python with ``arguments`` from the root of the repository and return what it prints."""
    done = subprocess.run(
        [sys.executable, *arguments],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "MPLBACKEND": "Agg"},
    )
    if done.returncode:
        raise SystemExit(f"{' '.join(arguments[:1])} failed:\n{done.stderr}")
    return done.stdout.rstrip()


def examples() -> list[Path]:
    """Return the scripts of ``examples/``, in order."""
    return sorted((ROOT / "examples").glob("[0-9]*.py"))


def example_page(path: Path, *, execute: bool) -> str:
    """One example: what it shows, its code and what it prints."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    title, _, description = (ast.get_docstring(tree) or path.stem).partition("\n")
    description = description.split("\nRun:")[0].strip()
    code = "\n".join(source.split("\n")[tree.body[0].end_lineno :]).strip()
    output = run([str(path)]) if execute else "(not run)"
    name = path.relative_to(ROOT).as_posix()
    return (
        f"# {title.rstrip('.')}\n\n{description}\n\n"
        f"Script: [{name}]({REPOSITORY}/blob/main/{name})\n\n"
        f"## Code\n\n```python\n{code}\n```\n\n## Output\n\n```text\n{output}\n```\n"
    )


def gallery_calls() -> dict[str, str]:
    """``{figure name: call}``, read from the code of ``tools/galerie.py``."""
    tree = ast.parse((ROOT / "tools" / "galerie.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Dict)
            and [getattr(t, "id", None) for t in node.targets] == ["figures"]
        ):
            return {
                ast.literal_eval(key): ast.unparse(value)  # type: ignore[arg-type]
                for key, value in zip(node.value.keys, node.value.values, strict=True)
            }
    raise SystemExit("tools/galerie.py: the dictionary `figures` was not found")


def gallery_page() -> str:
    """Return the page that shows each figure with the call that draws it."""
    blocks = [
        "# Figure gallery",
        '`pip install "pyxtpanel[plot]"` installs '
        "[pyxtviz](https://pypi.org/project/pyxtviz/), which draws these figures. The "
        "`panel.plot(...)` calls below still work and emit a `DeprecationWarning`: they will be "
        "removed in a later release.",
        f"The panel is simulated by [tools/galerie.py]({REPOSITORY}/blob/main/tools/galerie.py): "
        "30 countries from 1995 to 2014, with holes and late entries.",
    ]
    for name, call in gallery_calls().items():
        title = name.removesuffix("_fr").replace("_", " ").capitalize()
        title += " (French)" if name.endswith("_fr") else ""
        blocks += [f"## {title}", f"```python\n{call}\n```", f"![{title}](img/{name}.png)"]
    return "\n\n".join(blocks) + "\n"


def examples_index() -> str:
    """Return the introduction of the examples section."""
    entries = []
    for path in examples():  # in the menu, the title up to its first colon or comma
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or path.stem
        entries.append(f"{re.split(r'[:,.]', doc.splitlines()[0])[0]} <{path.stem}>")
    pages = "\n".join(entries)
    return (
        "# Examples\n\n"
        "Complete scripts with what they print, produced when this site is built, and the "
        "gallery of figures. The scripts are in the "
        f"[examples folder]({REPOSITORY}/tree/main/examples) of the repository.\n\n"
        f"```{{toctree}}\n:maxdepth: 1\n\n{pages}\nfigures\n```\n"
    )


def bibtex() -> str:
    """Return the BibTeX entry that matches ``CITATION.cff``."""
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")

    def field(name: str) -> str:
        match = re.search(rf"^\s*(?:- )?{name}:\s*\"?(.*?)\"?\s*$", text, re.M)
        if match is None:
            raise SystemExit(f"CITATION.cff: no {name}")
        return match.group(1)

    return (
        "@software{pyxtpanel,\n"
        f"  author  = {{{field('family-names')}, {field('given-names')}}},\n"
        f"  title   = {{{field('title')}}},\n"
        f"  version = {{{field('version')}}},\n"
        f"  url     = {{{field('repository-code')}}}\n"
        "}"
    )


def home_page(text: str, *, execute: bool) -> str:
    """Fill the home page: the output of its example, the number of tests, the citation."""
    from pyxtpanel.diagnostics._core.spec import TESTS

    code = re.search(r"<!-- run -->\n```python\n(.*?)^```", text, re.M | re.S)
    if code is None:
        raise SystemExit("docs/website/index.md: the example marked <!-- run --> is gone")
    output = run(["-c", code.group(1)]) if execute else "(not run)"
    return (
        text.replace("{{output}}", output)
        .replace("{{n_tests}}", str(len(TESTS.names())))
        .replace("{{bibtex}}", bibtex())
    )


# ------------------------------------------------------------------ the site


def write(path: Path, text: str) -> None:
    """Write a page, creating its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_sources(source: Path, *, execute: bool = True) -> Path:
    """Write every page of the site in ``source``; ``execute=False`` runs no example."""
    if source.exists():
        shutil.rmtree(source)
    shutil.copytree(STATIC, source, ignore=shutil.ignore_patterns("__pycache__"))
    write(source / "index.md", home_page((STATIC / "index.md").read_text("utf-8"), execute=execute))

    document = (ROOT / "docs" / "documentation.md").read_text(encoding="utf-8")
    for key, (title, body) in split_document(document).items():
        write(source / f"{PARTS[key]}.md", part_page(PARTS[key], title, body))
    for origin, page in COPIES.items():
        write(source / f"{page}.md", copied_page(origin))
    for name, text in reference_pages().items():
        write(source / name, text)
    for path in examples():
        write(source / "examples" / f"{path.stem}.md", example_page(path, execute=execute))
    write(source / "examples" / "index.md", examples_index())
    write(source / "examples" / "figures.md", gallery_page())
    if execute:
        run(["-m", "tools.galerie", str(source / "examples" / "img")])
    return source


def build() -> Path:
    """Write the pages and run Sphinx on them; a warning is an error."""
    source = write_sources(BUILD / "source")
    html = BUILD / "html"
    if html.exists():
        shutil.rmtree(html)
    done = subprocess.run(
        [
            sys.executable, "-m", "sphinx", "-b", "html", "-W", "--keep-going", "-q",
            "-d", str(BUILD / "doctrees"), str(source), str(html),
        ],
        cwd=ROOT,
    )  # fmt: skip
    if done.returncode:
        raise SystemExit("sphinx reported errors or warnings")
    return html


def main(argv: list[str] | None = None) -> int:
    """Build the site; see the options at the top of this file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])  # type: ignore[union-attr]
    parser.add_argument("--sources", action="store_true", help="only write the pages")
    parser.add_argument("--serve", action="store_true", help="build, then serve on port 8000")
    options = parser.parse_args(argv)
    if options.sources:
        print(f"wrote {write_sources(BUILD / 'source')}")
        return 0
    html = build()
    print(f"site: {html / 'index.html'}")
    if options.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(html))
        with http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
            print("serving on http://127.0.0.1:8000 (Ctrl+C to stop)")
            server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
