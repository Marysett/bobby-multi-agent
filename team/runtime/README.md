# Team Runtime

Эти файлы питают Team Room dashboard.

## Файлы
- `agents-manifest.json` — состав команды
- `agents-status.json` — текущие статусы агентов
- `agent-live.json` — живые runtime-апдейты: что агент делает прямо сейчас

## Как обновлять

### Обновить одного агента
```bash
python3 scripts/update-agent-status.py --agent frontend --state building --task-id TASK-000002 --note "Building landing page"
```

### Записать live-апдейт агента
```bash
python3 scripts/update-agent-live.py --agent frontend --task-id TASK-000002 --kind progress --text "Собираю hero и CTA, потом проверю адаптив."
```

### Пересобрать live-апдейт из реальной task card
```bash
python3 scripts/refresh-agent-live.py --agent frontend --task-id TASK-000002
```

### Переключить активного исполнителя команды
```bash
sh scripts/set-active-agent.sh frontend building TASK-000002 "Building landing page"
```

### Автоматический handoff на следующий этап
```bash
python3 scripts/handoff-task.py --task-id TASK-000002 --note "Собираю landing page по brief"
```

### Пересобрать данные dashboard
```bash
sh scripts/sync-team-room.sh
```

## Стандартный flow

Для реальной задачи orchestrator работает так:
1. вызывает завершившего этап агента
2. получает completion
3. запускает `handoff-task.py` для перехода к следующей роли
4. вызывает следующего агента
5. Team Room обновляется через пересборку data

## Стиль stage outputs

Новые задачи должны писать worklog в стиле лучших прогонов `TASK-000001` и `TASK-000002`, а не в виде сухих повторяющихся smoke-summary:

- analyst → полноценный brief
- frontend → конкретный implementation summary
- reviewer → нормальный review verdict
- qa → структурированный QA report

Это уже учтено в `scripts/generate-stage-prompt.py`.

## Важно

По умолчанию этот flow **автономный**:
- без подтверждения пользователя между этапами
- без ручного вопроса "передать дальше?"
- пользователь нужен только при блокере, неоднозначности или финальном результате
- переход `qa -> done` тоже закрывается через `handoff-task.py` автоматически

Dashboard сам перечитывает JSON каждые ~5 секунд.
