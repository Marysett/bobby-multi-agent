#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_PATH = BASE / 'team' / 'blackboard' / 'tasks.active.json'

parser = argparse.ArgumentParser(description='Check current task phase and suggest next handoff')
parser.add_argument('--task-id', required=True)
args = parser.parse_args()

with TASKS_PATH.open('r', encoding='utf-8') as f:
    tasks = json.load(f)

task = next((t for t in tasks if t['id'] == args.task_id), None)
if not task:
    raise SystemExit(f'task not found: {args.task_id}')

pipeline = task.get('pipeline', [])
phase_idx = int(task.get('phaseIdx', 0))
current = pipeline[phase_idx] if phase_idx < len(pipeline) else ['done', 'orchestrator']
next_step = pipeline[phase_idx + 1] if phase_idx + 1 < len(pipeline) else None

print(json.dumps({
    'taskId': task['id'],
    'currentPhase': current[0],
    'currentRole': current[1],
    'nextPhase': next_step[0] if next_step else None,
    'nextRole': next_step[1] if next_step else None,
    'status': task.get('status'),
}, ensure_ascii=False))
