"""Token-free regression tests for the Windows demonstration."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_linux_callback import CallbackCases, FAKE_CODEX, THREAD

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "windows-callback.ps1"
PWSH = shutil.which("pwsh.exe")


@unittest.skipUnless(os.name == "nt" and PWSH, "Requires Windows and PowerShell 7")
class WindowsCallbackTest(CallbackCases, unittest.TestCase):
    def run_case(self, mode, task_exit=0, existing_log=False, delivery="auto"):
        with tempfile.TemporaryDirectory(prefix="codex-callback-test-") as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            log_dir = root / "logs with spaces"
            log_dir.mkdir()
            calls_path = root / "calls.jsonl"
            fake = root / "fake_codex.py"
            fake.write_text(FAKE_CODEX, encoding="utf-8")
            codex = bin_dir / "codex.cmd"
            codex.write_text('@echo off\n"%PY_TEST%" "%FAKE_CODEX%" %*\nexit /b %errorlevel%\n')
            sleep = bin_dir / "pwsh.cmd"
            sleep.write_text('@echo off\nexit /b %TASK_EXIT%\n')
            env = dict(os.environ, MODE=mode, CALLS=str(calls_path), TASK_EXIT=str(task_exit),
                       PY_TEST=sys.executable, FAKE_CODEX=str(fake),
                       FAKE_CODEX_CMD=str(codex), FAKE_PWSH_CMD=str(sleep),
                       CALLBACK_EXAMPLE=str(EXAMPLE), CALLBACK_THREAD=THREAD,
                       CALLBACK_LOG_DIR=str(log_dir), CALLBACK_MODE=delivery)
            if existing_log:
                (log_dir / "task.log").write_text("keep this log\n", encoding="utf-8")
            # Shadow both commands in the isolated shell; invoke only the fake native shims.
            harness = (
                "function codex { & $env:FAKE_CODEX_CMD @args }; "
                "function pwsh { & $env:FAKE_PWSH_CMD @args }; "
                "if ((Get-Command codex).CommandType -ne 'Function' -or "
                "(Get-Command pwsh).CommandType -ne 'Function') { exit 91 }; "
                "& $env:CALLBACK_EXAMPLE $env:CALLBACK_THREAD $env:CALLBACK_LOG_DIR $env:CALLBACK_MODE; "
                "exit $LASTEXITCODE"
            )
            result = subprocess.run([PWSH, "-NoProfile", "-Command", harness],
                                    env=env, capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 91, "Mock commands did not resolve")
            calls = [json.loads(line) for line in calls_path.read_text().splitlines()] if calls_path.exists() else []
            task_log = (log_dir / "task.log").read_text(encoding="utf-8-sig")
            resume_log = (log_dir / "resume.log").read_text(encoding="utf-8-sig") if (log_dir / "resume.log").exists() else ""
            return result.returncode, calls, task_log, resume_log


if __name__ == "__main__":
    unittest.main()
