import tempfile
import unittest
from pathlib import Path

from companion_core import (
    PermissionErrorSafe,
    build_workflow_command,
    ensure_within_approved_folder,
    list_approved_entries,
)


class CompanionCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()
        (self.root / "readme.txt").write_text("hello", encoding="utf-8")
        self.outside = Path(self.temp.name) / "outside.txt"
        self.outside.write_text("not allowed", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_approved_file_is_resolved(self):
        found = ensure_within_approved_folder(
            self.root / "readme.txt", [self.root], must_be_file=True
        )
        self.assertEqual(found.name, "readme.txt")

    def test_outside_file_is_rejected(self):
        with self.assertRaises(PermissionErrorSafe):
            ensure_within_approved_folder(self.outside, [self.root])

    def test_listing_is_non_recursive_and_limited(self):
        (self.root / "subfolder").mkdir()
        rows = list_approved_entries(self.root, [self.root], limit=10)
        self.assertEqual({row["name"] for row in rows}, {"readme.txt", "subfolder"})

    def test_unknown_workflow_is_rejected(self):
        with self.assertRaises(ValueError):
            build_workflow_command("arbitrary_command", self.root, [self.root])

    def test_workflow_is_fixed_and_project_scoped(self):
        command, requires_confirmation, cwd = build_workflow_command(
            "python_compile", self.root, [self.root]
        )
        self.assertIn("-m", command)
        self.assertIn("compileall", command)
        self.assertFalse(requires_confirmation)
        self.assertEqual(cwd, str(self.root.resolve()))

    def test_workflow_cannot_escape_approved_root(self):
        with self.assertRaises(PermissionErrorSafe):
            build_workflow_command("git_status", self.outside.parent, [self.root])


if __name__ == "__main__":
    unittest.main()
