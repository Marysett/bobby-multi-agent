#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_PATH = BASE / 'team' / 'blackboard' / 'tasks.active.json'
TASKS_DIR = BASE / 'team' / 'blackboard' / 'tasks'
STATUS_PATH = BASE / 'team' / 'runtime' / 'agents-status.json'
UPDATE_LIVE = BASE / 'scripts' / 'update-agent-live.py'

ROLE_LABELS = {
    'business-analyst': 'Scout',
    'frontend': 'Builder',
    'reviewer': 'Guardian',
    'qa': 'Probe',
    'main': 'Bobi',
    'orchestrator': 'Bobi',
}


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return default


def parse_sections(text: str):
    sections = {}
    current = None
    lines = []
    for line in text.splitlines():
        m = re.match(r'^##\s+(.+?)\s*$', line.strip())
        if m:
            if current:
                sections[current] = '\n'.join(lines).strip()
            current = m.group(1).strip().lower()
            lines = []
        elif current:
            lines.append(line)
    if current:
        sections[current] = '\n'.join(lines).strip()
    return sections


def first_meaningful_line(block: str):
    if not block:
        return ''
    for raw in block.splitlines():
        line = raw.strip().lstrip('-').strip()
        if not line or line.startswith('###'):
            continue
        return re.sub(r'\s+', ' ', line)
    return ''


def latest_worklog_for_role(text: str, role: str):
    pattern = re.compile(r'^### \[(?P<ts>[^\]]+)\] (?P<agent>[\w-]+)\s*$')
    current_agent = None
    buf = []
    latest = ''
    for line in text.splitlines():
        m = pattern.match(line)
        if m:
            if current_agent == role and buf:
                latest = ' '.join(x.strip() for x in buf if x.strip())
            current_agent = m.group('agent')
            buf = []
        elif current_agent:
            buf.append(line)
    if current_agent == role and buf:
        latest = ' '.join(x.strip() for x in buf if x.strip())
    latest = re.sub(r'\*\*([^*]+)\*\*', r'\1', latest)
    latest = re.sub(r'\s+', ' ', latest).strip()
    return latest


def build_live_text(role: str, task: dict, md_text: str):
    sections = parse_sections(md_text)
    title = re.sub(r'^#\s*[^—-]+[—-]\s*', '', md_text.splitlines()[0]).strip() if md_text.splitlines() else task['title']
    goal = first_meaningful_line(sections.get('goal', ''))
    context = first_meaningful_line(sections.get('context', ''))
    deliverable = first_meaningful_line(sections.get('deliverable', ''))
    latest = latest_worklog_for_role(md_text, role)

    subject = goal or context or title or task['title']
    subject = subject.rstrip('.')
    subject_short = subject[:120].rstrip(' ,;:.')

    if role == 'business-analyst':
        if latest:
            return f'Сейчас разбираю задачу «{title}». {subject_short}.'
        return f'Сейчас читаю задачу «{title}» и собираю brief: нужно понять, {subject_short.lower()}.'
    if role == 'frontend':
        target = deliverable or subject_short
        return f'Сейчас собираю реализацию для «{title}». Хочу аккуратно превратить brief в рабочий интерфейс: {target.lower()}.'
    if role == 'reviewer':
        target = deliverable or subject_short
        return f'Сейчас проверяю результат по задаче «{title}». Смотрю, насколько решение соответствует brief и готово ли {target.lower()}.'
    if role == 'qa':
        target = deliverable or subject_short
        return f'Сейчас прогоняю smoke-check по задаче «{title}». Проверяю build, базовые сценарии и не ломается ли {target.lower()}.'
    if role in {'main', 'orchestrator'}:
        return f'Сейчас координирую задачу «{title}» и слежу, чтобы handoff между ролями прошёл без потерь.'
    return f'Сейчас работаю над задачей «{title}».'


def main():
    parser = argparse.ArgumentParser(description='Refresh live text for the currently active agent from task context')
    parser.add_argument('--agent', required=True)
    parser.add_argument('--task-id', required=True)
    parser.add_argument('--kind', default='progress')
    args = parser.parse_args()

    tasks = load_json(TASKS_PATH, [])
    task = next((t for t in tasks if t.get('id') == args.task_id), None)
    if not task:
        raise SystemExit(f'task not found: {args.task_id}')

    md_path = BASE / 'team' / 'blackboard' / task['mdPath']
    md_text = md_path.read_text(encoding='utf-8') if md_path.exists() else ''
    text = build_live_text(args.agent, task, md_text)

    subprocess.run([
        'python3', str(UPDATE_LIVE),
        '--agent', args.agent,
        '--task-id', args.task_id,
        '--kind', args.kind,
        '--text', text,
    ], check=True)

    print(json.dumps({'agent': args.agent, 'taskId': args.task_id, 'text': text}, ensure_ascii=False))


if __name__ == '__main__':
    main()
