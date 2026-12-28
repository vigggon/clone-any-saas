"""The same plugin ships to several tools: one name and version everywhere, and every skill and step connected."""
import importlib.util
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFESTS = ["plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json", ".antigravity-plugin/plugin.json"]
MARKETPLACES = [".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"]
SKILLS = sorted(p.parent for p in ROOT.glob("skills/*/SKILL.md"))
spec = importlib.util.spec_from_file_location("clone", ROOT / "skills/clone-any-saas/scripts/clone.py")
clone = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clone)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class Packaging(unittest.TestCase):
    def test_every_manifest_has_the_same_name_and_version(self):
        versions = {load(p)["version"] for p in MANIFESTS} | {load(p)["plugins"][0]["version"] for p in MARKETPLACES}
        self.assertEqual(len(versions), 1, versions)
        self.assertEqual({load(p)["name"] for p in MANIFESTS + MARKETPLACES}, {"clone-any-saas"})

    def test_every_skill_is_named_after_its_folder_and_says_when_to_use_it(self):
        for folder in SKILLS:
            head = (folder / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
            self.assertIn(f"name: {folder.name}\n", head)
            self.assertRegex(head, r"description: Use ")
            self.assertLess(len(head), 1024)

    def test_every_step_leads_to_a_skill_and_every_skill_belongs_to_a_step(self):
        self.assertEqual({skill for _, _, skill in clone.STEPS.values()}, {f.name for f in SKILLS})

    def test_the_readme_has_every_step_and_skill(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for number in range(1, 9):
            self.assertRegex(text, rf"(?m)^\| {number}\. ")
        for folder in SKILLS:
            self.assertIn(folder.name, text)

    def test_files_named_in_the_skills_exist(self):
        for folder in SKILLS:
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            for name in re.findall(r"<(?:this|skill) folder>/([\w./-]+\w)", text) + re.findall(r"`(\.\./[\w./-]+)`", text):
                self.assertTrue((folder / name).exists(), f"{folder.name}: {name}")

    def test_the_hooks_run_the_script_that_exists(self):
        hooks = load("hooks/hooks.json")["hooks"]
        self.assertEqual(set(hooks), {"SessionStart", "PreToolUse", "Stop"})
        for groups in hooks.values():
            for path in re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/([^\\"]+)', groups[0]["hooks"][0]["command"]):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_codex_finds_the_plugin_at_the_repository_root(self):
        entry = load(".agents/plugins/marketplace.json")["plugins"][0]
        self.assertEqual((entry["name"], entry["source"]), ("clone-any-saas", {"source": "local", "path": "./"}))


if __name__ == "__main__":
    unittest.main()
