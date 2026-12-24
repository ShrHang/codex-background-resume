# Codex Background Resume Skill

[English](README.md) | [简体中文](README-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Codex currently lacks a general-purpose way to **run an independent task in the background and automatically wake the original conversation when it finishes**. Keeping an agent informed of the task's progress can otherwise require polling.

Based on the Codex CLI, this skill teaches Codex how to **resume the original conversation after the current turn has ended and the task has completed**, avoiding model polling.
> It can also be used with the **ChatGPT desktop app**, which typically includes the Codex CLI.

It is intended for **independent, long-running tasks** such as model training, remote data collection, builds, and tests.

## How it works

```text
Codex starts an independent task and ends its turn
                       |
            Task runs in the background
              (no model polling needed)
                       |
             Task completion / event
                       |
           Deliver a task-specific callback
                       |
      Original conversation verifies the result
                and continues work
```

This is a reusable and adaptable **workflow pattern**, or simply an idea, rather than a standalone program.

The skill guides Codex to write a small script or program tailored to the current task, or to use a native completion event.

The [`examples/`](examples/) directory demonstrates the underlying principle and one way to implement it.

## Installation

Clone this repository or download its source into a Codex skill directory. The repository itself is a complete skill.

Make sure the `codex-background-resume/` directory directly contains `SKILL.md`, `examples/`, and `references/`. For skill locations and discovery, see the [official Codex skill documentation](https://learn.chatgpt.com/docs/build-skills).

## Example prompts

```md
Use `$codex-background-resume` to start model training. When it finishes, verify the best checkpoint and report evaluation metrics. If it fails, report where training stopped and the last usable checkpoint.
```

```md
Use `$codex-background-resume` to start a build in the background. Resume this conversation when the build completes, inspect the output, and run the agreed smoke test.
```

```md
Submit a remote collection job, use `$codex-background-resume` to wait for its final status, and then check the collected shards.
```

Before ending the current turn, the agent should capture the **thread ID, working directory, task ID, completion condition, log and artifact paths, and the authorized next steps**.

## Resuming a conversation

When a background task finishes, the script sends a callback message to the original conversation, including details such as the task outcome, log locations, and the next steps. The agent designs the callback for the task at hand; there is no fixed prompt.

The skill offers two approaches to resuming a conversation:

- **Queue directly (`queue`)**: If the user intends to keep Codex running and the original conversation can consume queued messages, deliver the callback with `codex queue`.
- **Resume automatically (`auto`)**: If Codex may be closed or its state is unknown, try `codex exec resume` first. Only if it is explicitly rejected due to a session write lock before the callback starts should the script fall back once to `codex queue`.

The latter can start a Codex process and resume the original conversation even when Codex is not running. The process exits normally when the turn ends, so it does not hold the session's write lock indefinitely.

## Compatibility

The workflow is independent of the operating system. The main platform-specific difference is how the background process is launched.

| Platform | Example | Implementation notes |
| --- | --- | --- |
| Linux | [linux-callback.sh](examples/linux-callback.sh) | [linux.md](references/linux.md) |
| Windows | [windows-callback.ps1](examples/windows-callback.ps1) | [windows.md](references/windows.md) |

These examples only simulate a task that ends after a five-second delay and demonstrate how to send a callback to the original conversation. They send a real message to the specified conversation, so run them only when intentionally testing the callback. For real tasks, the agent should write its own script suited to the environment rather than modify the skill's examples.

The same idea can be adapted to other platforms. Compatibility depends on the Codex CLI and the available background process management mechanisms.

## Limitations

- Background processes are not guaranteed to survive **system sleep, shutdown, reboot, or process cleanup**. This depends on the platform and how the agent implements the background process.
- Model usage incurred during task setup, callback handling, and subsequent reasoning still counts toward the usage allowance.
