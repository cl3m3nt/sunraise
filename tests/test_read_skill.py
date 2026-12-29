import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "src"
with patch.object(sys, "path", [str(SRC), *sys.path]):
    from tools import read_skill


class ReadSkillTests(unittest.TestCase):
    def test_preserves_last_instruction(self):
        header = "---\nname: demo\ndescription: Example skill\n---\n"
        with TemporaryDirectory() as root, patch.object(read_skill, "SKILLS_DIR", root):
            path = Path(root) / "demo" / "SKILL.md"
            path.parent.mkdir()
            for body in ("Only instruction", "First\n\nLast instruction"):
                for ending in ("", "\n", "\r\n"):
                    with self.subTest(body=body, ending=ending):
                        path.write_bytes((header + body + ending).encode())
                        result = read_skill.read_skill("demo")
                        self.assertEqual(result, {"skill": "demo", "body": body})
