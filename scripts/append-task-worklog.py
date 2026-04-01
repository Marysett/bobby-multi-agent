#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_DIR = BASE / 'team' / 'blackboard' / 'tasks'

parser = argparse.ArgumentParser(description='Append one worklog entry to a task card')
parser.add_argument('--task-card', required=True, help='Relative task card path, e.g. tasks/TASK-000003__foo.md')
parser.add_argument('--agent', required=True)
parser.add_argument('--text', required=True)
parser.add_argument('--ts', default=None)
args = parser.parse_args()

path = BASE / 'team' / 'blackboard' / args.task_card
if not path.exists():
    raise SystemExit(f'task card not found: {path}')

ts = args.ts or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
entry = f"\n\n### [{ts}] {args.agent}\n{args.text.strip()}\n"
with path.open('a', encoding='utf-8') as f:
    f.write(entry)
print(path)
