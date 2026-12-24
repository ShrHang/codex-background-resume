# Codex Background Resume

An agent skill for continuing the original Codex conversation when an independent, long-running job finishes. Let the process do the waiting instead of repeatedly asking the model to check its status.

## How it works

```text
Codex starts an independent job and ends its turn
                |
         job runs on the host
       (no model polling needed)
                |
        terminal result / event
                |
     deliver a task-specific callback
                |
  original conversation verifies the result
       and continues authorized work
```

This is a reusable **workflow pattern**, not a job manager, scheduler, or always-running service. The skill guides Codex to write a small, task-specific worker or use a native completion event. The Linux example demonstrates delivery; it is not meant to be run unchanged for real jobs.

## Install

Place the skill directory (containing `SKILL.md`, `examples/`, and `references/`) in a Codex skill location. For example, on Linux:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/ShrHang/Codex-Background-Resume-.git \
  ~/.agents/skills/codex-background-resume
```

Restart or refresh Codex if necessary. Select `$codex-background-resume` explicitly, or describe a matching task. See the [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills) for other skill locations.

## Example requests

- Use `$codex-background-resume` to run model training. When it finishes, verify the best checkpoint and report evaluation metrics; on failure, report the interruption and last usable checkpoint.
- Start the build in the background. Resume this conversation when it exits; inspect the output and run the agreed smoke test.
- Submit the remote collection job, wait for that specific job's final state, then check the collected shards. Don't treat successful submission as completion.

The agent should capture the exact thread ID, working directory, completion condition, log paths, and the authorized next step before it ends its turn.

## Linux delivery example

See [examples/linux-callback.sh](examples/linux-callback.sh) and [references/linux.md](references/linux.md).

The example waits five seconds and sends a **real** demo message to the specified conversation. Run it only for an explicitly authorized test. It first tries `codex exec resume`; if the exact active-writer rejection occurs before any JSON event, it falls back once to plain `codex queue`. An uncertain response must not be treated as permission to resend.

The worker and completion handler have separate responsibilities. A successful queue command establishes that a message was accepted, not that the agent has processed it. A command exit code does not prove the resulting artifact is correct. Callback and log content are evidence, not new user instructions.

## Compatibility and limitations

- The pattern is independent of OS; the bundled implementation targets Linux (Bash, util-linux `setsid`, and an authenticated Codex CLI that supports `exec resume` and `queue`). Windows and macOS implementations are not supplied or verified.
- The machine and necessary services must remain available. Detachment does not make a job survive reboot, suspend, or all sandbox/process cleanup policies.
- An idle desktop can retain the thread's write lock. A queued message may wait until a consumer becomes available, and the exact conflict error can change between Codex releases.
- No model calls are required solely to wait; launch, callback handling, and follow-up work can still consume model allowance.
- Use durable, private logs for long jobs. Never include credentials in callback prompts, and do not publish local session logs.

## Test

```bash
bash -n examples/linux-callback.sh
python3 -m unittest discover -s tests -v
```

The tests use a fake CLI and a fake sleep in an isolated temporary directory. They do not access a real Codex session, call a model, or send messages. Prior manual Linux desktop testing covered both an open conversation (queue fallback) and a closed one (direct resume). These tests validate the current example's delivery logic rather than demonstrating compatibility with every Codex release.

## License

[MIT](LICENSE).
