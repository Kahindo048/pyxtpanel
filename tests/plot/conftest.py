"""The tests of the figures drawn by this package must not be answered by an installed pyxtviz.

The eight figures that moved to ``pyxtviz`` are deprecated aliases (B.1.5): they delegate to it when
it is installed (the job of CI that installs it, B.1.6, is such a case) and draw by themselves
otherwise.  The tests of the old drawing code read what *it* draws, so they turn the delegation off;
``test_deprecated_aliases.py`` turns it back on with a stand-in, ``tests/cross`` uses the real one.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

pytest.importorskip("matplotlib")

from pyxtpanel.plot import _plugins  # noqa: E402


@pytest.fixture(autouse=True)
def old_drawing_code(monkeypatch: pytest.MonkeyPatch) -> None:
    def nothing(supplier: str, kind: str) -> Callable[..., Any] | None:
        return None

    monkeypatch.setattr(_plugins, "find_from", nothing)
