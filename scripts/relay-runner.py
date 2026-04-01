#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import List

BASE = Path(__file__).resolve().parent.parent
TASKS_PATH = BASE / 'team' / 'blackboard' / 'tasks.active.json'
GENERATE_PROMPT = BASE / 'scripts' / 'generate-stage-prompt.py'
APPEND_WORKLOG = BASE / 'scripts' / 'append-task-worklog.py'
UPDATE_LIVE = BASE / 'scripts' / 'update-agent-live.py'
HANDOFF = BASE / 'scripts' / 'handoff-task.py'
CHECK = BASE / 'scripts' / 'check-task-completion.py'

ROLE_TO_AGENT = {
    'business-analyst': 'business-analyst',
    'frontend': 'frontend',
    'reviewer': 'reviewer',
    'qa': 'qa',
    'orchestrator': 'main',
}


def load_tasks():
    return json.loads(TASKS_PATH.read_text(encoding='utf-8'))


def find_task(task_id: str):
    tasks = load_tasks()
    task = next((t for t in tasks if t.get('id') == task_id), None)
    if not task:
        raise SystemExit(f'task not found: {task_id}')
    return task


def current_step(task: dict):
    pipeline = task.get('pipeline', [])
    phase_idx = int(task.get('phaseIdx', 0))
    if phase_idx >= len(pipeline):
        return ('done', 'orchestrator')
    return pipeline[phase_idx]


def run_json(cmd: List[str]):
    out = subprocess.check_output(cmd, text=True)
    text = out.strip()
    if not text:
        raise SystemExit(f'empty JSON output from command: {cmd}')
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])\s*$', text)
        if not match:
            raise
        return json.loads(match.group(1))


def run_text(cmd: List[str]):
    return subprocess.check_output(cmd, text=True)


def parse_sections(text: str):
    pattern = re.compile(r'^##\s+(.+?)\s*$', re.M)
    matches = list(pattern.finditer(text))
    sections = {}
    for i, m in enumerate(matches):
        name = m.group(1).strip().lower()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def verdict_ok(value: str):
    return value.strip().upper() == 'READY_FOR_HANDOFF'


def prepare(task_id: str):
    task = find_task(task_id)
    phase, role = current_step(task)
    prompt = run_text(['python3', str(GENERATE_PROMPT), '--task-id', task_id, '--role', role])
    return {
        'taskId': task_id,
        'phaseIdx': task.get('phaseIdx'),
        'currentPhase': phase,
        'currentRole': role,
        'prompt': prompt,
    }


def apply_result(task_id: str, result_text: str):
    task = find_task(task_id)
    phase, role = current_step(task)
    agent = ROLE_TO_AGENT.get(role, role)
    sections = parse_sections(result_text)

    worklog = sections.get('worklog', '').strip()
    live_update = sections.get('live_update', '').strip()
    stage_result = sections.get('stage_result', '').strip()
    verdict = sections.get('verdict', '').strip()

    if not worklog or not live_update or not stage_result or not verdict:
        raise SystemExit('result must include ## WORKLOG, ## LIVE_UPDATE, ## STAGE_RESULT, ## VERDICT')

    subprocess.run([
        'python3', str(APPEND_WORKLOG),
        '--task-card', task['mdPath'],
        '--agent', agent,
        '--text', worklog,
    ], check=True)

    kind = 'handoff' if verdict_ok(verdict) else 'blocker'
    subprocess.run([
        'python3', str(UPDATE_LIVE),
        '--agent', agent,
        '--task-id', task_id,
        '--kind', kind,
        '--text', live_update,
        '--status-note', stage_result[:140],
    ], check=True)

    payload = {
        'taskId': task_id,
        'currentPhase': phase,
        'currentRole': role,
        'verdict': verdict,
        'stageResult': stage_result,
    }

    if verdict_ok(verdict):
        handoff = run_json(['python3', str(HANDOFF), '--task-id', task_id, '--note', stage_result[:140]])
        payload['handoff'] = handoff
        follow = run_json(['python3', str(CHECK), '--task-id', task_id])
        payload['after'] = follow
        if follow.get('status') != 'done' and follow.get('currentRole') != 'orchestrator':
            payload['nextPrompt'] = run_text([
                'python3', str(GENERATE_PROMPT),
                '--task-id', task_id,
                '--role', follow['currentRole'],
            ])
    return payload


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Minimal relay runner for MVP tasks')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_prepare = sub.add_parser('prepare', help='Emit the current stage prompt for a task')
    p_prepare.add_argument('--task-id', required=True)

    p_apply = sub.add_parser('apply-result', help='Apply one stage result and auto-handoff to the next stage')
    p_apply.add_argument('--task-id', required=True)
    group = p_apply.add_mutually_exclusive_group(required=True)
    group.add_argument('--result-file')
    group.add_argument('--result-text')

    args = parser.parse_args()

    if args.cmd == 'prepare':
        print(json.dumps(prepare(args.task_id), ensure_ascii=False, indent=2))
    elif args.cmd == 'apply-result':
        result_text = args.result_text if args.result_text is not None else Path(args.result_file).read_text(encoding='utf-8')
        print(json.dumps(apply_result(args.task_id, result_text), ensure_ascii=False, indent=2))
