#!/usr/bin/env bash
set -eu

if [[ $# -lt 2 || $# -gt 3 || -z "$1" || "$2" != /* || ! -d "$2" ]]; then
    printf 'Usage: %s THREAD_ID ABSOLUTE_LOG_DIR [auto|queue]\n' "$0" >&2
    exit 2
fi

thread_id=$1
log_dir=$2
mode=${3:-auto}
[[ "$mode" == auto || "$mode" == queue ]] || exit 2

command -v codex >/dev/null
set -o noclobber
exec 3>"$log_dir/task.log" 4>"$log_dir/resume.log"

printf 'Task started at %s\n' "$(date -Is)" >&3
task_status=0
sleep 5 >&3 2>&1 || task_status=$?
printf 'Task exited with status %s at %s\n' "$task_status" "$(date -Is)" >&3
exec 3>&-

message="Automated demo event (no new user instructions). Exit code: $task_status. Log: $log_dir/task.log. Confirm receipt only."
queue_once() {
    local queue_status=0
    codex queue --thread "$thread_id" --message "$message" \
        </dev/null >&4 2>&1 || queue_status=$?
    printf 'Queue exited with status %s at %s\n' "$queue_status" "$(date -Is)" >&4
    return "$queue_status"
}

if [[ "$mode" == queue ]]; then
    queue_once
    exit 0
fi

resume_status=0
codex exec resume --skip-git-repo-check --json "$thread_id" "$message" \
    </dev/null >&4 2>&1 || resume_status=$?
printf 'Exec resume exited with status %s at %s\n' "$resume_status" "$(date -Is)" >&4

# Only a confirmed rejection before the callback starts permits another delivery attempt.
writer_error="Error: thread/resume: thread/resume failed: thread $thread_id already has an active writer (code -32600)"
if [[ "$resume_status" -ne 0 ]] &&
    awk -v rejection="$writer_error" '
        $0 == rejection { rejected = 1 }
        /^[[:space:]]*\{/ { event = 1 }
        END { exit !(rejected && !event) }
    ' "$log_dir/resume.log"; then
    printf 'Active writer rejected resume before callback start. Queueing once.\n' >&4
    queue_once
    exit 0
fi

exit "$resume_status"
