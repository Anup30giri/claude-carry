import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "claude-carry")
sys.dont_write_bytecode = True
_loader = importlib.machinery.SourceFileLoader("claude_carry", SCRIPT)
_spec = importlib.util.spec_from_loader("claude_carry", _loader)
carry = importlib.util.module_from_spec(_spec)
_loader.exec_module(carry)


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.work = os.path.join(self.root, "my shop")
        self.bin = os.path.join(self.root, "bin")
        os.makedirs(self.work)
        os.makedirs(self.bin)
        self.env = dict(os.environ, CLAUDE_CARRY_LISTS=os.path.join(self.root, "lists"),
                        CLAUDE_CONFIG_DIR=os.path.join(self.root, "config"),
                        PATH=self.bin + os.pathsep + os.environ["PATH"])
        self.write("bin/claude", '#!/bin/sh\necho "RAN $PWD $@"\n')
        os.chmod(os.path.join(self.bin, "claude"), 0o755)
        self.sign_in()

    def write(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def sign_in(self, account="new"):
        self.write("config/.claude.json", json.dumps(
            {"oauthAccount": {"accountUuid": account, "organizationUuid": "org"}}))

    def session(self, sid, account="old", age=3600, text="hello", transcript=True, **extra):
        when = time.time() - age
        entry = {"cliSessionId": sid, "title": sid, "cwd": self.work, "lastActivityAt": when * 1000}
        entry.update(extra)
        self.write("lists/{}/org/local_{}.json".format(account, sid), json.dumps(entry))
        if transcript:
            path = self.write("config/projects/p/{}.jsonl".format(sid), json.dumps(
                {"type": "user", "message": {"content": text}}) + "\n")
            os.utime(path, (when, when))

    def run_tool(self, *args, **kw):
        return subprocess.run([sys.executable, SCRIPT] + list(args), env=self.env,
                              input=kw.get("input", ""), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8", timeout=20)

    def ids(self, *args):
        return [r["id"] for r in json.loads(self.run_tool("--json", *args).stdout)]

    def test_newest_first_and_unusable_entries_skipped(self):
        self.session("older", age=9000)
        self.session("newer", age=600)
        self.session("archived", isArchived=True)
        self.session("no-transcript", transcript=False)
        self.write("lists/old/org/local_broken.json", "{nope")
        self.write("lists/old/org/local_list.json", "[]")
        self.assertEqual(self.ids(), ["newer", "older"])
        self.assertIn("archived", self.ids("--archived"))

    def test_filters(self):
        self.session("alpha", text="fix the Checkout page")
        self.session("beta", age=5 * 86400, error="You've hit your weekly limit · resets soon")
        self.assertEqual(self.ids("ALPHA", "shop"), ["alpha"])
        self.assertEqual(self.ids("--search", "checkout"), ["alpha"])
        self.assertEqual(self.ids("--days", "2"), ["alpha"])
        self.assertEqual(self.ids("--limited"), ["beta"])
        self.assertEqual(self.ids("-n", "1"), ["alpha"])

    def test_fuzzy_words(self):
        self.session("a", title="Staff alerts failing")
        self.session("b", title="Order details payment")
        self.session("c", title="Staff rota")
        self.assertEqual(self.ids("alrets"), ["a"])
        self.assertEqual(self.ids("paymnt", "order"), ["b"])
        self.assertEqual(self.ids("zebra"), [])
        # Too short to guess at. The accent keeps it from matching the random temp folder.
        self.session("short", title="ébc tool")
        self.assertEqual(self.ids("éc"), [])
        self.assertIn("Closest sessions", self.run_tool("--list", "alrets").stdout)
        self.session("d", title="Staf notes")
        self.assertEqual(self.ids("staf", "notes"), ["d"])
        self.assertNotIn("Closest", self.run_tool("--list", "staff").stdout)

    def test_searching_from_the_numbered_list(self):
        self.session("a", title="Staff alerts failing", age=100000)
        self.session("b", title="Order details payment")
        out = self.run_tool("-n", "1", input="alrets\n1\n").stdout
        self.assertIn("1 more not shown", out)
        self.assertIn("--resume a", out)
        self.assertNotIn("RAN", self.run_tool("-n", "1", input="2\n").stdout)

    def test_open_by_id(self):
        self.session("abc")
        self.assertIn("--desktop --resume abc", self.run_tool("--open", "abc").stdout)
        self.assertIn("No session", self.run_tool("--open", "ab").stderr)

    def test_labels_come_before_the_title(self):
        self.session("a", account="new", title="My title", error="You've hit your 5-hour limit")
        self.assertRegex(self.run_tool("--list").stdout, r"\[here, limit\] My title  \(my shop\)")

    def test_same_conversation_in_two_accounts_is_one_row(self):
        self.session("both", account="old", age=100)
        self.session("both", account="new", age=5000)
        self.session("only-old")
        rows = {r["id"]: r["here"] for r in json.loads(self.run_tool("--json").stdout)}
        self.assertEqual(rows, {"both": True, "only-old": False})
        self.assertEqual(self.ids("--elsewhere"), ["only-old"])

    def test_opens_in_the_session_folder(self):
        self.session("abc")
        out = self.run_tool(input="1\n").stdout
        self.assertIn("RAN {} --desktop --resume abc".format(os.path.realpath(self.work)), out)
        self.assertIn("--resume abc", self.run_tool("--terminal", input="1\n").stdout)
        self.assertNotIn("--desktop", self.run_tool("--terminal", input="1\n").stdout)

    def test_does_not_open_when_it_should_not(self):
        self.session("abc")
        for answer in ("\n", "9\n", "0\n", "x\n", ""):
            self.assertNotIn("RAN", self.run_tool(input=answer).stdout)
        dry = self.run_tool("--dry-run", input="1\n").stdout
        self.assertIn("'{}'".format(self.work), dry)
        self.assertNotIn("RAN", dry)

    def test_recently_changed_session_asks_first(self):
        self.session("busy", age=5)
        self.assertNotIn("RAN", self.run_tool(input="1\nn\n").stdout)
        self.assertIn("RAN", self.run_tool(input="1\ny\n").stdout)

    def test_clear_errors(self):
        self.session("gone", cwd=os.path.join(self.root, "missing"))
        self.assertIn("no longer exists", self.run_tool(input="1\n").stderr)
        self.session("gone")
        self.write("config/.claude.json", "{}")
        self.assertIn("claude auth login", self.run_tool(input="1\n").stderr)
        self.assertIn("No matching", self.run_tool("zzz").stderr)

    def test_preview_and_control_characters(self):
        self.session("abc", title="bad\x1b[31mtitle", text="last \x1b]0;x\x07words")
        out = self.run_tool(input="p 1\n\n").stdout
        self.assertIn("You: last", out)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)

    def test_preview_reads_only_the_end_of_a_long_file(self):
        rows = [json.dumps({"type": "assistant", "message": {"content": "m%d" % i}}) for i in range(500)]
        path = self.write("long.jsonl", "\n".join(rows) + "\n")
        found = [t for _, t in carry.messages(path, tail=1000)]
        self.assertEqual(found[-1], "m499")
        self.assertLess(len(found), 30)


if __name__ == "__main__":
    unittest.main()
