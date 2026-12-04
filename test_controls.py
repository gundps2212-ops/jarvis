import unittest
from browser_control import browser_intent, is_youtube
from brain import ai_intent

class Controls(unittest.TestCase):
    def test_skip(self):
        self.assertEqual(browser_intent("Skip the add"), "skip")
        self.assertEqual(browser_intent("Hey Jarvis skip the ad"), "skip")
        self.assertEqual(browser_intent("अॅड स्किप कर"), "skip")
        self.assertIsNone(browser_intent("don't skip ad"))
    def test_video(self):
        self.assertEqual(browser_intent("pause video"), "pause")
        self.assertEqual(browser_intent("resume music"), "resume")
    def test_domain(self):
        self.assertTrue(is_youtube("https://www.youtube.com/watch?v=1"))
        self.assertFalse(is_youtube("https://youtube.com.example.org/"))
    def test_ai(self):
        self.assertTrue(ai_intent("write code for calculator"))
        self.assertTrue(ai_intent("कोड लिही पायथन"))
        self.assertIsNone(ai_intent("open YouTube"))

if __name__ == "__main__":
    unittest.main()
