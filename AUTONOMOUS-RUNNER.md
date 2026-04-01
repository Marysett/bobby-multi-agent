# Autonomous Runner — Multi-agent MVP

Цель: сделать так, чтобы новая задача проходила pipeline analyst → frontend → reviewer → qa предсказуемо и без ручного переписывания prompt'ов.

## Что уже есть

- `scripts/set-active-agent.sh` — назначает активную роль и синхронизирует Team Room
- `scripts/handoff-task.py` — двигает задачу на следующий этап pipeline
- `scripts/update-agent-live.py` — пишет живой runtime update агента
- `scripts/refresh-agent-live.py` — генерирует стартовый live update из task card
- `scripts/generate-stage-prompt.py` — собирает стандартный prompt для subagent по роли и задаче
- `scripts/append-task-worklog.py` — добавляет готовую запись в task card
- `scripts/relay-runner.py` — минимальный relay bridge: отдаёт prompt для текущей роли и после stage-result сам делает worklog/live-update/handoff + готовит следующий prompt

## Целевой orchestration flow

Для каждой активной задачи Bobi делает так:

1. Смотрит текущий `phaseIdx` в `team/blackboard/tasks.active.json`
2. Определяет текущую роль из `pipeline[phaseIdx]`
3. Генерирует stage prompt:

```bash
python3 scripts/generate-stage-prompt.py --task-id TASK-000123 --role business-analyst
```

4. Запускает subagent с этим prompt'ом
5. Забирает результат в стандартизованном формате:
   - `WORKLOG`
   - `LIVE_UPDATE`
   - `STAGE_RESULT`
   - `VERDICT`
6. Если `VERDICT=READY_FOR_HANDOFF`:
   - дописывает `WORKLOG` в task card
   - пишет `LIVE_UPDATE` в runtime
   - делает `handoff-task.py --task-id ...`
   - повторяет цикл для следующей роли
7. Если `VERDICT=BLOCKED`:
   - пишет blocker в task card
   - пишет blocker в `agent-live.json`
   - останавливает pipeline и сообщает Марии

## Почему это лучше

- prompt для роли больше не сочиняется заново руками
- live update не захардкожен в UI
- worklog и runtime расходятся меньше
- pipeline остаётся последовательным и понятным
- у каждой роли есть свой жанр записи, как в удачных `TASK-000001` / `TASK-000002`

## Ролевой стандарт записей

Новые прогоны должны ориентироваться на формат лучших задач `TASK-000001` и `TASK-000002`:

- **business-analyst** → насыщенный brief (`Goal`, `Sources`, `Key findings`, `Recommended structure/checks`, `Risks`)
- **frontend** → implementation summary (`что собрано`, `Files`, `Check`)
- **reviewer** → review verdict (`Verdict`, `What is good`, `Issues`, `Priority fixes`, `Ready for QA`)
- **qa** → QA report (`Status`, `Checked`, `Bugs found`, `Severity`, `Ready to deliver`)

Это важно: Task Activity читается хорошо не только из-за UI, а потому что каждая роль добавляет новый смысл, а не повторяет предыдущую.

## Что остаётся на стороне Bobi

Так как subagent spawn — это tool-level возможность OpenClaw, сам запуск исполнителя остаётся на стороне Bobi, а не shell-скрипта.

Минимальный рабочий слой теперь такой:

```bash
python3 scripts/relay-runner.py prepare --task-id TASK-000007
# -> вернёт prompt для текущей роли

python3 scripts/relay-runner.py apply-result --task-id TASK-000007 --result-file /tmp/stage-result.md
# -> сам допишет WORKLOG, LIVE_UPDATE, двинет handoff и сразу вернёт prompt следующей роли
```

То есть runner сейчас **полуавтономный**:
- логика pipeline и служебные инструменты уже собраны
- роль исполняется subagent'ом
- handoff автоматизируется одним вызовом `relay-runner.py apply-result`
- следующий stage prompt выдаётся сразу после handoff
- но физический вызов следующего subagent всё ещё делает Bobi

## Следующий уровень

Когда будет нужен fully autonomous режим, Bobi должен просто выполнять этот цикл как стандартный протокол для любой новой задачи — без ручного изобретения этапов и форматов на лету.
