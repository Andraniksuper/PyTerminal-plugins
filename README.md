# PyTerminal-plugins

Plugins for [PyTerminal / TerminalOS](https://github.com/Andraniksuper/PyTerminal). Anyone can **publish** a plugin here, **update** it, or **remove** it - but only
its author can change it. Every change is a pull request that a maintainer reads before it is merged.

> Plugins run inside TerminalOS with the rights of the user who loads them. Read the code before you load one. Maintainers review,
> but a review is not a guarantee.

- How to publish, update, remove: **PUBLISHING.md**
- How a plugin is written: `How to Make a TerminalOS Plugin.txt` in the PyTerminal repository
- The list of plugins with their SHA-256 (what `host approve` pins): `python tools/build_index.py` writes `index.json`; every merge to `main` also builds it as a workflow artifact

Load one in TerminalOS: copy `plugins/<name>/plugin.py` into your home folder, then `pm flash plugin.py`.
