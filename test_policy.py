"""Check policy parsing without compiling or loading native code."""
import json
import unittest
from harden import parse_policy

SHA = "f" * 64


class PolicyTests(unittest.TestCase):
    def test_approved_paths(self):
        entries = {"scripts/game.luau": SHA, "scripts/lib/util.luau": SHA, "plugins/Test.asi": SHA}
        self.assertEqual(parse_policy(json.dumps(entries)), entries)

    def test_no_script(self):
        for raw in ("{}", "[]", json.dumps({"plugins/test.asi": SHA})):
            with self.assertRaises(ValueError):
                parse_policy(raw)

    def test_invalid_names(self):
        for name in ("../test.asi", "plugins/aux.asi", "plugins/vise-menu.asi", "plugins/VISE-MENU.asi",
                     "scripts/../test.luau", "scripts/sub/test.luau", "scripts/test.lua", "mods/test.dll"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                parse_policy(json.dumps({"scripts/good.luau": SHA, name: SHA}))

    def test_invalid_digest(self):
        for value in (None, "A"*64, "f"*63, "z"*64):
            with self.assertRaises(ValueError):
                parse_policy(json.dumps({"scripts/game.luau": value}))

    def test_duplicate_keys(self):
        for name in ("good", "GOOD"):
            with self.assertRaises(ValueError):
                parse_policy('{"scripts/good.luau":"%s","scripts/%s.luau":"%s"}' % (SHA, name, SHA))


if __name__ == "__main__":
    unittest.main()
