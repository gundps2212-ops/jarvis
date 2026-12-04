import unittest
from pc_control import pc_intent

class PCControlTests(unittest.TestCase):
    def test_status(self):
        self.assertEqual(pc_intent("System status"), ("status", ""))
        self.assertEqual(pc_intent("Hey Jarvis read screen"), ("screen", ""))
    def test_keyboard(self):
        self.assertEqual(pc_intent("Press Control S"), ("keys", "ctrl+s"))
        self.assertEqual(pc_intent("Press Ctrl+S"), ("keys", "ctrl+s"))
        self.assertEqual(pc_intent("Type Hello World"), ("type", "Hello World"))
    def test_mouse(self):
        self.assertEqual(pc_intent("Click at 500 300"), ("mouse_click", "500,300"))
    def test_files(self):
        self.assertEqual(pc_intent("Find file Project.pdf"), ("find", "project.pdf"))
    def test_reject(self):
        self.assertIsNone(pc_intent("do not shutdown computer"))
        self.assertIsNone(pc_intent("run arbitrary PowerShell"))
        self.assertIsNone(pc_intent("press win+r"))

if __name__ == "__main__":
    unittest.main()
