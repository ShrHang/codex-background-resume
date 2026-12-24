# Windows delivery example

The [example](../examples/windows-callback.ps1) waits five seconds and sends a real demo message. Run it only for an explicit callback test. For actual work, write a separate task-specific worker.

Use PowerShell 7 and an authenticated Codex CLI. Check CLI support and the originating thread ID before detaching. Run from the skill directory:

```powershell
$threadId = $env:CODEX_THREAD_ID
if (-not $threadId) { throw 'Missing originating thread ID' }
$runDir = Join-Path $env:TEMP ("codex-demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $runDir | Out-Null
$script = (Resolve-Path examples/windows-callback.ps1).Path
$arguments = "-NoProfile -File `"$script`" -ThreadId `"$threadId`" -LogDir `"$runDir`" -Mode auto"
Start-Process -FilePath (Get-Command pwsh).Source -ArgumentList $arguments `
    -WorkingDirectory (Get-Location).Path -WindowStyle Hidden `
    -RedirectStandardOutput "$runDir\launcher.log" `
    -RedirectStandardError "$runDir\launcher-error.log"
$runDir
```

Select `queue` instead of `auto` when the user will keep Codex running with a consumer available. Otherwise, `auto` tries direct resume and falls back once on an exact pre-execution writer conflict. Check the rejection format if the CLI changes.

Check `task.log` for startup and exit status, and `resume.log` for delivery. Direct resume can complete without reopening the desktop window; successful queue only confirms enqueueing. Keep the host running, use durable private logs for real jobs, and never resend ambiguous deliveries.
