"""Check every plugin folder:  python tools/check_plugins.py   (exit 1 on any problem)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(root=ROOT):
    bad = 0
    try:
        with open(os.path.join(root, ".github", "CODEOWNERS"), encoding="utf-8") as f:
            owners, dupes = common.read_codeowners(f.read())
    except OSError:
        owners, dupes = {}, []
        print("FAIL .github/CODEOWNERS is missing")
        bad += 1
    names = common.plugin_names(root)
    for name in sorted(set(common.read_official(root)) - set(names)):
        print("FAIL OFFICIAL lists %s but there is no such plugin" % name)
        bad += 1
    for name in dupes:
        print("FAIL CODEOWNERS lists %s more than once" % name)
        bad += 1
    for name in sorted(set(owners) - set(names)):
        print("FAIL CODEOWNERS lists %s but there is no such folder" % name)
        bad += 1
    for name in names:
        problems = common.check_plugin(root, name)
        try:
            with open(os.path.join(root, "plugins", name, "plugin.json"), encoding="utf-8") as f:
                author = json.load(f).get("author")
        except (OSError, ValueError, AttributeError):
            author = None
        if owners.get(name) is None:
            problems.append("CODEOWNERS has no line  /plugins/%s/ @%s" % (name, author or "your-handle"))
        elif author and owners[name].lower() != str(author).lower():
            problems.append("CODEOWNERS owner @%s is not the manifest author @%s" % (owners[name], author))
        for p in problems:
            print("FAIL %s: %s" % (name, p))
        bad += len(problems)
        if not problems:
            print("ok   %s" % name)
    print("%d plugin(s), %d problem(s)" % (len(names), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
