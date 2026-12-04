import unittest
from unittest.mock import patch
from media import media_intent, video_url, search_url

class MediaTests(unittest.TestCase):
    def test_compound(self):
        self.assertEqual(media_intent("Open YouTube and play Believer"), ("play", "believer"))
        self.assertEqual(media_intent("ओपन यूट्यूब अँड प्ले द एंड दम साँग"), ("play", "द एंड दम साँग"))
    def test_multilingual(self):
        self.assertEqual(media_intent("यूट्यूबवर") , None)
        self.assertEqual(media_intent("YouTube वर मराठी गाणी लाव"), ("play", "मराठी गाणी"))
        self.assertEqual(media_intent("play Believer on YouTube"), ("play", "believer"))
    def test_other(self):
        self.assertIsNone(media_intent("search Google for Python"))
        self.assertIsNone(media_intent("open YouTube"))
        self.assertIsNone(media_intent("do not play Believer"))
    @patch("media.subprocess.run", side_effect=OSError)
    def test_fallback(self, run):
        self.assertEqual(video_url("test"), (search_url("test"), False))

if __name__ == "__main__":
    unittest.main()
