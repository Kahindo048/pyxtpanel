---
html_theme.sidebar_secondary.remove: true
---

# pyxtpanel

:::{div} hero

**Panel data in Python, validated against Stata.**

Declare a panel once with `xtset`, describe it, take lags and differences on the calendar, and run
{{n_tests}} statistical tests of panel data.

```{button-ref} getting-started
:ref-type: doc
:color: primary

Get started
```

```{button-ref} reference/index
:ref-type: doc
:color: primary
:outline:

API reference
```

:::

## Features

::::{grid} 1 2 3 3
:gutter: 3

:::{grid-item-card} The xt layer of Stata
`xtset`, `xtdescribe`, `xtsum`, `xttab`, `xttrans`, and the operators `L.`, `F.`, `D.`, `S.` written
as in Stata.
:::

:::{grid-item-card} Compared with Stata 17
Every function with a Stata equivalent is checked on shared datasets, and the reference results are
frozen in the test suite.
:::

:::{grid-item-card} Real, unbalanced panels
Operators work on the calendar, not on rows. Tools for gaps, entry and exit, and the cost of
balancing.
:::

:::{grid-item-card} {{n_tests}} statistical tests
Unit roots, cross-sectional dependence, serial correlation, cointegration, causality, slope
heterogeneity and residual tests.
:::

:::{grid-item-card} Light and safe
Needs numpy, pandas and scipy. The panel is immutable: your DataFrame is never modified.
:::

:::{grid-item-card} English and French
Messages and the texts of the results in either language.
:::

::::

## Install

```text
pip install pyxtpanel            # numpy, pandas, scipy
pip install "pyxtpanel[plot]"    # adds matplotlib and pyxtviz for the figures
```

Python 3.10 or later. The package is in alpha (0.x): the API may change until 1.0.

## A first panel

<!-- run -->
```python
import numpy as np
import pandas as pd
import pyxtpanel as xt

rng = np.random.default_rng(0)
df = pd.DataFrame(
    {
        "country": np.repeat([f"C{i:02d}" for i in range(20)], 15),
        "year": np.tile(np.arange(2000, 2015), 20),
        "gdp": rng.normal(8, 1, size=300),
    }
)
df = df.drop(index=[5, 6, 47, 130])  # real data have holes

panel = xt.xtset(df, "country", "year")  # xtset country year
print(panel)
print(panel.xtsum("gdp").summary())  # xtsum gdp
print(panel.operate("L.gdp", "D.gdp").head(3))  # lag and difference
```

Output:

```text
{{output}}
```

`pyxtpanel` estimates no model. It is the foundation under estimation packages, and a tool of its
own for anyone who holds panel data in pandas.

## The family

::::{grid} 1 2 2 2
:gutter: 3

:::{grid-item-card} pyxtviz
:link: https://pypi.org/project/pyxtviz/

Figures for panel data.
:::

:::{grid-item-card} pyxtabond2
:link: https://pypi.org/project/pyxtabond2/

Dynamic panel GMM.
:::

:::{grid-item-card} pyxthreg
:link: https://pypi.org/project/pyxthreg/

Panel threshold regression.
:::

:::{grid-item-card} pyxtdpthresh
:link: https://pypi.org/project/pyxtdpthresh/

Dynamic panel threshold models.
:::

::::

## Cite

```bibtex
{{bibtex}}
```

Stata is a registered trademark of StataCorp LLC. This package is not affiliated with it.

```{toctree}
:hidden:

Getting started <getting-started>
User guide <guide/index>
API reference <reference/index>
Examples <examples/index>
Validation <validation/index>
Changelog <changelog>
Ecosystem <ecosystem>
```
