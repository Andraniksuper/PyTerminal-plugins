"""Shared rules of the PyTerminal-plugins repository (standard library only)."""
import ast
import hashlib
import json
import os
import re

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,38}$")
HANDLE_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
VERSION_RE = re.compile(r"^(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})$")
FILE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,60}\.py$")
COMMAND_RE = re.compile(r"^[a-z][a-z0-9_-]{0,23}$")
OWNER_LINE = re.compile(r"^/plugins/([a-z0-9][a-z0-9-]{1,38})/\s+@([A-Za-z0-9-]{1,39})\s*$")
MAX_FILE = 500_000
MAX_FOLDER = 1_000_000
ALLOWED_FILES = {"plugin.json", "README.md", "LICENSE"}
# names that TerminalOS reserves or that would hide a built-in command
RESERVED = {"root", "sudo", "pm", "flash", "login", "logout", "exit", "ls", "cd", "cat", "rm", "mv", "cp", "mkdir", "passwd", "rename", "usermod",
            "purge", "register", "run", "sandbox", "edit", "pip", "surf", "gui", "host", "chat", "boot", "config", "commands", "who", "help", "clear"}


def _junk(name):
    """macOS / exFAT leftovers (._x, .DS_Store): never committed (.gitignore), so never judged."""
    return name.startswith("._") or name == ".DS_Store"


def read_codeowners(text):
    """{plugin name: owner handle} from the plugin lines of a CODEOWNERS file (duplicates are reported by the caller)."""
    owners, dupes = {}, []
    for line in text.splitlines():
        m = OWNER_LINE.match(line.strip())
        if m:
            if m.group(1) in owners:
                dupes.append(m.group(1))
            owners[m.group(1)] = m.group(2)
    return owners, dupes


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_plugin(root, name):
    """Problems (a list of strings) of plugins/<name>/ ; [] = fine."""
    problems = []
    folder = os.path.join(root, "plugins", name)
    if not NAME_RE.match(name):
        return ["folder name '%s': lower case letters, digits and '-', 2-39 characters" % name]
    total = 0
    for entry in sorted(e for e in os.listdir(folder) if not _junk(e)):
        path = os.path.join(folder, entry)
        if os.path.islink(path) or not os.path.isfile(path):
            problems.append("%s: only plain files are allowed (no links, no folders)" % entry)
            continue
        total += os.path.getsize(path)
    if total > MAX_FOLDER:
        problems.append("the folder is bigger than %d bytes" % MAX_FOLDER)
    manifest_path = os.path.join(folder, "plugin.json")
    try:
        with open(manifest_path, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return problems + ["plugin.json is missing or is not valid JSON"]
    if not isinstance(m, dict):
        return problems + ["plugin.json must be an object"]
    if m.get("name") != name:
        problems.append("plugin.json name must equal the folder name '%s'" % name)
    if not isinstance(m.get("version"), str) or not VERSION_RE.match(m["version"]):
        problems.append("version must look like 1.0.0")
    if not isinstance(m.get("author"), str) or not HANDLE_RE.match(m["author"]):
        problems.append("author must be a GitHub handle")
    d = m.get("description")
    if not isinstance(d, str) or not 1 <= len(d) <= 200 or re.search(r"[\x00-\x1f\x7f]", d):
        problems.append("description: one line, 1-200 characters")
    fname = m.get("file")
    if not isinstance(fname, str) or not FILE_RE.match(fname):
        problems.append("file must be a plain .py file name")
        fname = None
    cmds = m.get("commands", [])
    if not isinstance(cmds, list) or len(cmds) > 30 or not all(isinstance(c, str) and COMMAND_RE.match(c) for c in cmds):
        problems.append("commands: a list of up to 30 names (lower case, digits, _ -)")
    else:
        bad = sorted(set(cmds) & RESERVED)
        if bad:
            problems.append("commands clash with TerminalOS built-ins: " + ", ".join(bad))
    apps = m.get("apps", [])
    if not isinstance(apps, list) or len(apps) > 10 or not all(isinstance(a, str) and re.match(r"^[A-Za-z0-9 _-]{1,20}$", a) for a in apps):
        problems.append("apps: a list of up to 10 app names")
    if "sandbox" in m and not isinstance(m["sandbox"], bool):
        problems.append("sandbox must be true or false (true = ask TerminalOS to run it in the plugin sandbox, also when it is Official)")
    unknown = set(m) - {"name", "version", "author", "description", "file", "commands", "apps", "license", "sandbox"}
    if unknown:
        problems.append("unknown keys in plugin.json: " + ", ".join(sorted(unknown)))
    for entry in (e for e in os.listdir(folder) if not _junk(e)):
        if entry != fname and entry not in ALLOWED_FILES:
            problems.append("file '%s' is not allowed (only the plugin, plugin.json, README.md, LICENSE)" % entry)
    if not os.path.isfile(os.path.join(folder, "README.md")):
        problems.append("README.md is required (what the plugin does and what it touches)")
    if fname:
        path = os.path.join(folder, fname)
        if not os.path.isfile(path):
            problems.append("the plugin file '%s' does not exist" % fname)
        elif os.path.getsize(path) > MAX_FILE:
            problems.append("the plugin file is bigger than %d bytes" % MAX_FILE)
        else:
            try:
                with open(path, encoding="utf-8") as f:
                    ast.parse(f.read(), filename=fname)
            except (SyntaxError, ValueError, UnicodeDecodeError) as e:
                problems.append("the plugin file does not compile: %s" % type(e).__name__)
    return problems


def read_official(root):
    """Names listed in the OFFICIAL file (one per line, # comments). Only maintainers change that file (CODEOWNERS: * is theirs)."""
    try:
        with open(os.path.join(root, "OFFICIAL"), encoding="utf-8") as f:
            return sorted({l.split("#")[0].strip() for l in f if l.split("#")[0].strip()})
    except OSError:
        return []


def plugin_names(root):
    base = os.path.join(root, "plugins")
    return sorted(n for n in os.listdir(base) if os.path.isdir(os.path.join(base, n))) if os.path.isdir(base) else []
