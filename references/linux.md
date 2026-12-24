# Linux delivery example

The [example](../examples/linux-callback.sh) waits five seconds and sends a real demo message. Run it only for an explicit callback test. For actual work, write a separate task-specific worker.

Use Bash, util-linux setsid and an authenticated Codex CLI. Check CLI support and the originating thread ID before detaching. Run from the skill directory:

```bash
set -eu
thread_id=${CODEX_THREAD_ID:?Missing originating thread ID}
run_dir=$(mktemp -d /tmp/codex-demo.XXXXXXXX)
setsid --fork bash examples/linux-callback.sh "$thread_id" "$run_dir" auto \
  </dev/null >"$run_dir/launcher.log" 2>&1
printf '%s\n' "$run_dir"
```

Select `queue` instead of `auto` when the user will keep Codex running with a consumer available. Otherwise, `auto` tries direct resume and falls back once on an exact pre-execution writer conflict. Check the rejection format if the CLI changes.

Check `task.log` for startup and exit status, and `resume.log` for delivery. Direct resume should report the original thread and a completed turn; successful queue only confirms enqueueing. Keep the host running, use durable private logs for real jobs, and never resend ambiguous deliveries.
