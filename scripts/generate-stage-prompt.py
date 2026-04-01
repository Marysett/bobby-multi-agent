#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_PATH = BASE / 'team' / 'blackboard' / 'tasks.active.json'

ROLE_TITLES = {
    'business-analyst': 'business-analyst',
    'frontend': 'frontend',
    'reviewer': 'reviewer',
    'qa': 'qa',
}

ROLE_GOALS = {
    'business-analyst': 'выполнить этап research и подготовить handoff для следующей роли',
    'frontend': 'выполнить этап frontend_impl и зафиксировать наблюдаемый результат без лишних изменений, если они не нужны',
    'reviewer': 'выполнить этап review и дать короткий verdict о готовности к QA',
    'qa': 'выполнить этап qa и дать финальный smoke verdict: pass или blocker',
}

ROLE_OUTPUT_GUIDE = {
    'business-analyst': '''Пиши как в TASK-000001 / TASK-000002: информативный analyst brief, а не сухой smoke-log.
Структура worklog предпочтительно такая:
- 1 строка-вступление (например: Research completed.)
- **Goal**
- **Sources**
- **Key findings**
- **Recommended structure** или **Recommended checks**
- **Risks**

Сделай запись насыщенной и полезной для следующей роли. Не повторяй одно и то же несколько раз.''',
    'frontend': '''Пиши как в TASK-000001 / TASK-000002: короткий, но предметный implementation summary.
Структура worklog предпочтительно такая:
- 1 абзац, что именно собрано/проверено
- **Files**
- **Check**

Текст должен описывать конкретный вклад frontend-роли, а не пересказывать analyst/reviewer.''',
    'reviewer': '''Пиши как в TASK-000001 / TASK-000002: review verdict в жанре нормального ревью.
Структура worklog предпочтительно такая:
- **Verdict**: approve / changes requested
- **What is good**
- **Issues**
- **Priority fixes**
- **Ready for QA**: yes/no

Важно: reviewer должен добавлять новый смысл, а не дублировать frontend.''',
    'qa': '''Пиши как в TASK-000001 / TASK-000002: QA report в жанре checked/bugs/severity.
Структура worklog предпочтительно такая:
- **Status**: pass / fail
- **Checked**
- **Bugs found**
- **Severity**
- **Ready to deliver**: yes/no

Важно: QA должен писать как финальный проверяющий, а не как reviewer-2.''',
}

SECTION_PATTERNS = {
    'goal': re.compile(r'^##\s+Goal\s*$', re.I | re.M),
    'context': re.compile(r'^##\s+Context\s*$', re.I | re.M),
    'deliverable': re.compile(r'^##\s+Deliverable\s*$', re.I | re.M),
    'pipeline': re.compile(r'^##\s+Pipeline\s*$', re.I | re.M),
    'working_rules': re.compile(r'^##\s+Working rules\s*$', re.I | re.M),
    'work_log': re.compile(r'^##\s+Work log\s*$', re.I | re.M),
}


def load_tasks():
    return json.loads(TASKS_PATH.read_text(encoding='utf-8'))


def find_task(task_id: str):
    tasks = load_tasks()
    task = next((t for t in tasks if t.get('id') == task_id), None)
    if not task:
        raise SystemExit(f'task not found: {task_id}')
    return task


def read_task_card(task: dict) -> str:
    path = BASE / 'team' / 'blackboard' / task['mdPath']
    if not path.exists():
        raise SystemExit(f'task card not found: {path}')
    return path.read_text(encoding='utf-8')


def extract_section(text: str, heading: str) -> str:
    lines = text.splitlines()
    current = None
    buf = []
    for line in lines:
        m = re.match(r'^##\s+(.+?)\s*$', line)
        if m:
            if current == heading:
                break
            current = m.group(1).strip().lower().replace(' ', '_')
            buf = []
            continue
        if current == heading:
            buf.append(line)
    return '\n'.join(buf).strip()


def compact(text: str, limit: int = 1200) -> str:
    text = re.sub(r'\n{3,}', '\n\n', text.strip())
    return text[:limit].rstrip()


def latest_prior_worklog(card: str, role: str) -> str:
    pattern = re.compile(r'^### \[(?P<ts>[^\]]+)\] (?P<agent>[\w-]+)\s*$', re.M)
    matches = list(pattern.finditer(card))
    chunks = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(card)
        chunks.append((m.group('agent'), card[start:end].strip()))
    role_chunks = [body for agent, body in chunks if agent == role and body.strip()]
    if not role_chunks:
        return ''
    body = role_chunks[-1]
    body = re.sub(r'\*\*([^*]+)\*\*', r'\1', body)
    body = re.sub(r'\s+', ' ', body).strip()
    return body[:400]


def main():
    parser = argparse.ArgumentParser(description='Generate a standard stage prompt for a multi-agent role')
    parser.add_argument('--task-id', required=True)
    parser.add_argument('--role', required=True, choices=sorted(ROLE_TITLES.keys()))
    args = parser.parse_args()

    task = find_task(args.task_id)
    card = read_task_card(task)
    goal = compact(extract_section(card, 'goal'), 500)
    context = compact(extract_section(card, 'context'), 700)
    deliverable = compact(extract_section(card, 'deliverable'), 500)
    rules = compact(extract_section(card, 'working_rules'), 500)
    worklog = compact(extract_section(card, 'work_log'), 1400)
    latest_same_role = latest_prior_worklog(card, args.role)

    prompt = f'''Ты исполняешь роль {ROLE_TITLES[args.role]} в проекте {BASE} для задачи {args.task_id}.

Нужно {ROLE_GOALS[args.role]}.

Контекст задачи:
- Title: {task['title']}
- Goal:
{goal or '-'}

- Context:
{context or '-'}

- Deliverable:
{deliverable or '-'}

- Working rules:
{rules or '-'}

Текущий pipeline:
- phaseIdx={task.get('phaseIdx')}
- status={task.get('status')}
- pipeline={json.dumps(task.get('pipeline', []), ensure_ascii=False)}

Последний релевантный worklog по задаче:
{worklog or '-'}

Последняя запись этой же роли:
{latest_same_role or '-'}

Стиль записи для этой роли:
{ROLE_OUTPUT_GUIDE[args.role]}

Сделай:
1) Прочитай task card и текущие runtime/dashboard данные проекта.
2) Выполни свой этап по задаче максимально прикладно.
3) Дай worklog entry в хорошем содержательном формате как в TASK-000001 / TASK-000002, а не сухой smoke-summary.
4) Дай короткий live update для Team Room от первого лица.
5) Дай короткий итог этапа для handoff следующей роли.
6) Заверши явным verdict: READY_FOR_HANDOFF или BLOCKED.

Формат ответа:
## WORKLOG
...

## LIVE_UPDATE
...

## STAGE_RESULT
...

## VERDICT
READY_FOR_HANDOFF или BLOCKED
'''
    print(prompt)


if __name__ == '__main__':
    main()
