"""Tests for the step tracker and the hooks."""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("clone", ROOT / "skills/clone-any-saas/scripts/clone.py")
clone = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clone)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name).resolve()
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PLUGIN_ROOT", None)

    def cli(self, *args, code=0):
        out, got = io.StringIO(), 0
        with contextlib.redirect_stdout(out):
            try:
                clone.main(["--project", str(self.dir), *args])
            except SystemExit as stop:
                got = stop.code or 0
        self.assertEqual(got, code, out.getvalue())
        return out.getvalue()

    def hook(self, event, **data):
        out = io.StringIO()
        text = json.dumps({"hook_event_name": event, "cwd": str(self.dir), **data})
        with contextlib.redirect_stdout(out):
            clone.hook(io.StringIO(text))
        return json.loads(out.getvalue()) if out.getvalue().strip() else {}

    def tool(self, name, **data):
        return self.hook("PreToolUse", tool_name=name, tool_input=data).get("hookSpecificOutput", {})

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def state(self, **changes):
        path = self.dir / ".clone/state.json"
        state = json.loads(path.read_text(encoding="utf-8")) | changes
        path.write_text(json.dumps(state), encoding="utf-8")


class Steps(Base):
    def test_a_step_ends_only_when_its_work_is_there_and_the_user_said_yes(self):
        self.cli("start")
        self.assertIn("SANDBOX.md", self.cli("next", code=1))
        self.write(".clone/SANDBOX.md", "A trial workspace with invented data.")
        self.assertIn("the user has not approved", self.cli("next", code=1))
        self.cli("approve", "sandbox")
        self.assertIn("set-guardrails", self.cli("next"))
        self.assertIn("guardrails", self.cli("status"))

    def test_start_twice_keeps_the_step(self):
        self.cli("start")
        self.state(step="build")
        self.cli("start")
        self.assertIn("step 5", self.cli("status"))

    def test_open_boxes_in_the_sandbox_note_are_things_left(self):
        self.cli("start")
        self.cli("approve", "sandbox")
        self.write(".clone/SANDBOX.md", "- [x] own login\n- [ ] who else is a member?\n")
        self.assertIn("who else is a member?", self.cli("next", code=1))

    def test_a_rule_can_be_tried(self):
        self.cli("start")
        self.assertIn("never", self.cli("try", "cat .env"))
        self.assertIn("ask", self.cli("try", "git push origin main"))
        out = self.cli("try", "git status", "cat .env").splitlines()
        self.assertTrue(out[0].startswith("allowed") and out[1].startswith("never"), out)

    def test_the_steps_can_cover_one_area(self):
        self.cli("start")
        self.state(step="document")
        self.cli("set", "areas", "board")
        self.assertIn("board: nothing listed for this area", self.cli("next", code=1))
        self.assertIn("only: board", self.cli("status"))
        self.cli("set", "areas", "all")
        self.assertNotIn("only:", self.cli("status"))

    def test_broken_rules_do_not_pass(self):
        self.cli("start")
        self.state(step="guardrails", approved=["guardrails"])
        self.write(".clone/rules.json", '{"never": ["("], "ask": [], "before_build": []}')
        self.assertIn("rules.json", self.cli("next", code=1))

    def test_documents_must_be_complete(self):
        self.cli("start")
        self.state(step="document")
        self.assertIn("no surfaces", self.cli("next", code=1))

    def building(self):
        self.cli("start")
        self.state(step="build")
        self.write("docs/product/features/BRD.tsv", "id\ttitle\tpriority\tstatus\tsources\tspec\treason\n"
                   "F-BRD-001\tOne\tmust\tbuilt\tREADME.md\t\t\nF-BRD-002\tTwo\tmust\treviewed\tREADME.md\t\t\n"
                   "F-BRD-003\tThree\tcould\tfound\tREADME.md\t\tnobody uses it\n".replace("could\tfound", "leave-out\tfound"))

    def test_the_build_step_counts_what_is_built_of_what_is_kept(self):
        self.building()
        self.assertIn("built: 1 of 2 features (1 left out)", self.cli("status"))

    def test_the_build_ends_only_when_the_clone_was_compared_with_the_original(self):
        self.building()
        self.assertIn(".clone/COMPARED.md does not say", self.cli("status"))
        self.write(".clone/COMPARED.md", "Same mails to both.\n- [ ] dates lose their time zone\n- [x] order of the list\n")
        said = self.cli("status")
        self.assertIn("open in .clone/COMPARED.md: dates lose their time zone", said)
        self.assertNotIn("order of the list", said)
        self.write(".clone/COMPARED.md", "The original is gone, compared with the evidence instead.\n")
        self.assertNotIn("COMPARED", self.cli("status"))

    def test_what_the_user_finds_by_hand_needs_new_rounds(self):
        self.cli("start")
        self.write(".find-fix-repeat/coverage.tsv", "id\ttester\tlast_round\ttimes\tpriority\ttitle\na\tt\t2\t1\tmust\tA\n")
        rounds = "round\thigh\tmedium\tlow\tcomplete\n1\t0\t0\t0\tyes\n2\t0\t0\t0\tyes\n"
        self.write(".find-fix-repeat/rounds.tsv", rounds)
        self.write(".find-fix-repeat/stop-rule.json", '{"level": "low", "in_a_row": 2, "max_rounds": null, "budget": null}')
        self.state(step="test")
        self.cli("next")
        self.cli("back", "test")
        self.assertIn("2 more", self.cli("next", code=1))
        self.write(".find-fix-repeat/rounds.tsv", rounds + "3\t0\t0\t0\tyes\n4\t0\t0\t0\tyes\n")
        self.cli("next")


class Hooks(Base):
    def test_silent_in_other_projects(self):
        self.assertEqual(self.hook("SessionStart"), {})
        self.assertEqual(self.tool("Write", file_path=str(self.dir / "src/a.ts")), {})
        self.assertEqual(self.hook("Stop"), {})

    def test_session_start_names_the_step_and_the_skill(self):
        self.cli("start")
        self.state(step="document")
        text = self.hook("SessionStart")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("step 3", text)
        self.assertIn("document-any-product", text)

    def test_no_product_code_before_the_build_step(self):
        self.cli("start")
        self.state(step="document")
        code, doc = str(self.dir / "src" / "a.ts"), str(self.dir / "docs" / "product" / "a.md")
        self.assertEqual(self.tool("Write", file_path=code)["permissionDecision"], "deny")
        self.assertEqual(self.tool("Write", file_path=doc), {})
        self.assertEqual(self.tool("Write", file_path=str(self.dir.parent / "elsewhere.ts")), {})
        patch = "*** Begin Patch\n*** Add File: src/b.ts\n+x\n*** End Patch"
        self.assertEqual(self.tool("apply_patch", command=patch)["permissionDecision"], "deny")
        self.state(step="build")
        self.assertEqual(self.tool("Write", file_path=code), {})

    def test_never_and_ask_rules(self):
        self.cli("start")
        self.write(".clone/rules.json", json.dumps({"never": [r"prod\.example\.com"], "ask": [r"\bgit push\b"], "before_build": ["docs/"]}))
        self.assertEqual(self.tool("Bash", command="curl https://prod.example.com")["permissionDecision"], "deny")
        self.assertEqual(self.tool("mcp__browser__navigate", url="https://PROD.example.com/x")["permissionDecision"], "deny")
        self.assertEqual(self.tool("Bash", command="git push origin main")["permissionDecision"], "ask")
        self.assertEqual(self.tool("Bash", command="git status"), {})

    def test_a_rule_says_why_in_words(self):
        self.cli("start")
        self.write(".clone/rules.json", json.dumps({"never": [{"pattern": "/w/acme", "why": "acme is the real workspace"}], "ask": [], "before_build": []}))
        self.assertIn("acme is the real workspace", self.tool("WebFetch", url="https://x.example/w/acme")["permissionDecisionReason"])
        self.assertIn("acme is the real workspace", self.cli("try", "https://x.example/w/acme"))

    def test_a_connector_is_judged_by_its_name_too(self):
        self.cli("start")
        self.write(".clone/rules.json", json.dumps({"never": ["mcp__mail__send"], "ask": [], "before_build": []}))
        self.assertEqual(self.tool("mcp__mail__send", to="a@b.example")["permissionDecision"], "deny")

    def test_the_defaults_on_dangerous_and_on_ordinary_work(self):
        self.cli("start")
        stopped = ["cat .env; ls", "cat ~/.ssh/id_ed25519", "git push -f", "git push origin main", "rm -rf /", "rm -rf ~/x", "npm publish",
                   "Remove-Item -Recurse -Force C:/Users", "docker push r.example/x", "vercel deploy --prod", "docker volume prune -f"]
        free = ["git status", "node -e 'process.env.PORT'", "rm -rf dist", "rm -rf ./node_modules", "cat .env.example", "git commit -m 'docs: publish a schedule'",
                "cat docs/01-publish.md", "Remove-Item -Recurse dist", "docker compose up -d"]
        self.assertEqual([c for c in stopped if not self.tool("Bash", command=c)], [])
        self.assertEqual([c for c in free if self.tool("Bash", command=c)], [])
        self.assertEqual(self.tool("Grep", pattern="KEY", path=str(self.dir / ".env"))["permissionDecision"], "deny")

    def test_writing_about_something_forbidden_is_allowed(self):
        self.cli("start")
        self.write(".clone/rules.json", json.dumps({"never": ["delete workspace"], "ask": [], "before_build": ["docs/"]}))
        self.assertEqual(self.tool("Write", file_path=str(self.dir / "docs/a.md"), content="The menu has Delete workspace"), {})

    def test_the_default_rules_keep_secrets_out_of_reach(self):
        self.cli("start")
        self.assertEqual(self.tool("Read", file_path=str(self.dir / ".env"))["permissionDecision"], "deny")
        self.assertEqual(self.tool("Bash", command="cat .env")["permissionDecision"], "deny")
        self.assertEqual(self.tool("Read", file_path=str(self.dir / ".env.example")), {})

    def test_only_the_user_approves_and_loosens(self):
        self.cli("start")
        self.assertEqual(self.tool("Bash", command="python x/clone.py approve sandbox")["permissionDecision"], "ask")
        self.assertEqual(self.tool("Edit", file_path=str(self.dir / ".clone/state.json"))["permissionDecision"], "deny")
        rules = str(self.dir / ".clone" / "rules.json")
        self.assertEqual(self.tool("Edit", file_path=rules), {})
        self.state(approved=["guardrails"])
        self.assertEqual(self.tool("Edit", file_path=rules)["permissionDecision"], "ask")

    def test_where_the_tool_cannot_ask_the_answer_is_no(self):
        self.cli("start")
        os.environ["PLUGIN_ROOT"] = "x"
        self.assertEqual(self.tool("Bash", command="git push")["permissionDecision"], "deny")

    def test_broken_rules_block_instead_of_letting_everything_through(self):
        self.cli("start")
        self.write(".clone/rules.json", "{")
        self.assertEqual(self.tool("Bash", command="ls")["permissionDecision"], "deny")
        self.assertEqual(self.tool("Write", file_path=str(self.dir / ".clone/rules.json")), {})

    def test_stop_passes_on_to_the_next_step_once(self):
        self.cli("start")
        self.assertEqual(self.hook("Stop"), {})
        self.write(".clone/SANDBOX.md", "x")
        self.state(approved=["sandbox"])
        self.assertEqual(self.hook("Stop", stop_hook_active=True), {})
        self.assertEqual(self.hook("Stop")["decision"], "block")
        self.assertEqual(self.hook("Stop"), {})

    def test_garbage_input_never_breaks_the_session(self):
        with contextlib.redirect_stdout(io.StringIO()):
            clone.hook(io.StringIO(""))
            clone.hook(io.StringIO("not json"))


if __name__ == "__main__":
    unittest.main()
