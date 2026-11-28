"""Tests of the checks (run by CI too):  python tools/test_tools.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_plugins
import check_pr
import common

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ((" -> " + str(detail)[:300]) if not ok and detail else ""))


def git(root, *a):
    subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.invalid"] + list(a), check=True, capture_output=True)


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def manifest(name, author, version="1.0.0", **extra):
    return json.dumps(dict({"name": name, "version": version, "author": author, "description": "d", "file": "plugin.py", "commands": [name.replace("-", "")], "apps": []}, **extra))


def add_plugin(root, name, author, version="1.0.0", code="print('hi')\n", **extra):
    write(root, "plugins/%s/plugin.json" % name, manifest(name, author, version, **extra))
    write(root, "plugins/%s/plugin.py" % name, code)
    write(root, "plugins/%s/README.md" % name, "# %s\n" % name)


def owners_text(pairs):
    return "* @boss\n" + "".join("/plugins/%s/ @%s\n" % kv for kv in pairs)


T = tempfile.mkdtemp(prefix="plugins-repo-test-")
R = os.path.join(T, "r")
os.makedirs(R)
subprocess.run(["git", "init", "-q", "-b", "main", R], check=True)
write(R, "MAINTAINERS", "boss\n")
write(R, "tools/x.py", "x = 1\n")
add_plugin(R, "alpha", "alice")
write(R, ".github/CODEOWNERS", owners_text([("alpha", "alice")]))
git(R, "add", "-A")
git(R, "commit", "-qm", "base")
git(R, "update-ref", "refs/remotes/origin/main", "HEAD")


def branch(name):
    git(R, "checkout", "-q", "-B", name, "main")


def commit():
    git(R, "add", "-A")
    git(R, "commit", "-qm", "change")


check("the example repository passes its own check", check_plugins.main(SRC) == 0)
check("a clean base passes", check_plugins.main(R) == 0)
# ---- manifests
bad = tempfile.mkdtemp(dir=T)
for label, mutate in (("name differs from the folder", lambda m: m.update(name="other")), ("bad version", lambda m: m.update(version="1.0")),
                      ("reserved command", lambda m: m.update(commands=["root"])), ("unknown key", lambda m: m.update(evil=1)),
                      ("file with a path", lambda m: m.update(file="../x.py")), ("author is not a handle", lambda m: m.update(author="a b"))):
    shutil.rmtree(bad)
    shutil.copytree(R, bad, ignore=shutil.ignore_patterns(".git"))
    p = os.path.join(bad, "plugins/alpha/plugin.json")
    m = json.load(open(p))
    mutate(m)
    json.dump(m, open(p, "w"))
    check("manifest: %s is refused" % label, common.check_plugin(bad, "alpha") != [])
shutil.rmtree(bad)
shutil.copytree(R, bad, ignore=shutil.ignore_patterns(".git"))
write(bad, "plugins/alpha/plugin.py", "def (:\n")
check("a plugin that does not compile is refused", any("compile" in p for p in common.check_plugin(bad, "alpha")))
write(bad, "plugins/alpha/plugin.py", "x = 1\n")
write(bad, "plugins/alpha/run.sh", "echo hi\n")
check("extra files (scripts, binaries) are refused", any("not allowed" in p for p in common.check_plugin(bad, "alpha")))
os.remove(os.path.join(bad, "plugins/alpha/run.sh"))
os.symlink("/etc/passwd", os.path.join(bad, "plugins/alpha/README2.md"))
check("links are refused", any("plain files" in p for p in common.check_plugin(bad, "alpha")))
os.remove(os.path.join(bad, "plugins/alpha/README2.md"))
os.remove(os.path.join(bad, "plugins/alpha/README.md"))
check("README.md is required", any("README" in p for p in common.check_plugin(bad, "alpha")))
write(bad, ".github/CODEOWNERS", owners_text([("alpha", "mallory")]))
write(bad, "plugins/alpha/README.md", "x")
check("the CODEOWNERS owner must be the manifest author", check_plugins.main(bad) == 1)
# ---- pull requests
branch("new-by-bob")
add_plugin(R, "beta", "bob")
write(R, ".github/CODEOWNERS", owners_text([("alpha", "alice"), ("beta", "bob")]))
commit()
check("pr: bob publishes his own new plugin", check_pr.check("bob", "origin/main", R) == [])
check("pr: nobody can publish a plugin owned by somebody else (mallory sends bob's)", check_pr.check("mallory", "origin/main", R) != [])
branch("edit-alpha-by-bob")
write(R, "plugins/alpha/plugin.py", "print('evil')\n")
write(R, "plugins/alpha/plugin.json", manifest("alpha", "alice", "1.0.1"))
commit()
check("pr: bob cannot change alice's plugin", any("belongs to @alice" in p for p in check_pr.check("bob", "origin/main", R)))
check("pr: alice can update her plugin with a raised version", check_pr.check("alice", "origin/main", R) == [])
branch("same-version")
write(R, "plugins/alpha/plugin.py", "print('new')\n")
commit()
check("pr: an update without a raised version is refused", any("version was not raised" in p for p in check_pr.check("alice", "origin/main", R)))
branch("steal")
write(R, ".github/CODEOWNERS", owners_text([("alpha", "mallory")]))
commit()
check("pr: CODEOWNERS cannot be used to take over a plugin", check_pr.check("mallory", "origin/main", R) != [])
branch("remove-alpha")
shutil.rmtree(os.path.join(R, "plugins/alpha"))
write(R, ".github/CODEOWNERS", owners_text([]))
commit()
check("pr: the owner can remove her plugin", check_pr.check("alice", "origin/main", R) == [])
check("pr: somebody else cannot remove it", check_pr.check("bob", "origin/main", R) != [])
branch("tools")
write(R, "tools/x.py", "x = 2\n")
commit()
check("pr: only maintainers change tools/ (or workflows, MAINTAINERS ...)", check_pr.check("alice", "origin/main", R) != [] and check_pr.check("boss", "origin/main", R) == [])
branch("maint")
write(R, "plugins/alpha/plugin.py", "print('fixed by boss')\n")
write(R, "plugins/alpha/plugin.json", manifest("alpha", "alice", "1.0.1"))
commit()
check("pr: a maintainer can fix any plugin (for example a harmful one)", check_pr.check("boss", "origin/main", R) == [])
import build_index
idx = build_index.build(SRC)
check("index.json lists plugins with their SHA-256", "hello-gui" in idx and len(idx["hello-gui"]["sha256"]) == 64)
shutil.rmtree(T, ignore_errors=True)
print("\n%d checks, %d failed" % (len(results), results.count(False)))
sys.exit(1 if False in results else 0)
