import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from advanced import checked_file, Edit, apply_edit, propose_edit

class AdvancedTests(unittest.TestCase):
    def test_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"project"
            root.mkdir()
            f=root/"main.py"
            f.write_bytes(b"print(1)\n")
            with patch("advanced.installed_model", return_value="test"), patch("advanced.request", return_value={"message":{"content":"print(2)\n"}}):
                edit=propose_edit(root,"main.py","change number")
            self.assertIn("+print(2)",edit.diff())
            backup=apply_edit(edit,Path(tmp)/"backup")
            self.assertEqual(f.read_bytes(),b"print(2)\n")
            self.assertEqual(Path(backup).read_bytes(),b"print(1)\n")
            with self.assertRaises(RuntimeError):
                apply_edit(edit,Path(tmp)/"backup")
    def test_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in (".env","secret.json","../escape.py","C:/Windows/test.py"):
                with self.assertRaises((ValueError,OSError)):
                    checked_file(root,name)
    def test_truncated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"main.py").write_text("print(1)")
            with patch("advanced.installed_model",return_value="test"), patch("advanced.request",return_value={"done_reason":"length","message":{"content":"print(2)"}}):
                with self.assertRaises(ValueError):
                    propose_edit(root,"main.py","change")

if __name__ == "__main__":
    unittest.main()
