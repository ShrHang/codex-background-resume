# Linux delivery example

The [example](../examples/linux-callback.sh) sleeps for five seconds and sends a demo message to a real thread. Run it only for an explicit callback test. For actual work, write a separate script that waits for the relevant event and sends a tailored prompt.

The example assumes Bash, util-linux setsid, an authenticated Codex CLI with exec resume and queue support, and a reliable CODEX_THREAD_ID. Check the installed CLI help before adapting it. Run the following from the skill directory in a shell with the originating thread ID.

```bash
set -eu
thread_id=${CODEX_THREAD_ID:?Missing originating thread ID}
run_dir=$(mktemp -d /tmp/codex-demo.XXXXXXXX)
setsid --fork bash examples/linux-callback.sh "$thread_id" "$run_dir" \
  </dev/null >"$run_dir/launcher.log" 2>&1
printf '%s\n' "$run_dir"
```

Check task.log for startup and launcher.log for launch errors. The host must stay running. Choose a durable private directory for longer jobs. Keep logs out of public commits. The worker records the task status separately and exits with the delivery command's status.

## Read resume.log

- Direct delivery uses exec resume with the captured ID. Check thread.started against that ID, then turn.completed and the final CLI status. The last two appear after the callback turn finishes.
- An idle desktop can still hold the write lock. The example matches one version-specific rejection exactly and skips fallback if it sees any JSON event. Check the error format after CLI changes. Never infer a conflict from an exit code alone.
- Plain queue hands the message to the existing writer. Record the message ID. If the desktop closes before consuming it, processing may wait until the thread reopens. Adding --resume requests another attempt to acquire the thread and can leave a writer attached.
- On a timeout, a disconnect, or ambiguous delivery, inspect the thread and logs before considering another delivery. A successful queue command confirms enqueueing only.
