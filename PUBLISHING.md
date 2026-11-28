# Publishing, updating and removing a plugin

Everything is a pull request from your fork. A check runs on it; a maintainer reads the code and merges.

## Publish
1. Fork this repository.
2. Make a folder `plugins/<name>/` (`<name>`: lower case letters, digits and `-`, 2-39 characters, not taken yet) with:
   - `plugin.py` - your plugin (UTF-8, up to 500 kB)
   - `plugin.json` - the manifest (see below)
   - `README.md` - what it does, which files / network / commands it touches (required)
   - `LICENSE` - optional
   Nothing else (no binaries, no links).
3. Add ONE line to `.github/CODEOWNERS`:  `/plugins/<name>/ @your-github-handle`
4. Open the pull request. The check must be green.

```json
{ "name": "my-plugin", "version": "1.0.0", "author": "your-github-handle",
  "description": "One sentence (200 characters at most).", "file": "plugin.py",
  "commands": ["mycommand"], "apps": [], "license": "MIT" }
```

## Update
Change your folder and RAISE `version` (semantic version, e.g. 1.0.1). A pull request that changes a plugin without raising the
version fails the check. Only the author (the owner in CODEOWNERS) can change a plugin; anyone else can open an issue.

## Remove
Open a pull request that deletes your folder and its CODEOWNERS line. Only the author can do that.

## Rules
- No malware, no hidden behaviour, no collecting data, nothing that sends a user's files or passwords anywhere.
- No commands named like TerminalOS built-ins (the check lists them).
- A plugin that turns out to be harmful is removed by the maintainers, whoever wrote it.
- A maintainer may refuse a plugin; the reason is written in the pull request.

## What the check does (`tools/check_plugins.py`, `tools/check_pr.py`)
Valid manifest and file names, size limits, the file compiles, README present, exactly one matching CODEOWNERS line, version raised on
changes, and the pull request author owns every plugin it touches (or is listed in `MAINTAINERS`). It does not prove a plugin is safe.

## For maintainers (GitHub settings)
Protect `main`: require a pull request, require the `check` status, require review by code owners, forbid force pushes. Keep
`MAINTAINERS`, `.github/` and `tools/` changes to maintainers (the check enforces this too).

## Official plugins and the TerminalOS Marketplace

TerminalOS has a built-in **Marketplace** (the `market` command and the Marketplace app) that reads `index.json` from this repository's
`main` branch. The workflow `index` rebuilds and commits `index.json` after every merge, so nobody edits it by hand.

- **Official** plugins are listed in the `OFFICIAL` file. Only maintainers change that file (a pull request that touches anything
  outside your own `plugins/<name>/` folder needs a maintainer). Official plugins show a star and the word Official, and TerminalOS
  runs them inside itself (no plugin sandbox), like the plugins that ship with it, unless the plugin asks for the sandbox with
  `"sandbox": true` in `plugin.json`. TerminalOS trusts the exact bytes that were installed (SHA-256): any change, including a new
  version, is a new download the person confirms.
- Every other plugin is **community**: the Marketplace installs it, but it runs in the plugin sandbox like any plugin the user wrote.
