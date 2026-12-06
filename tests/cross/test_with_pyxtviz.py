"""``pyxtpanel`` with the real ``pyxtviz`` installed (B.1.6): the figures that moved are its.

These tests are skipped where ``pyxtviz`` is absent (the usual test jobs).  The job of CI that
installs it (``pyxtviz``, in ``.github/workflows/ci.yml``) runs them: a change of ``pyxtpanel`` that
breaks ``pyxtviz``, or the other way round, shows there.  What a stand-in of ``pyxtviz`` gives is
tried in ``tests/plot/test_deprecated_aliases.py``.
"""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("matplotlib")
xv = pytest.importorskip("pyxtviz")

from matplotlib.figure import Figure  # noqa: E402

import pyxtpanel as xt  # noqa: E402
from pyxtpanel.plot import _migrated, plot  # noqa: E402

#: The smallest call each moved figure accepts on the panel below.
CALLS: dict[str, dict[str, Any]] = {
    "attrition": {},
    "balance_cost": {},
    "distribution": {"variable": "x"},
    "lines": {"variable": "x"},
    "participation": {},
    "scatter": {"x": "z", "y": "x"},
    "states": {"variable": "d"},
    "transition": {"variable": "d"},
}


@pytest.fixture(scope="module")
def panel() -> xt.PanelData:
    rng = np.random.default_rng(5)
    rows = []
    for unit in range(1, 15):
        effect = rng.normal()
        for year in range(2000, 2010):
            if rng.random() < 0.15:
                continue
            z = rng.normal()
            rows.append((unit, year, effect + 0.5 * z + rng.normal(scale=0.5), z))
    frame = pd.DataFrame(rows, columns=["id", "t", "x", "z"])
    frame["d"] = np.select([frame.z < -0.4, frame.z < 0.4], [0.0, 1.0], default=2.0)
    return xt.xtset(frame, "id", "t")


def texts(figure: Figure) -> list[str]:
    return [
        t.get_text()
        for ax in figure.axes
        for t in (ax.title, ax.xaxis.label, ax.yaxis.label, *ax.texts)
    ]


def test_the_calls_cover_every_moved_figure() -> None:
    assert set(CALLS) == set(_migrated.MIGRATED)


@pytest.mark.parametrize("name", sorted(CALLS))
def test_a_moved_figure_is_drawn_by_pyxtviz_and_returns_a_figure(
    panel: xt.PanelData, name: str
) -> None:
    with pytest.warns(DeprecationWarning, match="has moved to pyxtviz"):
        figure = panel.plot(name, **CALLS[name], lang="en")
    assert isinstance(figure, Figure)
    own = getattr(xv, name)(panel, **CALLS[name], lang="en")
    own_figure = getattr(own, "figure", own)  # an axes-level figure returns its Axes
    assert texts(figure) == texts(own_figure)
    assert len(figure.axes) == len(own_figure.axes)


def test_the_old_argument_names_still_work(panel: xt.PanelData) -> None:
    with pytest.warns(DeprecationWarning):
        figure = plot(panel, "lines", variable="x", n_units=4, seed=3)
    assert len(figure.axes[0].lines) == 4 + 1  # four units and the mean


def test_the_language_asked_for_words_the_warning_and_the_figure(panel: xt.PanelData) -> None:
    with pytest.warns(DeprecationWarning, match="est passée dans pyxtviz"):
        figure = panel.plot("lines", variable="x", lang="fr")
    assert "moyenne de toutes les unités" in texts(figure)


def test_a_figure_that_only_pyxtviz_has_is_reached_without_a_warning(
    panel: xt.PanelData,
) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        result = panel.plot("heatmap_unit_time", variable="x")
    assert getattr(result, "figure", result).axes
