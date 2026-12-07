# Ecosystem

`pyxtpanel` handles the panel: declaration, calendar, transformations, description and tests. The
other packages of the family build on that ground or sit next to it.

| Package | What it does | Links |
|---|---|---|
| **pyxtpanel** | Panel-data management, exploration and statistical tests | [PyPI](https://pypi.org/project/pyxtpanel/), [source](https://github.com/Kahindo048/pyxtpanel) |
| **pyxtviz** | Panel-data visualisation: from a declared panel to a finished figure in one line | [PyPI](https://pypi.org/project/pyxtviz/), [source](https://github.com/Kahindo048/pyxtviz) |
| **pyxtabond2** | Dynamic panel GMM estimation replicating Stata's `xtabond2` | [PyPI](https://pypi.org/project/pyxtabond2/), [source](https://github.com/Kahindo048/pyxtabond2) |
| **pyxthreg** | Panel threshold regression replicating Stata's `xthreg` | [PyPI](https://pypi.org/project/pyxthreg/), [source](https://github.com/Kahindo048/pyxthreg) |
| **pyxtdpthresh** | Dynamic panel threshold models: ports of Stata's `xthenreg` and `xtdpthresh` | [PyPI](https://pypi.org/project/pyxtdpthresh/), [source](https://github.com/Kahindo048/pyxtdpthresh) |

Authors of other packages can rely on the array contract and on `pyxtpanel.extend`, described in
[part 8 of the user guide](guide/estimation-packages.md).
