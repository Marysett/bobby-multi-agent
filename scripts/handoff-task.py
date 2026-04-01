#!/usr/bin/env python3
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_PATH = BASE / 'team' / 'blackboard' / 'tasks.active.json'
SET_ACTIVE = BASE / 'scripts' / 'set-active-agent.sh'
SYNC = BASE / 'scripts' / 'sync-team-room.sh'

STATE_MAP = {
    'business-analyst': ('researching', 'Ищу референсы и собираю brief'),
    'frontend': ('building', 'Собираю интерфейс по brief'),
    'reviewer': ('reviewing', 'Проверяю решение и качество реализации'),
    'qa': ('testing', 'Проверяю build и базовые сценарии'),
    'orchestrator': ('idle', 'Orchestrating team'),
}

parser = argparse.ArgumentParser(description='Advance multi-agent task to next pipeline step and sync Team Room')
parser.add_argument('--task-id', required=True)
parser.add_argument('--note', default='')
parser.add_argument('--done', action='store_true', help='Mark task done when moved to orchestrator/done')
args = parser.parse_args()

with TASKS_PATH.open('r', encoding='utf-8') as f:
    tasks = json.load(f)

task = next((t for t in tasks if t['id'] == args.task_id), None)
if not task:
    raise SystemExit(f'task not found: {args.task_id}')

pipeline = task.get('pipeline', [])
phase_idx = int(task.get('phaseIdx', 0))
if phase_idx >= len(pipeline) - 1:
    raise SystemExit('task is already at final pipeline step')

phase_idx += 1
task['phaseIdx'] = phase_idx
next_phase, next_role = pipeline[phase_idx]
now = datetime.now(timezone.utc).astimezone().isoformat()
task['updatedAt'] = now

final_step = next_phase == 'done' or next_role == 'orchestrator' or args.done
if final_step:
    task['status'] = 'done'
else:
    task['status'] = 'active'

with TASKS_PATH.open('w', encoding='utf-8') as f:
    json.dump(tasks, f, ensure_ascii=False, indent=2)

state, default_note = STATE_MAP.get(next_role, ('idle', 'Waiting for task'))
note = args.note or default_note

import subprocess
if final_step:
    subprocess.run(['python3', str(BASE / 'scripts' / 'update-agent-status.py'), '--agent', 'main', '--state', 'idle', '--task-id', '', '--note', 'Orchestrating team'], check=True)
    subprocess.run(['python3', str(BASE / 'scripts' / 'update-agent-status.py'), '--agent', 'business-analyst', '--state', 'idle', '--task-id', '', '--note', 'Waiting for task'], check=True)
    subprocess.run(['python3', str(BASE / 'scripts' / 'update-agent-status.py'), '--agent', 'frontend', '--state', 'idle', '--task-id', '', '--note', 'Waiting for task'], check=True)
    subprocess.run(['python3', str(BASE / 'scripts' / 'update-agent-status.py'), '--agent', 'reviewer', '--state', 'idle', '--task-id', '', '--note', 'Waiting for task'], check=True)
    subprocess.run(['python3', str(BASE / 'scripts' / 'update-agent-status.py'), '--agent', 'qa', '--state', 'done', '--task-id', args.task_id, '--note', 'QA passed'], check=True)
else:
    subprocess.run(['sh', str(SET_ACTIVE), next_role if next_role != 'orchestrator' else 'main', state, args.task_id, note], check=True)
subprocess.run(['sh', str(SYNC)], check=True)

print(json.dumps({
    'taskId': args.task_id,
    'phaseIdx': phase_idx,
    'nextPhase': next_phase,
    'nextRole': next_role,
    'status': task['status'],
    'note': note,
    'finalStep': final_step,
}, ensure_ascii=False))
