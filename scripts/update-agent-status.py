#!/usr/bin/env python3
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

STATUS_PATH = Path(__file__).resolve().parent.parent / 'team' / 'runtime' / 'agents-status.json'

parser = argparse.ArgumentParser(description='Update agent runtime status for Team Room')
parser.add_argument('--agent', required=True)
parser.add_argument('--state', required=True)
parser.add_argument('--task-id', default=None)
parser.add_argument('--note', default='')
args = parser.parse_args()

if STATUS_PATH.exists():
    data = json.loads(STATUS_PATH.read_text(encoding='utf-8'))
else:
    data = []

now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
updated = False
for item in data:
    if item.get('id') == args.agent:
        changed = (
            item.get('state') != args.state or
            item.get('taskId') != args.task_id or
            item.get('note') != args.note
        )
        item['state'] = args.state
        item['taskId'] = args.task_id
        item['note'] = args.note
        if changed or not item.get('updatedAt'):
            item['updatedAt'] = now
        updated = True
        break

if not updated:
    data.append({
        'id': args.agent,
        'state': args.state,
        'taskId': args.task_id,
        'updatedAt': now,
        'note': args.note,
    })

STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
STATUS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'updated {args.agent} -> {args.state}')
