param(
    [Parameter(Mandatory)][string]$ThreadId,
    [Parameter(Mandatory)][string]$LogDir,
    [ValidateSet('auto', 'queue')][string]$Mode = 'auto'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

if (-not [IO.Path]::IsPathFullyQualified($LogDir) -or
    -not (Test-Path -LiteralPath $LogDir -PathType Container) -or
    [string]::IsNullOrWhiteSpace($ThreadId)) { exit 2 }

Get-Command codex -ErrorAction Stop | Out-Null
$taskLog = Join-Path $LogDir 'task.log'
$resumeLog = Join-Path $LogDir 'resume.log'
# Use a new run directory; never overwrite previous delivery evidence.
New-Item -ItemType File -Path $taskLog, $resumeLog -ErrorAction Stop | Out-Null

"Task started at $(Get-Date -Format o)" | Out-File $taskLog -Encoding utf8 -Append
pwsh -NoProfile -Command 'Start-Sleep -Seconds 5' *>> $taskLog
$taskStatus = $LASTEXITCODE
"Task exited with status $taskStatus at $(Get-Date -Format o)" | Out-File $taskLog -Encoding utf8 -Append

$message = "Automated demo event (no new user instructions). Exit code: $taskStatus. Log: $taskLog. Confirm receipt only."

function Send-Queue {
    codex queue --thread $ThreadId --message $message *>> $resumeLog
    $status = $LASTEXITCODE
    "Queue exited with status $status at $(Get-Date -Format o)" | Out-File $resumeLog -Encoding utf8 -Append
    return $status
}

if ($Mode -eq 'queue') { exit (Send-Queue) }

codex exec resume --skip-git-repo-check --json $ThreadId $message *>> $resumeLog
$resumeStatus = $LASTEXITCODE
$lines = Get-Content -LiteralPath $resumeLog -Encoding utf8
"Exec resume exited with status $resumeStatus at $(Get-Date -Format o)" | Out-File $resumeLog -Encoding utf8 -Append

# Only a confirmed rejection before the callback starts permits another attempt.
$writerError = "Error: thread/resume: thread/resume failed: thread $ThreadId already has an active writer (code -32600)"
if ($resumeStatus -ne 0 -and $lines -ccontains $writerError -and -not ($lines -match '^\s*\{')) {
    'Active writer rejected resume before callback start. Queueing once.' | Out-File $resumeLog -Encoding utf8 -Append
    exit (Send-Queue)
}
exit $resumeStatus
