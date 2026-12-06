"""The figures that moved to ``pyxtviz``: deprecated here, drawn there when it is installed (B.1.5).

The eight figures ``pyxtpanel.plot`` used to draw by itself (``lines``, ``scatter``,
``distribution``, ``participation``, ``transition``, ``attrition``, ``balance_cost`` and
``states``) are now in ``pyxtviz`` under the same names and with the same arguments.  Each one
here is an alias:

* every call warns (``DeprecationWarning``, worded in the language asked for) and says what to
  call instead;
* if ``pyxtviz`` is installed, it draws the figure and the alias returns its ``Figure`` (the
  figures that draw on a single ``Axes`` return the figure of that ``Axes``, as this package always
  returned a ``Figure``);
* otherwise the figure is drawn by the code of this package, as before, so that nothing breaks
  for a user who has not installed ``pyxtviz`` (``pip install pyxtpanel[plot]`` installs it).

The warning is attributed to the line of the caller, not to a line inside ``pyxtpanel``, whether
the figure was reached through ``panel.plot``, ``pyxtpanel.plot.plot`` or the module itself.
"""

from __future__ import annotations

import functools
import sys
import warnings
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Final, TypeVar

from pyxtpanel import _i18n
from pyxtpanel._types import Lang
from pyxtpanel.plot import _plugins

if TYPE_CHECKING:
    from types import FrameType

F = TypeVar("F", bound=Callable[..., Any])

#: The entry point of the package the figures moved to.
SUPPLIER: Final = "pyxtviz"

#: The figures that moved.
MIGRATED: Final = frozenset(
    {
        "attrition",
        "balance_cost",
        "distribution",
        "lines",
        "participation",
        "scatter",
        "states",
        "transition",
    }
)

_i18n.register(
    "plot",
    {
        "plot.moved": {
            "en": "the figure {kind!r} of pyxtpanel.plot has moved to pyxtviz: call "
            "pyxtviz.{kind}(panel, ...) instead. It is drawn by pyxtviz now; this alias is "
            "deprecated and will be removed in a later release.",
            "fr": "la figure {kind!r} de pyxtpanel.plot est passée dans pyxtviz : appelez "
            "pyxtviz.{kind}(panel, ...) à la place. Elle est dessinée par pyxtviz ; cet alias "
            "est déprécié et sera retiré dans une version ultérieure.",
        },
        "plot.moved_install": {
            "en": "the figure {kind!r} of pyxtpanel.plot has moved to pyxtviz (pip install "
            "pyxtviz): call pyxtviz.{kind}(panel, ...) instead. It is still drawn here, but "
            "this version is deprecated and will be removed in a later release.",
            "fr": "la figure {kind!r} de pyxtpanel.plot est passée dans pyxtviz (pip install "
            "pyxtviz) : appelez pyxtviz.{kind}(panel, ...) à la place. Elle est encore "
            "dessinée ici, mais cette version est dépréciée et sera retirée dans une version "
            "ultérieure.",
        },
    },
)


def _language(options: dict[str, Any]) -> Lang | None:
    lang = options.get("lang")
    return "en" if lang == "en" else "fr" if lang == "fr" else None


def _warn(kind: str, drawn_by_pyxtviz: bool, lang: Lang | None) -> None:
    """Warn that ``kind`` moved, pointing at the first frame outside ``pyxtpanel``."""
    level = 2
    frame: FrameType | None = sys._getframe(1)
    while frame is not None and _inside_pyxtpanel(frame.f_globals.get("__name__", "")):
        frame, level = frame.f_back, level + 1
    key = "plot.moved" if drawn_by_pyxtviz else "plot.moved_install"
    warnings.warn(_i18n.message(key, lang, kind=kind), DeprecationWarning, stacklevel=level)


def _inside_pyxtpanel(module: str) -> bool:
    return module == "pyxtpanel" or module.startswith("pyxtpanel.")


def _as_figure(result: Any) -> Any:
    """Return the figure of what ``pyxtviz`` returned: itself, or that of its axes."""
    from matplotlib.axes import Axes

    return result.figure if isinstance(result, Axes) else result


def alias(kind: str, legacy: F) -> F:
    """Return ``legacy`` as the deprecated alias of the figure ``kind`` of ``pyxtviz``.

    Parameters
    ----------
    kind
        Name of the figure (one of :data:`MIGRATED`).
    legacy
        The function of this package that drew it, kept as the fallback.

    Returns
    -------
    callable
        A function with the signature, the name and the documentation of ``legacy``; the
        signature that ``pyxtpanel.plot.plot`` binds a call to is therefore unchanged.
    """

    @functools.wraps(legacy)
    def deprecated(*args: Any, **options: Any) -> Any:
        draw = _plugins.find_from(SUPPLIER, kind)
        _warn(kind, draw is not None, _language(options))
        if draw is None:
            return legacy(*args, **options)
        return _as_figure(draw(*args, **options))

    return deprecated  # type: ignore[return-value]
