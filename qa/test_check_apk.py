"""Regression cases for the checks, independent of the installed Android SDK."""
import copy
from contextlib import redirect_stdout
import io
import os
import unittest
from unittest.mock import patch

from check_apk import compare, exercise


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.base = dict(package="org.example", code=17, certs={"a"}, sdk=26,
                         abis={"arm64-v8a", "x86_64"}, size=1000)
        self.current = copy.deepcopy(self.base)
        self.current["code"] = 18

    def test_incompatible_updates_fail(self):
        for key, value in [("package", "org.other"), ("code", 16), ("sdk", 27),
                           ("certs", {"b"}), ("abis", {"arm64-v8a"})]:
            with self.subTest(field=key), self.assertRaises(RuntimeError):
                compare(self.base, {**self.current, key: value}, "org.example")

    @patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""})
    def test_size_growth_is_only_a_warning(self):
        output = io.StringIO()
        with redirect_stdout(output):
            compare(self.base, self.current, "org.example")
            self.assertNotIn("::warning::", output.getvalue())
            compare(self.base, {**self.current, "size": 1060}, "org.example")
        self.assertIn("::warning::", output.getvalue())

    @patch.dict(os.environ, {"GITHUB_ACTIONS": "true"})
    @patch("check_apk.run", return_value="physical-device")
    def test_refuse_real_device(self, command):
        with self.assertRaises(RuntimeError):
            exercise("before.apk", "after.apk", self.base, self.current)
        command.assert_called_once_with("adb", "get-serialno")


if __name__ == "__main__":
    unittest.main()
