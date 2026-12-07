# Stata and validation

Every function that has a Stata equivalent is compared with **Stata 17 MP** on shared datasets. The
reference results are frozen in the test suite, which therefore runs without Stata. Where Stata does
something unusual, the package either reproduces it on purpose and says so, or documents the
difference.

Coming from Stata? Start with the [Stata map](stata-map.md): the command you know and the Python call
that does the same.

```{toctree}
:maxdepth: 1

stata-map
method
stata-behaviours
journal
size-power
performance
```
