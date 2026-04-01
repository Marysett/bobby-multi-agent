#!/usr/bin/env sh
set -eu
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ "$#" -lt 4 ]; then
  echo "Usage: $0 <active-agent> <state> <task-id|none> <note>" >&2
  exit 1
fi

ACTIVE_AGENT=$1
ACTIVE_STATE=$2
TASK_ID=$3
shift 3
NOTE="$*"

TASK_ARG="$TASK_ID"
if [ "$TASK_ID" = "none" ]; then
  TASK_ARG=""
fi

python3 $SCRIPT_DIR/update-agent-status.py --agent main --state orchestrating --task-id "$TASK_ARG" --note "Coordinating ${TASK_ID:-task}"
python3 $SCRIPT_DIR/update-agent-status.py --agent business-analyst --state idle --task-id "" --note "Waiting for task"
python3 $SCRIPT_DIR/update-agent-status.py --agent frontend --state idle --task-id "" --note "Waiting for task"
python3 $SCRIPT_DIR/update-agent-status.py --agent reviewer --state idle --task-id "" --note "Waiting for task"
python3 $SCRIPT_DIR/update-agent-status.py --agent qa --state idle --task-id "" --note "Waiting for task"
python3 $SCRIPT_DIR/update-agent-status.py --agent "$ACTIVE_AGENT" --state "$ACTIVE_STATE" --task-id "$TASK_ARG" --note "$NOTE"
if [ -n "$TASK_ARG" ]; then
  python3 $SCRIPT_DIR/refresh-agent-live.py --agent "$ACTIVE_AGENT" --task-id "$TASK_ARG" --kind progress
fi
sh $SCRIPT_DIR/sync-team-room.sh
