#!/usr/bin/env python3
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
LIVE_PATH = BASE / 'team' / 'runtime' / 'agent-live.json'
STATUS_PATH = BASE / 'team' / 'runtime' / 'agents-status.json'

parser = argparse.ArgumentParser(description='Write a live runtime update for one agent')
parser.add_argument('--agent', required=True)
parser.add_argument('--task-id', default='')
parser.add_argument('--text', required=True)
parser.add_argument('--kind', default='progress', choices=['progress', 'finding', 'blocker', 'handoff'])
parser.add_argument('--status-note', default=None, help='Optional short note to mirror into agents-status.json')
args = parser.parse_args()

now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')

if LIVE_PATH.exists():
    live = json.loads(LIVE_PATH.read_text(encoding='utf-8'))
else:
    live = []

updated = False
for item in live:
    if item.get('id') == args.agent:
        item['taskId'] = args.task_id
        item['text'] = args.text
        item['kind'] = args.kind
        item['updatedAt'] = now
        updated = True
        break

if not updated:
    live.append({
        'id': args.agent,
        'taskId': args.task_id,
        'text': args.text,
        'kind': args.kind,
        'updatedAt': now,
    })

LIVE_PATH.parent.mkdir(parents=True, exist_ok=True)
LIVE_PATH.write_text(json.dumps(live, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

if args.status_note is not None and STATUS_PATH.exists():
    statuses = json.loads(STATUS_PATH.read_text(encoding='utf-8'))
    changed = False
    for item in statuses:
        if item.get('id') == args.agent:
            item['note'] = args.status_note
            changed = True
            break
    if changed:
        STATUS_PATH.write_text(json.dumps(statuses, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

print(json.dumps({
    'agent': args.agent,
    'taskId': args.task_id,
    'kind': args.kind,
    'updatedAt': now,
    'text': args.text,
}, ensure_ascii=False))
