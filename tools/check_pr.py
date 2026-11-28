"""Who may change what. Run in a pull request:  PR_AUTHOR=handle python tools/check_pr.py <base-ref>

- a change inside plugins/<name>/ needs the pull request author to be that plugin's owner (CODEOWNERS of the BASE branch);
- a NEW plugin needs the author to be the owner named in the new CODEOWNERS line;
- the version must be raised when a plugin changes (not for a removal);
- CODEOWNERS may only gain / lose lines for plugins the author owns or adds;
- everything else (tools/, .github/, MAINTAINERS, README ...) is for the handles in MAINTAINERS only."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git(*args, root=ROOT):
    r = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def maintainers(text):
    return {ln.strip().lower() for ln in (text or "").splitlines() if ln.strip() and not ln.startswith("#")}


def check(author, base, root=ROOT):
    """Problems of a pull request by `author` against git ref `base`. Returns a list of strings."""
    author_l = author.lower()
    changed = (git("diff", "--name-status", "--no-renames", base + "...HEAD", root=root) or "").splitlines()
    base_owners, _ = common.read_codeowners(git("show", base + ":.github/CODEOWNERS", root=root) or "")
    try:
        with open(os.path.join(root, ".github", "CODEOWNERS"), encoding="utf-8") as f:
            new_owners, _ = common.read_codeowners(f.read())
    except OSError:
        new_owners = {}
    admins = maintainers(git("show", base + ":MAINTAINERS", root=root))
    is_maint = author_l in admins
    problems, touched = [], {}
    for line in changed:
        status, _, path = line.partition("\t")
        parts = path.split("/")
        if len(parts) >= 3 and parts[0] == "plugins":
            touched.setdefault(parts[1], set()).add(status)
        elif path == ".github/CODEOWNERS":
            continue
        elif not is_maint:
            problems.append("%s: only maintainers change files outside plugins/<your plugin>/" % path)
    for name, statuses in sorted(touched.items()):
        if name in base_owners:
            if base_owners[name].lower() != author_l and not is_maint:
                problems.append("plugin %s belongs to @%s, not to @%s" % (name, base_owners[name], author))
            folder_exists = os.path.isdir(os.path.join(root, "plugins", name))
            if folder_exists:
                old = git("show", "%s:plugins/%s/plugin.json" % (base, name), root=root)
                try:
                    old_v = json.loads(old)["version"]
                    new_v = json.load(open(os.path.join(root, "plugins", name, "plugin.json"), encoding="utf-8"))["version"]
                    if tuple(map(int, old_v.split("."))) >= tuple(map(int, new_v.split("."))):
                        problems.append("plugin %s changed but its version was not raised (%s)" % (name, old_v))
                except (TypeError, ValueError, KeyError, OSError):
                    problems.append("plugin %s: could not compare versions" % name)
        else:
            if new_owners.get(name, "").lower() != author_l and not is_maint:
                problems.append("new plugin %s: the CODEOWNERS line must name you (@%s)" % (name, author))
    for name in set(base_owners) | set(new_owners):
        if base_owners.get(name) != new_owners.get(name):
            owner = (base_owners.get(name) or new_owners.get(name) or "").lower()     # an existing line is changed by ITS owner only
            if owner != author_l and not is_maint:
                problems.append("CODEOWNERS: the line of plugin %s is not yours to change" % name)
    return problems


def main():
    author, base = os.environ.get("PR_AUTHOR", ""), (sys.argv[1] if len(sys.argv) > 1 else "origin/main")
    if not author:
        print("PR_AUTHOR is not set")
        return 1
    problems = check(author, base)
    for p in problems:
        print("FAIL " + p)
    print("%d problem(s)" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
