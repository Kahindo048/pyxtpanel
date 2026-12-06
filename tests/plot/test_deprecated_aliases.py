"""The eight figures that moved to pyxtviz are deprecated aliases of it (B.1.5).

A stand-in replaces the real package, as in ``test_plugins.py``: an entry point named ``pyxtviz``
with ``names()`` and ``get(name)``.  What the real one draws is tried in ``tests/cross``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("matplotlib")

from matplotlib.figure import Figure  # noqa: E402

import pyxtpanel as xt  # noqa: E402
from pyxtpanel._errors import SpecificationError  # noqa: E402
from pyxtpanel.plot import KINDS, _migrated, _plugins, plot  # noqa: E402
from pyxtpanel.plot.kinds.lines import plot_lines  # noqa: E402

REAL_FIND_FROM = _plugins.find_from  # the conftest of this folder replaces it for every test

MOVED = sorted(_migrated.MIGRATED)


class Source:
    def __init__(self, kinds: dict[str, Callable[..., Any]]) -> None:
        self.kinds = kinds

    def names(self) -> list[str]:
        return list(self.kinds)

    def get(self, name: str) -> Callable[..., Any]:
        return self.kinds[name]


class Entry:
    def __init__(self, name: str, target: object | Exception) -> None:
        self.name, self.value, self._target = name, f"fake.{name}:KINDS", target

    def load(self) -> object:
        if isinstance(self._target, Exception):
            raise self._target
        return self._target


def install(monkeypatch: pytest.MonkeyPatch, *entries: Entry) -> None:
    monkeypatch.setattr(_plugins, "find_from", REAL_FIND_FROM)
    monkeypatch.setattr(_plugins, "_discover", lambda: sorted(entries, key=lambda e: e.name))
    _plugins._reset()


@pytest.fixture(autouse=True)
def fresh_discovery() -> Iterator[None]:
    _plugins._reset()
    yield
    _plugins._reset()


@pytest.fixture
def panel() -> xt.PanelData:
    rng = np.random.default_rng(1)
    rows = [(u, t, rng.normal()) for u in range(1, 9) for t in range(2000, 2006)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


class Spy:
    """A figure of the stand-in pyxtviz: remembers its call, returns what it was given."""

    def __init__(self, result: Any) -> None:
        self.result, self.calls = result, []

    def __call__(self, panel: Any, **options: Any) -> Any:
        self.calls.append(options)
        return self.result


def test_every_moved_figure_is_a_registered_kind_and_keeps_its_signature() -> None:
    import inspect

    assert set(MOVED) <= set(KINDS.names())
    for name in MOVED:
        draw = KINDS.get(name)
        assert hasattr(draw, "__wrapped__"), f"{name} is not an alias"
        assert inspect.signature(draw) == inspect.signature(draw.__wrapped__)


def test_with_pyxtviz_the_alias_warns_and_returns_the_figure_of_its_axes(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    axes = Figure().subplots()
    spy = Spy(axes)
    install(monkeypatch, Entry("pyxtviz", Source({"lines": spy})))
    with pytest.warns(DeprecationWarning, match="has moved to pyxtviz") as record:
        figure = panel.plot("lines", variable="x", n_units=5, seed=3)
    assert figure is axes.figure and isinstance(figure, Figure)
    assert spy.calls == [{"variable": "x", "n_units": 5, "seed": 3}]  # the arguments, untouched
    assert len(record) == 1


def test_a_figure_that_pyxtviz_returns_is_returned_as_it_is(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    figure = Figure()
    install(monkeypatch, Entry("pyxtviz", Source({"states": Spy(figure)})))
    with pytest.warns(DeprecationWarning):
        assert plot(panel, "states", variable="x") is figure


@pytest.mark.parametrize("how", ["panel.plot", "plot", "module"])
def test_the_warning_points_at_the_line_of_the_caller(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData, how: str
) -> None:
    install(monkeypatch, Entry("pyxtviz", Source({"lines": Spy(Figure().subplots())})))
    calls = {
        "panel.plot": lambda: panel.plot("lines", variable="x"),
        "plot": lambda: plot(panel, "lines", variable="x"),
        "module": lambda: plot_lines(panel, variable="x"),
    }
    with pytest.warns(DeprecationWarning) as record:
        calls[how]()
    assert record[0].filename == __file__, "the warning must name the caller, not pyxtpanel"


def test_without_pyxtviz_the_old_code_draws_and_the_warning_says_how_to_install_it(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    install(monkeypatch)  # no plugin at all
    with pytest.warns(DeprecationWarning, match=r"pip install pyxtviz"):
        figure = panel.plot("lines", variable="x", n_units=3, seed=1)
    assert isinstance(figure, Figure) and len(figure.axes[0].lines) == 3 + 1  # units and mean


def test_a_plugin_that_is_not_pyxtviz_does_not_take_the_figure_over(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    spy = Spy(Figure())
    install(monkeypatch, Entry("other", Source({"lines": spy})))
    with pytest.warns(DeprecationWarning, match="pip install pyxtviz"):
        panel.plot("lines", variable="x", n_units=2)
    assert spy.calls == []


@pytest.mark.parametrize(
    "target",
    [
        ImportError("no module"),
        Source({}),
        Source({"lines": 3}),
    ],  # cannot load, lacks it, no function
    ids=["cannot-load", "does-not-supply-it", "not-callable"],
)
def test_a_broken_pyxtviz_leaves_the_old_code_drawing(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData, target: object
) -> None:
    install(monkeypatch, Entry("pyxtviz", target))
    with pytest.warns(DeprecationWarning):
        figure = panel.plot("lines", variable="x", n_units=2)
    assert isinstance(figure, Figure)


def test_the_warning_speaks_the_language_asked_for(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    install(monkeypatch, Entry("pyxtviz", Source({"lines": Spy(Figure().subplots())})))
    with pytest.warns(DeprecationWarning, match="est passée dans pyxtviz"):
        panel.plot("lines", variable="x", lang="fr")
    with pytest.warns(DeprecationWarning, match="has moved to pyxtviz"):
        panel.plot("lines", variable="x", lang="en")


def test_a_call_that_does_not_fit_the_figure_is_still_refused_before_anything_is_drawn(
    monkeypatch: pytest.MonkeyPatch, panel: xt.PanelData
) -> None:
    spy = Spy(None)
    install(monkeypatch, Entry("pyxtviz", Source({"lines": spy})))
    with pytest.raises(SpecificationError, match="Arguments of the figure"):
        panel.plot("lines", no_such_argument=1)
    assert spy.calls == []
