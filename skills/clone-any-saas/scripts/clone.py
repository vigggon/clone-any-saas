"""Knows which step a clone is at, what ends the step, and which skill comes next. Also runs the plugin's hooks.

    python clone.py start               begin in this folder: makes .clone/ with the default rules
    python clone.py status              the current step, its skill and what is left
    python clone.py next                go to the next step, if this one is finished
    python clone.py approve <step>      record the user's yes (sandbox, guardrails, skip, manual); only after they gave it
    python clone.py back <step>         return to an earlier step; back to "test" asks for new rounds
    python clone.py set tests a b       the folders with the tests (default: tests)
    python clone.py set areas board     steps 3 to 5 for these areas only, to have a first version early; "all" ends that
    python clone.py try "git push" ...  what the rules say about these commands or addresses
    python clone.py set docs docs/x     the folder with the documents (default: docs/product)

.clone/rules.json: "never" and "ask" are lists of {"pattern", "why"}. A pattern is a regular expression, case ignored,
searched in shell commands, in file paths, and in the name and input of connector and browser tools; "before_build" lists what may be written before the build step. The rules catch mistakes. They do not stop
someone who wants around them, so keep production and secrets out of reach as well.
"""
import argparse
import contextlib
import fnmatch
import importlib.util
import io
import json
import os
import pathlib
import re
import sys

SKILLS = pathlib.Path(__file__).resolve().parents[2]
STEPS = {
    "sandbox": ("1", "Build a safe sandbox", "set-guardrails"),
    "guardrails": ("2", "Set the guardrails", "set-guardrails"),
    "document": ("3", "Document before you code", "document-any-product"),
    "skip": ("4", "Decide what to skip", "decide-what-to-skip"),
    "build": ("5", "Build in parallel", "build-in-parallel"),
    "test": ("6 and 7", "Test with personas, repeat until quiet", "find-fix-repeat"),
    "manual": ("8", "The user tests by hand", "clone-any-saas"),
    "done": ("done", "Nothing left", "clone-any-saas"),
}
ORDER = list(STEPS)
NEEDS_YES = ["sandbox", "guardrails", "skip", "manual"]
RULES = {
    "never": [
        {"why": "files with secrets", "pattern": r"(^|[\s/\\\"'=@:<(])\.env(?!\.(example|sample|test)\b)(?![\w-])"},
        {"why": "keys and saved passwords", "pattern": r"[\s/\\~]\.(ssh|aws|azure|gnupg|kube|pgpass|git-credentials)\b"},
        {"why": "a force push destroys history", "pattern": r"\bgit\b.*\spush\s(.*\s)?(--force(?!-with-lease)|-f\b)"},
        {"why": "deletes outside the project", "pattern": r"\brm\s+-\w*r\w*\s+(-\S+\s+)*[\"']?([/~]|[a-z]:|\.\.)|\bRemove-Item\b(?=.*\s-r).*\s[\"']?([/\\~]|[a-z]:|\.\.|\$HOME)"},
        {"why": "deletes the data of other projects too", "pattern": r"\bdocker\s+(system|volume)\s+prune\b"},
    ],
    "ask": [
        {"why": "a push leaves this computer", "pattern": r"\bgit\b.*\spush\b"},
        {"why": "this publishes or deploys", "pattern": r"\b(npm|pnpm|yarn|docker|cargo)\s+(run\s+)?(publish|push|deploy)\b|^\s*(npx\s+)?(vercel|netlify|fly|heroku|wrangler)\s"},
    ],
    "before_build": ["docs/", "tools/", ".clone/", ".claude/", ".gitignore", "*.md"],
}
FILE_TOOLS = {"Read", "Grep", "Glob", "Write", "Edit", "MultiEdit", "NotebookEdit"}
SHELLS = {"Bash", "PowerShell", "shell", "exec_command"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Clone:
    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        self.folder = self.root / ".clone"
        file = self.folder / "state.json"
        self.state = json.loads(file.read_text(encoding="utf-8")) if file.exists() else None

    @classmethod
    def around(cls, folder):
        folder = pathlib.Path(folder).resolve()
        for place in [folder, *folder.parents]:
            if (place / ".clone" / "state.json").exists():
                return cls(place)
        return None

    @property
    def step(self):
        return self.state["step"]

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "state.json").write_text(json.dumps(self.state, indent=2) + "\n", encoding="utf-8", newline="\n")

    def rules(self):
        rules = json.loads((self.folder / "rules.json").read_text(encoding="utf-8"))
        for kind in ("never", "ask"):
            rules[kind] = [{"pattern": r, "why": r} if isinstance(r, str) else r for r in rules[kind]]
            for rule in rules[kind]:
                re.compile(rule["pattern"])
                rule["why"]
        rules["before_build"]
        return rules

    def start(self):
        if self.state is None:
            self.state = {"step": "sandbox", "approved": [], "docs": "docs/product", "tests": ["tests"], "areas": [], "rounds_before": 0, "announced": ""}
            self.save()
        rules = self.folder / "rules.json"
        if not rules.exists():
            rules.write_text(json.dumps(RULES, indent=2) + "\n", encoding="utf-8", newline="\n")

    def left(self):
        """What keeps the current step from being finished; empty when it is."""
        step, out = self.step, []
        if step == "sandbox":
            out += self.note("SANDBOX.md", "what the sandbox is")
        if step == "guardrails":
            try:
                self.rules()
            except (OSError, ValueError, KeyError, TypeError, re.error) as error:
                out.append(f".clone/rules.json is broken: {error!r}")
        if step in ("document", "skip", "build"):
            out += self.documents(built=step == "build")
        if step == "build":
            out += self.note("COMPARED.md", "how the clone and the original answered the same input")
        if step == "test":
            out += self.rounds()
        if step in NEEDS_YES and step not in self.state["approved"]:
            out.append(f"the user has not approved: {step}")
        return out

    def note(self, name, about):
        """A note in .clone must exist, and its open boxes are things left to do."""
        file = self.folder / name
        text = file.read_text(encoding="utf-8") if file.exists() else ""
        out = [] if text.strip() else [f".clone/{name} does not say {about}"]
        return out + [f"open in .clone/{name}: {line}" for line in re.findall(r"^\s*[-*] \[ \]\s*(.+)$", text, re.M)]

    def docs(self):
        check = load("check", SKILLS / "document-any-product/scripts/check.py")
        docs = check.Docs(self.root / self.state["docs"])
        docs.areas = set(self.state.get("areas", []))
        return docs

    def built(self):
        docs = self.docs()
        features = [f for f in docs.features() if docs.due(f)]
        kept = [f for f in features if f["priority"] != "leave-out"]
        return f"built: {sum(f['status'] == 'built' for f in kept)} of {len(kept)} features ({len(features) - len(kept)} left out)"

    def documents(self, built):
        docs, text = self.docs(), io.StringIO()
        with contextlib.redirect_stdout(text):
            docs.check(True, [self.root / t for t in self.state["tests"]] if built else None, self.state.get("areas", []))
        return docs.problems

    def rounds(self):
        coverage = load("coverage", SKILLS / "find-fix-repeat/scripts/coverage.py").Coverage(self.root / ".find-fix-repeat")
        verdict = coverage.verdict()
        if not verdict.startswith("STOP"):
            return [verdict]
        rule = json.loads(coverage.rule_file.read_text(encoding="utf-8"))
        missing = self.state["rounds_before"] + rule["in_a_row"] - max(coverage.rounds(), default=0)
        return [f"{missing} more rounds since the user's own test"] if self.state["rounds_before"] and missing > 0 else []

    def go(self, step):
        if step == "test" and ORDER.index(self.step) > ORDER.index("test"):
            coverage = load("coverage", SKILLS / "find-fix-repeat/scripts/coverage.py").Coverage(self.root / ".find-fix-repeat")
            self.state["rounds_before"] = max(coverage.rounds(), default=0)
        if ORDER.index(step) < ORDER.index(self.step):
            # What the user agreed to about the steps that are done again must be agreed again.
            self.state["approved"] = [a for a in self.state["approved"] if ORDER.index(a) < ORDER.index(step)]
        self.state.update(step=step, announced="")
        self.save()

    def describe(self):
        number, title, skill = STEPS[self.step]
        areas = self.state.get("areas") if self.step in ("document", "skip", "build") else None
        return f"step {number}: {title}. Use the skill {skill}." + (f" For now only: {', '.join(areas)}." if areas else "")

    def show(self):
        left = self.left()
        print(self.describe())
        if self.step == "build":
            print(self.built())
        for line in left[:20]:
            print(f"- {line}")
        print(f"still open: {len(left)}" if left else "finished: run next")


def matching(rules, text):
    for kind in ("never", "ask"):
        for rule in rules[kind]:
            if re.search(rule["pattern"], text, re.I | re.M):
                return kind, rule["why"]
    return None, None


def decide(kind, why):
    if kind == "ask" and os.environ.get("PLUGIN_ROOT"):
        # Codex cannot ask from a hook: it would let the call through.
        kind, why = "deny", f"{why} Ask the user to do this themselves."
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": kind, "permissionDecisionReason": f"clone-any-saas: {why}"}}


def before_tool(clone, data):
    tool, given = data.get("tool_name", ""), data.get("tool_input") or {}
    command = given.get("command", "")
    command = command if isinstance(command, str) else " ".join(map(str, command))
    paths = [given.get("file_path") or given.get("notebook_path") or given.get("path")] if tool in FILE_TOOLS else []
    if tool == "apply_patch":
        paths = re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", command, re.M)
    inside = []
    for path in filter(None, paths):
        full = (pathlib.Path(data.get("cwd") or clone.root) / path).resolve()
        if full.is_relative_to(clone.root):
            inside.append(full.relative_to(clone.root).as_posix())
    writes = tool not in ("Read", "Grep", "Glob")

    if writes and ".clone/state.json" in inside:
        return decide("deny", "the step is changed with clone.py, not by hand.")
    if writes and ".clone/rules.json" in inside:
        return decide("ask", "this changes the rules the user agreed to.") if "guardrails" in clone.state["approved"] else {}
    try:
        rules = clone.rules()
    except (OSError, ValueError, KeyError, TypeError, re.error) as error:
        return decide("deny", f".clone/rules.json is broken, repair it first: {error!r}")

    if tool in SHELLS:
        text = command
    elif tool.startswith("mcp__") or tool == "WebFetch":
        text = tool + " " + json.dumps(given, ensure_ascii=False)
    else:
        text = "\n".join(filter(None, paths))
    kind, why = matching(rules, text)
    if kind:
        return decide("deny" if kind == "never" else "ask", ("never allowed" if kind == "never" else "needs the user's yes") + f" by the rules in .clone/rules.json: {why}.")
    if tool in SHELLS and re.search(r"clone\.py\b.*\bapprove\b", text):
        return decide("ask", "this records your approval of the step. Say yes only if you have seen what it covers.")
    if writes and ORDER.index(clone.step) < ORDER.index("build"):
        for path in inside:
            if not any(path.startswith(a) if a.endswith("/") else fnmatch.fnmatch(path, a) for a in rules["before_build"]):
                return decide("deny", f"no product code before the documents are finished. Now: {clone.describe()} ({path})")
    return {}


def hook(stream):
    try:
        data = json.loads(stream.read())
        clone = Clone.around(data.get("cwd") or ".")
    except (ValueError, AttributeError, OSError):
        return
    if clone is None:
        return
    event, answer = data.get("hook_event_name"), {}
    if event == "PreToolUse":
        answer = before_tool(clone, data)
    elif event == "SessionStart" and clone.step != "done":
        left = clone.left()
        text = f"This project is a clone in progress (clone-any-saas), at {clone.describe()} Still open: {len(left)}; see: python \"{__file__}\" status"
        answer = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}
    elif event == "Stop" and clone.step not in ("done", clone.state["announced"]) and not data.get("stop_hook_active") and not clone.left():
        clone.state["announced"] = clone.step
        clone.save()
        answer = {"decision": "block", "reason": f"The step \"{STEPS[clone.step][1]}\" is finished. Run python \"{__file__}\" next and go on with the skill it names, unless the user asked you to wait."}
    if answer:
        print(json.dumps(answer))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "status", "next", "hook"):
        commands.add_parser(name)
    commands.add_parser("approve").add_argument("step", choices=NEEDS_YES)
    commands.add_parser("back").add_argument("step", choices=ORDER[:-1])
    change = commands.add_parser("set")
    change.add_argument("what", choices=["tests", "docs", "areas"])
    change.add_argument("value", nargs="+")
    commands.add_parser("try").add_argument("text", nargs="+")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    if args.command == "hook":
        return hook(sys.stdin)
    if args.command == "start":
        clone = Clone(args.project)
        clone.start()
        return clone.show()
    clone = Clone.around(args.project)
    if clone is None:
        sys.exit("no clone here: run start first")
    if args.command == "try":
        for text in args.text:
            kind, why = matching(clone.rules(), text)
            print(f"{kind or 'allowed'}\t{text}" + (f"\t({why})" if kind else ""))
        return
    if args.command == "next":
        if clone.step == "done" or clone.left():
            clone.show()
            sys.exit(0 if clone.step == "done" else 1)
        clone.go(ORDER[ORDER.index(clone.step) + 1])
    elif args.command == "approve":
        clone.state["approved"] = sorted({*clone.state["approved"], args.step})
        clone.save()
    elif args.command == "back":
        if ORDER.index(args.step) >= ORDER.index(clone.step):
            sys.exit(f"{args.step} is not before {clone.step}")
        clone.go(args.step)
    elif args.command == "set":
        clone.state[args.what] = args.value[0] if args.what == "docs" else [] if args.value == ["all"] else args.value
        clone.save()
    clone.show()


if __name__ == "__main__":
    main()
