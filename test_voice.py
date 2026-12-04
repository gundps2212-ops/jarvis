import unittest
from voice import parse_command, resolve_app
from conversation import small_talk_intent

class VoiceTests(unittest.TestCase):
    def test_screenshot(self):
        self.assertEqual(parse_command("हाय जर्नी ओपन यूट्यूब", False), ("open", "youtube"))

    def test_mixed(self):
        for phrase in ("open YouTube", "यूट्यूब उघड", "ओपन यूट्यूब", "Hey Jarvis, open YouTube", "YouTube open kar"):
            with self.subTest(phrase=phrase):
                self.assertEqual(parse_command(phrase, False), ("open", "youtube"))

    def test_negation(self):
        self.assertIsNone(parse_command("यूट्यूब उघडू नको", False))
        self.assertIsNone(parse_command("do not open YouTube", False))

    def test_greeting(self):
        self.assertEqual(small_talk_intent("हाय जर्नी"), "greeting")

    def test_resolution(self):
        self.assertEqual(resolve_app("youtube", ["YouTube", "YouTube Music"]), "YouTube")
        self.assertIsNone(resolve_app("office", ["Office A", "Office B"]))

if __name__ == "__main__":
    unittest.main()
