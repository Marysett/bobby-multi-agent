# Team Protocols — MVP

## 1. Роли
- `orchestrator` — Bobi (main)
- `business-analyst`
- `frontend`
- `reviewer`
- `qa`

## 2. Базовый pipeline
1. `research` → `business-analyst`
2. `frontend_impl` → `frontend`
3. `review` → `reviewer`
4. `qa` → `qa`
5. `done` → `orchestrator`

## 3. Источник правды
Главный источник правды по задаче:
- `team/blackboard/tasks.active.json`
- `team/blackboard/tasks/*.md`

## 4. Правила MVP
- одна активная задача за раз
- шаги идут последовательно
- orchestrator создаёт и закрывает задачи
- агент пишет результат этапа в task card
- orchestrator двигает задачу дальше по pipeline
- orchestrator обновляет `team/runtime/agents-status.json` при каждом переходе между этапами
- после каждого изменения статусов orchestrator пересобирает Team Room data

## 4.1 Ритуал оркестратора

При каждом переходе задачи между ролями:
1. Обновить активного исполнителя через `scripts/set-active-agent.sh` или `handoff-task.py`
2. Убедиться, что статус команды синхронизирован
3. Только после этого вызывать следующего агента
4. После завершения этапа снова обновить статусы и пересобрать Team Room

## 4.2 Режим по умолчанию: autonomous pipeline

По умолчанию задача проходит весь pipeline **автоматически через orchestrator**.

Это значит:
- пользователь ставит задачу только один раз на старте
- orchestrator сам передаёт задачу analyst → frontend → reviewer → qa
- orchestrator не спрашивает пользователя между этапами, если нет блокера или неоднозначности
- пользователь получает либо блокирующий вопрос, либо финальный результат

### Orchestrator asks user only when:
- не хватает смысла или входных данных
- есть блокер
- нужен человеческий выбор
- есть спорная развилка, влияющая на результат

Во всех остальных случаях pipeline идёт сам.

Базовый шаблон:

```bash
python3 scripts/handoff-task.py --task-id TASK-000002 --note "Ищу референсы и собираю brief"
# вызвать analyst

python3 scripts/handoff-task.py --task-id TASK-000002 --note "Собираю landing page по brief"
# вызвать frontend

python3 scripts/handoff-task.py --task-id TASK-000002 --note "Проверяю решение и качество реализации"
# вызвать reviewer

python3 scripts/handoff-task.py --task-id TASK-000002 --note "Проверяю build и базовые сценарии"
# вызвать qa
```

Если нужно только выставить активного исполнителя без движения по pipeline, использовать `set-active-agent.sh`.

## 5. Формат task card
```markdown
# TASK-000001 — Title

## Goal

## Context

## Deliverable

## Pipeline
- research → business-analyst
- frontend_impl → frontend
- review → reviewer
- qa → qa
- done → orchestrator

## Work log
### [timestamp] orchestrator
Created task.
```

## 6. Mailbox
На первом этапе mailbox вторичен. Используем его только если появятся:
- блокировки
- баги
- вопросы между ролями
