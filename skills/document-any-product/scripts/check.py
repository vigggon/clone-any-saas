"""Keeps the documents of a product honest: nothing forgotten, nothing claimed without evidence.

    python check.py --dir docs/product init          make the folders and empty lists (keeps what is there)
    python check.py --dir docs/product check         report broken or missing links; use it all the time
    python check.py --dir docs/product check --done  also report what is unfinished; the work ends when this passes
    python check.py --dir docs/product check --built tests e2e   also: every kept feature is built and a test names its id
    ... check --done --areas board labels           only these areas must be finished (also with --built)
    python check.py --dir docs/product reviewed labels   after somebody else reviewed that area: its features move on, and
                                                   criteria that change later are reported until they are looked at again
    python check.py --dir docs/product sample 20     random criteria to check by hand against the product

All lists are tab-separated, one row per line, with a header:
surfaces.tsv         id, area, name, where, status (todo|recorded|skipped), evidence, reason
features/<area>.tsv  id (F-ABC-001), title, priority (must|should|could|leave-out), status (found|specced|reviewed|built),
                     sources (several with ;), spec, reason
Paths are relative to --dir. A source may also be an https address.
"""
import argparse
import hashlib
import pathlib
import random
import re
import sys

SURFACE = ["id", "area", "name", "where", "status", "evidence", "reason"]
FEATURE = ["id", "title", "priority", "status", "sources", "spec", "reason"]
SECTIONS = ["Summary", "Features", "Data", "Behavior", "Looks and words", "Who may do what", "Limits and errors", "Left out", "Open questions"]
ID = re.compile(r"\bF-[A-Z]{2,6}-\d{3}\b")
CRITERION = re.compile(r"^\s*- \*\*(AC-\d+)\*\*")
KNOWN = re.compile(r"\((seen|docs|guess):\s*([^)]*\S)\s*\)")


def is_url(text):
    return text.startswith(("https://", "http://"))


class Docs:
    def __init__(self, folder):
        self.root = pathlib.Path(folder)
        self.problems = []
        self.areas = set()
        self.known = {"seen": 0, "docs": 0, "guess": 0}

    def report(self, where, what):
        self.problems.append(f"{where}: {what}")

    def exists(self, name):
        return is_url(name) or (self.root / name.split("#")[0]).is_file()

    def rows(self, path, columns):
        if not path.exists():
            return []
        out, name = [], path.relative_to(self.root).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines()[1:], 2):
            if not line.strip():
                continue
            cells = [c.strip() for c in line.split("\t")]
            # Editors drop trailing tabs, so only the empty cells at the end may be missing.
            if len(cells) in range(5, len(columns)):
                cells += [""] * (len(columns) - len(cells))
            if len(cells) != len(columns):
                self.report(f"{name} line {number}", f"{len(cells)} columns, expected {len(columns)}")
                continue
            out.append(dict(zip(columns, cells)))
        return out

    def surfaces(self):
        return self.rows(self.root / "surfaces.tsv", SURFACE)

    def features(self):
        return [f | {"area": p.stem} for p in sorted((self.root / "features").glob("*.tsv")) for f in self.rows(p, FEATURE)]

    def due(self, row):
        """Whether this row must be finished: all of them, unless only some areas are being worked on."""
        return not self.areas or row["area"] in self.areas

    def specs(self):
        return sorted((self.root / "specs").rglob("*.md"))

    def criteria(self, path):
        """Each criterion with its indented continuation lines."""
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        for i, line in enumerate(lines):
            found = CRITERION.match(line)
            if not found:
                continue
            block = [line.strip()]
            for following in lines[i + 1:]:
                if not re.match(r"\s+\S", following) or CRITERION.match(following):
                    break
                block.append(following.strip())
            yield found.group(1), " ".join(block)

    def one_of(self, row, column, allowed):
        if row[column] in allowed:
            return True
        self.report(row["id"], f"{column} must be one of {', '.join(allowed)}")
        return False

    def unique(self, rows):
        seen = set()
        for row in rows:
            if row["id"] in seen:
                self.report(row["id"], "used twice")
            seen.add(row["id"])
        return seen

    def check_surfaces(self, surfaces, features, done):
        self.unique(surfaces)
        used = {s.strip().split("#")[0] for f in features for s in f["sources"].split(";")}
        if done and not surfaces:
            self.report("surfaces.tsv", "no surfaces")
        for s in surfaces:
            if not self.one_of(s, "status", ["todo", "recorded", "skipped"]):
                continue
            if s["status"] == "skipped" and not s["reason"]:
                self.report(s["id"], "skipped without a reason")
            if s["status"] == "todo" and done and self.due(s):
                self.report(s["id"], "nobody has opened it")
            if s["status"] == "recorded":
                if not s["evidence"] or not self.exists(s["evidence"]):
                    self.report(s["id"], f"evidence not found: {s['evidence'] or '(none)'}")
                elif s["evidence"].split("#")[0] not in used:
                    self.report(s["id"], f"no feature uses {s['evidence']}")

    def check_features(self, features, done, tested):
        for f in features:
            if not ID.fullmatch(f["id"]):
                self.report(f["id"], "an id looks like F-ABC-001")
            ok = self.one_of(f, "priority", ["must", "should", "could", "leave-out"])
            ok = self.one_of(f, "status", ["found", "specced", "reviewed", "built"]) and ok
            sources = [s.strip() for s in f["sources"].split(";") if s.strip()]
            if not sources:
                self.report(f["id"], "no source: what was never seen is not a feature")
            for s in sources:
                if not self.exists(s):
                    self.report(f["id"], f"source not found: {s}")
            if not ok:
                continue
            if f["priority"] == "leave-out":
                if not f["reason"]:
                    self.report(f["id"], "left out without a reason")
                continue
            if not self.due(f):
                pass
            elif tested is not None and f["status"] != "built":
                self.report(f["id"], f"still {f['status']}, not built")
            elif tested is not None and f["id"] not in tested:
                self.report(f["id"], "no test names it")
            elif done and f["status"] not in ("reviewed", "built"):
                self.report(f["id"], f"still {f['status']}, not reviewed")
            if f["status"] != "found":
                if not f["spec"] or not self.exists(f["spec"]):
                    self.report(f["id"], f"spec not found: {f['spec'] or '(none)'}")
                elif f["id"] not in ID.findall((self.root / f["spec"]).read_text(encoding="utf-8-sig")):
                    self.report(f["id"], f"{f['spec']} does not mention it")

    def check_spec(self, path, ids):
        name, text = path.relative_to(self.root).as_posix(), path.read_text(encoding="utf-8-sig")
        headings = {line[3:].strip() for line in text.splitlines() if line.startswith("## ")}
        for section in SECTIONS:
            if section not in headings:
                self.report(name, f"missing section: {section}")
        for ident in sorted(set(ID.findall(text)) - ids):
            self.report(name, f"{ident} is not in the feature list")
        numbers = set()
        for number, block in self.criteria(path):
            where = f"{name} {number}"
            if number in numbers:
                self.report(where, "used twice")
            numbers.add(number)
            marks = KNOWN.findall(block)
            if not marks:
                self.report(where, "does not say how it is known: (seen: file), (docs: file) or (guess: why)")
                continue
            # A criterion is only as sure as its weakest part.
            kinds = [kind for kind, _ in marks]
            self.known["guess" if "guess" in kinds else "docs" if "docs" in kinds else "seen"] += 1
            for kind, value in marks:
                for source in [] if kind == "guess" else re.split(r"\s*[;,]\s*", value):
                    if kind == "seen" and (is_url(source) or source.startswith("evidence/public/")):
                        self.report(where, "seen, but cites public documentation: use docs")
                    elif not self.exists(source):
                        self.report(where, f"evidence not found: {source}")
        if not numbers:
            self.report(name, "no acceptance criteria")

    def ids_in_tests(self, folders):
        found = set()
        for folder in map(pathlib.Path, folders):
            if not folder.exists():
                self.report(folder.as_posix(), "test folder not found")
            for path in [folder] if folder.is_file() else folder.rglob("*"):
                if path.is_file() and not {"node_modules", "target", ".git"} & set(path.parts) and path.stat().st_size < 1_000_000:
                    found |= set(ID.findall(path.read_text(encoding="utf-8", errors="ignore")))
        return found

    def looked_at(self, area):
        file = self.root / "reviews" / f"{area}.seen"
        return set(file.read_text(encoding="utf-8").split()) if file.exists() else set()

    def prints(self, area):
        """A fingerprint of every criterion of an area, with its place."""
        for path in sorted((self.root / "specs" / area).rglob("*.md")):
            for number, block in self.criteria(path):
                text = " ".join(re.sub(r"\*\*AC-\d+\*\*", "", block).split())
                yield f"{path.relative_to(self.root).as_posix()} {number}", hashlib.sha256(text.encode()).hexdigest()[:16]

    def reviewed(self, area):
        if not (self.root / "reviews" / f"{area}.md").exists():
            sys.exit(self.fail(f"write what the review found in reviews/{area}.md first"))
        (self.root / "reviews" / f"{area}.seen").write_text("\n".join(sorted({p for _, p in self.prints(area)})) + "\n", encoding="utf-8", newline="\n")
        file = self.root / "features" / f"{area}.tsv"
        lines = [line.split("\t") for line in file.read_text(encoding="utf-8-sig").splitlines()]
        for cells in lines[1:]:
            if len(cells) > 3 and cells[3].strip() == "specced":
                cells[3] = "reviewed"
        file.write_text("\n".join("\t".join(c) for c in lines) + "\n", encoding="utf-8", newline="\n")
        print(f"{area}: reviewed")

    @staticmethod
    def fail(text):
        print(text)
        return 1

    def check(self, done, tests=None, areas=()):
        done, self.areas = done or tests is not None, set(areas)
        surfaces, features = self.surfaces(), self.features()
        for area in sorted(self.areas):
            if not any(s["area"] == area for s in surfaces) or not any(f["area"] == area for f in features):
                self.report(area, "nothing listed for this area")
        ids = self.unique(features)
        self.check_surfaces(surfaces, features, done)
        self.check_features(features, done, None if tests is None else self.ids_in_tests(tests))
        if done and not features:
            self.report("features", "no features")
        for path in self.specs():
            self.check_spec(path, ids)
        for area in sorted({f["area"] for f in features if f["status"] in ("reviewed", "built") and self.due(f)}) if done else []:
            seen = self.looked_at(area)
            for where, mark in self.prints(area):
                if mark not in seen:
                    self.report(where, "changed since the review")
        for problem in self.problems:
            print(problem)
        count = lambda rows, key: ", ".join(f"{sum(r[key] == v for r in rows)} {v}" for v in sorted({r[key] for r in rows})) or "none"
        print(f"\nsurfaces: {count(surfaces, 'status')}\nfeatures: {count(features, 'status')}")
        print("criteria: " + ", ".join(f"{n} {kind}" for kind, n in self.known.items()))
        print(f"{len(self.problems)} problems")
        return 1 if self.problems else 0

    def sample(self, count):
        every = [f"{p.relative_to(self.root).as_posix()} {block[2:].replace('**', '')}" for p in self.specs() for _, block in self.criteria(p)]
        print("\n".join(random.sample(every, min(count, len(every)))))

    def init(self):
        for folder in ("features", "evidence/public", "specs", "reviews"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        file = self.root / "surfaces.tsv"
        if not file.exists():
            file.write_text("\t".join(SURFACE) + "\n", encoding="utf-8", newline="\n")
        print(f"ready: {self.root}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    check = commands.add_parser("check")
    check.add_argument("--done", action="store_true")
    check.add_argument("--built", nargs="+", metavar="TESTS", help="folders with the tests")
    check.add_argument("--areas", nargs="+", default=[], help="only these areas must be finished")
    commands.add_parser("reviewed").add_argument("area")
    commands.add_parser("sample").add_argument("count", type=int)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    docs = Docs(args.dir)
    if args.command == "check":
        sys.exit(docs.check(args.done, args.built, args.areas))
    if args.command == "reviewed":
        return docs.reviewed(args.area)
    docs.sample(args.count) if args.command == "sample" else docs.init()


if __name__ == "__main__":
    main()
