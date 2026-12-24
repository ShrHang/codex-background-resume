"""Token-free regression tests for the Linux demonstration."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "linux-callback.sh"
THREAD = "00000000-0000-4000-8000-000000000001"

FAKE_CODEX = r'''
import json
import os
import sys

args = sys.argv[1:]
with open(os.environ["CALLS"], "a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\n")

if args[:2] == ["exec", "resume"]:
    mode = os.environ["MODE"]
    target = args[-2]
    if mode == "success":
        print(json.dumps({"type": "thread.started", "thread_id": target}))
        print(json.dumps({"type": "turn.completed"}))
        sys.exit(0)
    if mode == "other-error":
        print("Error: authentication failed", file=sys.stderr)
        sys.exit(1)
    if mode == "wrong-thread":
        target = "00000000-0000-4000-8000-000000000002"
    if mode == "started":
        print(json.dumps({"type": "thread.started", "thread_id": target}))
    if mode == "unknown-event":
        print('  {"type":"future.event"}')
    print(f"Error: thread/resume: thread/resume failed: thread {target} already has an active writer (code -32600)", file=sys.stderr)
    sys.exit(1)

if args[0] == "queue":
    if os.environ["MODE"] == "queue-failure":
        print("Error: queue unavailable", file=sys.stderr)
        sys.exit(7)
    print("Queued message fake-message-id")
    sys.exit(0)

sys.exit(99)
'''


class CallbackCases:
    def test_direct_resume(self):
        code, calls, task_log, resume_log = self.run_case("success")
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:4], ["exec", "resume", "--skip-git-repo-check", "--json"])
        self.assertEqual(calls[0][-2], THREAD)
        self.assertIn("no new user instructions", calls[0][-1])
        self.assertIn("Exit code: 0", calls[0][-1])
        self.assertIn("Task exited with status 0", task_log)
        self.assertIn("turn.completed", resume_log)

    def test_failed_task_is_reported(self):
        code, calls, task_log, _ = self.run_case("success", task_exit=9)
        self.assertEqual(code, 0)  # delivery status, not task status
        self.assertIn("Exit code: 9", calls[0][-1])
        self.assertIn("Task exited with status 9", task_log)

    def test_writer_conflict_queues_once(self):
        code, calls, _, resume_log = self.run_case("conflict")
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1], ["queue", "--thread", THREAD, "--message", calls[0][-1]])
        self.assertIn("Queued message fake-message-id", resume_log)

    def test_queue_only(self):
        code, calls, _, resume_log = self.run_case("success", delivery="queue")
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:4], ["queue", "--thread", THREAD, "--message"])
        self.assertIn("Queued message fake-message-id", resume_log)

    def test_queue_only_failure_is_not_retried(self):
        code, calls, _, _ = self.run_case("queue-failure", delivery="queue")
        self.assertEqual(code, 7)
        self.assertEqual(len(calls), 1)

    def test_queue_failure_is_not_retried(self):
        code, calls, _, resume_log = self.run_case("queue-failure")
        self.assertEqual(code, 7)
        self.assertEqual(len(calls), 2)
        self.assertIn("Queue exited with status 7", resume_log)

    def test_ambiguous_or_unrelated_rejection_is_not_resent(self):
        for mode in ("started", "unknown-event", "wrong-thread", "other-error"):
            with self.subTest(mode=mode):
                code, calls, _, _ = self.run_case(mode)
                self.assertEqual(code, 1)
                self.assertEqual(len(calls), 1)

    def test_existing_log_is_not_overwritten(self):
        code, calls, task_log, _ = self.run_case("success", existing_log=True)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertEqual(task_log, "keep this log\n")


@unittest.skipIf(os.name == 'nt', 'Linux example requires Bash')
class CallbackTest(CallbackCases, unittest.TestCase):
    def run_case(self, mode, task_exit=0, existing_log=False, delivery='auto'):
        with tempfile.TemporaryDirectory(prefix="codex-callback-test-") as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            log_dir = root / "logs"
            log_dir.mkdir()
            calls_path = root / "calls.jsonl"
            codex = bin_dir / "codex"
            codex.write_text(f"#!{sys.executable}\n" + FAKE_CODEX, encoding="utf-8")
            codex.chmod(0o700)
            sleep = bin_dir / "sleep"
            sleep.write_text('#!/bin/sh\nexit "$TASK_EXIT"\n', encoding="utf-8")
            sleep.chmod(0o700)
            env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ["PATH"],
                       MODE=mode, CALLS=str(calls_path), TASK_EXIT=str(task_exit))
            if existing_log:
                (log_dir / "task.log").write_text("keep this log\n", encoding="utf-8")
            result = subprocess.run(["bash", str(EXAMPLE), THREAD, str(log_dir), delivery],
                                    env=env, capture_output=True, text=True, timeout=10)
            calls = [json.loads(line) for line in calls_path.read_text().splitlines()] if calls_path.exists() else []
            task_log = (log_dir / "task.log").read_text()
            resume_log = (log_dir / "resume.log").read_text() if (log_dir / "resume.log").exists() else ""
            return result.returncode, calls, task_log, resume_log


if __name__ == "__main__":
    unittest.main()
