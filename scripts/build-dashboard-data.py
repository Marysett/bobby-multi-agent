#!/usr/bin/env python3
import json
import re
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
BLACKBOARD = BASE / 'team' / 'blackboard'
RUNTIME = BASE / 'team' / 'runtime'
DASH_DATA = BASE / 'dashboard' / 'public' / 'data'

TASKS_ACTIVE = BLACKBOARD / 'tasks.active.json'
TASKS_DIR = BLACKBOARD / 'tasks'
MANIFEST = RUNTIME / 'agents-manifest.json'
STATUSES = RUNTIME / 'agents-status.json'
LIVE_UPDATES = RUNTIME / 'agent-live.json'
TASK_RUNS_DIRS = [
    RUNTIME / 'task-runs',
    BASE / 'tmp' / 'task-runs',
    BASE / 'task-runs',
]
TMP_STAGE_RESULTS_GLOB = 'tmp-task-*-result.md'

DASH_DATA.mkdir(parents=True, exist_ok=True)

with TASKS_ACTIVE.open('r', encoding='utf-8') as f:
    tasks = json.load(f)

with MANIFEST.open('r', encoding='utf-8') as f:
    manifest = json.load(f)

with STATUSES.open('r', encoding='utf-8') as f:
    statuses = json.load(f)

if LIVE_UPDATES.exists():
    with LIVE_UPDATES.open('r', encoding='utf-8') as f:
        live_updates = json.load(f)
else:
    live_updates = []

worklog_re = re.compile(r'^### \[(?P<ts>[^\]]+)\] (?P<agent>[\w-]+)\s*$')
tmp_stage_result_re = re.compile(r'^tmp-task-(?P<task_num>\d+)-(?P<stage>[\w-]+)-result\.md$')
section_re = re.compile(r'^##\s+(.+?)\s*$', re.M)
activity = []
task_details = []


def parse_ts(value):
    if not value:
        return datetime.min
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return datetime.min


def clean_message(text, fallback='Updated task card'):
    message = ' '.join(x.strip() for x in text.splitlines() if x.strip())
    message = re.sub(r'\*\*([^*]+)\*\*', r'\1', message)
    message = re.sub(r'`([^`]+)`', r'\1', message)
    message = re.sub(r'\s+', ' ', message).strip()
    return (message or fallback)[:280]


def append_event(events, seen, *, ts, agent, task_id, message, event_type, extra=None):
    if not ts or not agent or not task_id:
        return
    payload = {
        'ts': ts,
        'agent': agent,
        'taskId': task_id,
        'message': clean_message(message),
        'type': event_type,
    }
    if extra:
        payload.update(extra)
    key = (payload['ts'], payload['agent'], payload['taskId'], payload['type'], payload['message'])
    if key in seen:
        return
    seen.add(key)
    events.append(payload)


def parse_sections(text):
    matches = list(section_re.finditer(text))
    sections = {}
    for i, match in enumerate(matches):
        name = match.group(1).strip().lower()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def load_task_runs(task_id):
    runs = []
    for runs_dir in TASK_RUNS_DIRS:
        if not runs_dir.exists():
            continue
        for path in sorted(runs_dir.rglob(f'*{task_id}*.json*')):
            try:
                if path.suffix == '.jsonl':
                    for line in path.read_text(encoding='utf-8').splitlines():
                        line = line.strip()
                        if not line:
                            continue
                        obj = json.loads(line)
                        if isinstance(obj, dict):
                            runs.append(obj)
                else:
                    obj = json.loads(path.read_text(encoding='utf-8'))
                    if isinstance(obj, list):
                        runs.extend(x for x in obj if isinstance(x, dict))
                    elif isinstance(obj, dict):
                        runs.append(obj)
            except Exception:
                continue
    return runs


for task in tasks:
    md_path = BLACKBOARD / task['mdPath']
    content = md_path.read_text(encoding='utf-8') if md_path.exists() else ''
    lines = content.splitlines()
    events = []
    seen = set()
    current = None
    current_lines = []
    for line in lines:
        m = worklog_re.match(line)
        if m:
            if current:
                append_event(
                    events,
                    seen,
                    ts=current['ts'],
                    agent=current['agent'],
                    task_id=task['id'],
                    message='\n'.join(current_lines),
                    event_type='worklog',
                )
            current = m.groupdict()
            current_lines = []
        elif current is not None:
            current_lines.append(line)
    if current:
        append_event(
            events,
            seen,
            ts=current['ts'],
            agent=current['agent'],
            task_id=task['id'],
            message='\n'.join(current_lines),
            event_type='worklog',
        )

    for item in live_updates:
        if item.get('taskId') != task['id']:
            continue
        kind = item.get('kind') or 'progress'
        append_event(
            events,
            seen,
            ts=item.get('updatedAt'),
            agent=item.get('id'),
            task_id=task['id'],
            message=item.get('text') or kind,
            event_type=kind,
        )

    for path in sorted(BASE.glob(TMP_STAGE_RESULTS_GLOB)):
        match = tmp_stage_result_re.match(path.name)
        if not match:
            continue
        if f"TASK-{int(match.group('task_num')):06d}" != task['id']:
            continue
        sections = parse_sections(path.read_text(encoding='utf-8'))
        worklog = sections.get('worklog')
        if not worklog:
            continue
        stage = match.group('stage')
        agent = {
            'research': 'business-analyst',
            'frontend': 'frontend',
            'review': 'reviewer',
            'qa': 'qa',
        }.get(stage, stage)
        ts = None
        existing = [e for e in events if e['agent'] == agent]
        if existing:
            ts = sorted(existing, key=lambda x: parse_ts(x['ts']))[-1]['ts']
        append_event(
            events,
            seen,
            ts=ts or task.get('updatedAt') or task.get('createdAt'),
            agent=agent,
            task_id=task['id'],
            message=worklog,
            event_type='task-run',
            extra={'stage': stage, 'sourcePath': str(path)},
        )

    for run in load_task_runs(task['id']):
        ts = run.get('updatedAt') or run.get('finishedAt') or run.get('startedAt') or run.get('ts')
        agent = run.get('agent') or run.get('agentId') or run.get('role')
        message = (
            run.get('stageResult')
            or run.get('summary')
            or run.get('message')
            or run.get('liveUpdate')
            or run.get('worklog')
        )
        if not (ts and agent and message):
            continue
        append_event(
            events,
            seen,
            ts=ts,
            agent=agent,
            task_id=task['id'],
            message=message,
            event_type='task-run',
        )

    events.sort(key=lambda x: parse_ts(x['ts']))
    activity.extend(events)
    task_details.append({
        **task,
        'taskCardPath': str(md_path),
        'events': events,
    })

activity.sort(key=lambda x: parse_ts(x['ts']), reverse=True)

(DASH_DATA / 'agents-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
(DASH_DATA / 'agents-status.json').write_text(json.dumps(statuses, ensure_ascii=False, indent=2), encoding='utf-8')
(DASH_DATA / 'agent-live.json').write_text(json.dumps(live_updates, ensure_ascii=False, indent=2), encoding='utf-8')
(DASH_DATA / 'tasks.active.json').write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding='utf-8')
(DASH_DATA / 'tasks.detailed.json').write_text(json.dumps(task_details, ensure_ascii=False, indent=2), encoding='utf-8')
(DASH_DATA / 'activity-feed.json').write_text(json.dumps(activity, ensure_ascii=False, indent=2), encoding='utf-8')

print('dashboard data rebuilt')
print(f'tasks={len(tasks)} activity={len(activity)}')
