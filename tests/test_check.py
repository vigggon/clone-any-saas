"""Tests for the checker: python -m unittest discover -s tests"""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "skills" / "document-any-product" / "scripts" / "check.py"
spec = importlib.util.spec_from_file_location("check", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

SPEC = """# Labels: Managing labels

## Summary
Labels sort things.

## Features
- F-LBL-001 Create a label

## Data
- name: text, required

## Behavior
- **AC-1** Given the labels page When "New label" is clicked Then a row opens with the cursor in Name (seen: evidence/labels/record.md)
- **AC-2** Given a name that exists When saved Then it is refused
  (docs: evidence/public/labels.md)
- **AC-3** Given two people editing When both save Then the last one wins (guess: nobody tried it)

## Looks and words
Title "Labels".

## Who may do what
Everybody.

## Limits and errors
None seen.

## Left out
Nothing.

## Open questions
- Longest name?
"""


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        self.cli("init", code=0)
        self.write("evidence/labels/record.md", "seen")
        self.write("evidence/public/labels.md", "https://example.com/labels")
        self.write("specs/labels/01-managing.md", SPEC)
        self.surfaces("labels-page\tlabels\tLabels page\t/labels\trecorded\tevidence/labels/record.md\t")
        self.features("F-LBL-001\tCreate a label\tmust\treviewed\tevidence/labels/record.md\tspecs/labels/01-managing.md\t")
        self.write("reviews/labels.md", "3 criteria, all supported")
        self.cli("reviewed", "labels", code=0)

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def surfaces(self, *rows):
        head = (self.dir / "surfaces.tsv").read_text(encoding="utf-8").splitlines()[0]
        self.write("surfaces.tsv", "\n".join([head, *rows]) + "\n")

    def features(self, *rows, area="labels"):
        self.write(f"features/{area}.tsv", "\n".join(["id\ttitle\tpriority\tstatus\tsources\tspec\treason", *rows]) + "\n")

    def cli(self, *args, code):
        out, got = io.StringIO(), 0
        with contextlib.redirect_stdout(out):
            try:
                check.main(["--dir", str(self.dir), *args])
            except SystemExit as stop:
                got = stop.code
        self.assertEqual(got, code, out.getvalue())
        return out.getvalue()

    def test_complete_documents_pass_and_are_counted(self):
        out = self.cli("check", "--done", code=0)
        self.assertIn("0 problems", out)
        self.assertIn("1 seen, 1 docs, 1 guess", out)

    def test_init_keeps_what_is_there(self):
        self.cli("init", code=0)
        self.assertIn("labels-page", (self.dir / "surfaces.tsv").read_text(encoding="utf-8"))

    def test_a_surface_nobody_opened_blocks_only_the_end(self):
        self.surfaces("a\tlabels\tA\t/a\ttodo\t\t", "labels-page\tlabels\tL\t/l\trecorded\tevidence/labels/record.md\t")
        self.cli("check", code=0)
        self.assertIn("a: nobody has opened it", self.cli("check", "--done", code=1))

    def test_skipping_needs_a_reason(self):
        self.surfaces("a\tlabels\tA\t/a\tskipped\t\t")
        self.assertIn("a: skipped without a reason", self.cli("check", code=1))

    def test_recorded_needs_evidence_that_exists_and_that_a_feature_uses(self):
        self.surfaces("a\tlabels\tA\t/a\trecorded\tevidence/none.md\t")
        self.assertIn("a: evidence not found: evidence/none.md", self.cli("check", code=1))
        self.write("evidence/other/record.md", "x")
        self.surfaces("a\tlabels\tA\t/a\trecorded\tevidence/other/record.md\t")
        self.assertIn("a: no feature uses evidence/other/record.md", self.cli("check", code=1))

    def test_a_feature_needs_a_source(self):
        self.features("F-LBL-001\tCreate\tmust\treviewed\t\tspecs/labels/01-managing.md\t")
        self.assertIn("F-LBL-001: no source", self.cli("check", code=1))

    def test_a_feature_needs_a_reviewed_spec_at_the_end(self):
        self.features("F-LBL-001\tCreate\tmust\tspecced\tevidence/labels/record.md\tspecs/labels/01-managing.md\t")
        self.cli("check", code=0)
        self.assertIn("F-LBL-001: still specced", self.cli("check", "--done", code=1))

    def test_what_changed_after_the_review_needs_another_look(self):
        self.write("specs/labels/01-managing.md", SPEC.replace("the last one wins", "both are kept"))
        self.cli("check", code=0)
        self.assertIn("specs/labels/01-managing.md AC-3: changed since the review", self.cli("check", "--done", code=1))
        self.cli("reviewed", "labels", code=0)
        self.cli("check", "--done", code=0)

    def test_a_review_needs_its_report(self):
        (self.dir / "reviews/labels.md").unlink()
        self.assertIn("reviews/labels.md", self.cli("reviewed", "labels", code=1))

    def test_the_review_moves_the_features_on(self):
        self.features("F-LBL-001\tCreate\tmust\tspecced\tevidence/labels/record.md\tspecs/labels/01-managing.md\t")
        self.cli("reviewed", "labels", code=0)
        self.assertIn("\treviewed\t", (self.dir / "features/labels.tsv").read_text(encoding="utf-8"))

    def test_leaving_out_needs_a_reason_and_no_spec(self):
        row = "F-LBL-002\tMerge labels\tleave-out\tfound\thttps://example.com/x\t\t"
        keep = "F-LBL-001\tCreate\tmust\treviewed\tevidence/labels/record.md\tspecs/labels/01-managing.md\t"
        self.features(keep, row)
        self.assertIn("F-LBL-002: left out without a reason", self.cli("check", code=1))
        self.features(keep, row + "paid plan only")
        self.cli("check", "--done", code=0)

    def test_the_same_id_twice_is_reported_across_areas(self):
        self.features("F-LBL-001\tOther\tmust\tfound\thttps://example.com\t\t", area="views")
        self.assertIn("F-LBL-001: used twice", self.cli("check", code=1))

    def test_spec_and_list_must_agree(self):
        self.write("specs/labels/01-managing.md", SPEC.replace("F-LBL-001", "F-LBL-009"))
        out = self.cli("check", code=1)
        self.assertIn("specs/labels/01-managing.md: F-LBL-009 is not in the feature list", out)
        self.assertIn("F-LBL-001: specs/labels/01-managing.md does not mention it", out)

    def test_every_criterion_says_how_it_is_known(self):
        self.write("specs/labels/01-managing.md", SPEC.replace(" (guess: nobody tried it)", ""))
        self.assertIn("AC-3: does not say how it is known", self.cli("check", code=1))

    def test_the_products_own_words_are_not_something_seen(self):
        self.write("specs/labels/01-managing.md", SPEC.replace("seen: evidence/labels/record.md", "seen: evidence/public/labels.md"))
        self.assertIn("AC-1: seen, but cites public documentation", self.cli("check", code=1))

    def test_cited_evidence_must_exist(self):
        self.write("specs/labels/01-managing.md", SPEC.replace("seen: evidence/labels/record.md", "seen: evidence/labels/gone.md"))
        self.assertIn("AC-1: evidence not found: evidence/labels/gone.md", self.cli("check", code=1))

    def test_missing_sections_are_reported(self):
        self.write("specs/labels/01-managing.md", SPEC.replace("## Open questions", "## Other"))
        self.assertIn("missing section: Open questions", self.cli("check", code=1))

    def test_broken_rows_are_named_not_a_traceback(self):
        self.surfaces("a\tlabels", "b\tlabels\tB\t/b\tmaybe\t\t")
        out = self.cli("check", code=1)
        self.assertIn("surfaces.tsv line 2: 2 columns, expected 7", out)
        self.assertIn("b: status must be one of todo, recorded, skipped", out)

    def test_sample_gives_criteria_with_their_file(self):
        out = self.cli("sample", "2", code=0)
        self.assertEqual(out.count("specs/labels/01-managing.md AC-"), 2)

    def test_built_needs_a_test_that_names_the_feature(self):
        row = "F-LBL-001\tCreate\tmust\t{}\tevidence/labels/record.md\tspecs/labels/01-managing.md\t"
        tests = self.dir / "tests"
        self.write("tests/labels.test.ts", "test('something', () => {})")
        self.features(row.format("reviewed"))
        self.assertIn("F-LBL-001: still reviewed, not built", self.cli("check", "--built", str(tests), code=1))
        self.features(row.format("built"))
        self.cli("check", "--done", code=0)
        self.assertIn("F-LBL-001: no test names it", self.cli("check", "--built", str(tests), code=1))
        self.write("tests/labels.test.ts", "test('F-LBL-001 AC-1: opens a row', () => {})")
        self.cli("check", "--built", str(tests), code=0)

    def test_one_area_can_be_finished_before_the_others(self):
        self.surfaces("labels-page\tlabels\tL\t/l\trecorded\tevidence/labels/record.md\t", "b\tviews\tB\t/b\ttodo\t\t")
        self.features("F-VIW-001\tSave a view\tmust\tfound\thttps://example.com\t\t", area="views")
        self.cli("check", "--done", code=1)
        self.cli("check", "--done", "--areas", "labels", code=0)
        self.assertIn("nothing listed for this area", self.cli("check", "--done", "--areas", "labls", code=1))

    def test_empty_documents_are_not_done(self):
        with tempfile.TemporaryDirectory() as empty:
            self.dir = pathlib.Path(empty)
            self.cli("init", code=0)
            self.assertIn("no surfaces", self.cli("check", "--done", code=1))


if __name__ == "__main__":
    unittest.main()
