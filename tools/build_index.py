"""Write index.json: every plugin with its version, author, commands and SHA-256 (what `host approve` pins)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(root=ROOT):
    index = {}
    for name in common.plugin_names(root):
        if common.check_plugin(root, name):
            continue
        folder = os.path.join(root, "plugins", name)
        with open(os.path.join(folder, "plugin.json"), encoding="utf-8") as f:
            m = json.load(f)
        index[name] = {"version": m["version"], "author": m["author"], "description": m["description"], "file": m["file"],
                       "commands": m.get("commands", []), "apps": m.get("apps", []), "sha256": common.sha256_file(os.path.join(folder, m["file"]))}
    return index


if __name__ == "__main__":
    with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(build(), f, indent=1, sort_keys=True)
        f.write("\n")
    print("index.json written")
