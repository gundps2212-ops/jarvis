import unittest
from windows_control import windows_action

class WindowsActions(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(windows_action("Hey Jarvis volume up"), ("keys", "volumeup"))
        self.assertEqual(windows_action("आवाज कमी कर"), ("keys", "volumedown"))
    def test_settings(self):
        self.assertEqual(windows_action("open wifi settings"), ("settings", "network-wifi"))
    def test_reject(self):
        self.assertIsNone(windows_action("don't volume up"))
        self.assertIsNone(windows_action("run powershell"))
        self.assertIsNone(windows_action("shutdown computer"))

if __name__ == "__main__":
    unittest.main()
