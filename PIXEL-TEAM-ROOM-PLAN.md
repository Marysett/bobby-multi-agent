# Pixel Team Room — Project Plan

Статус: draft v1
Проект: `projects/multi-agent`
Основа: существующая MVP-мультиагентная команда OpenClaw

---

## 1. Идея

Сделать визуальную панель для мультиагентной команды, где видно:
- какие агенты существуют
- кто сейчас активен
- какая задача у кого в работе
- на каком этапе pipeline находится задача
- кто ждёт, кто работает, кто завершил этап

Это будет визуальный слой над уже существующей системой:
- `main` = orchestrator
- `business-analyst`
- `frontend`
- `reviewer`
- `qa`
- `blackboard`
- `task cards`

---

## 2. Главная цель

Не просто сделать «красивую игрушку», а создать понятный live-view команды.

### Что пользователь должен видеть
- состав команды
- текущую активность агентов
- активные задачи
- прогресс по pipeline
- последние изменения

### Что пользователь должен чувствовать
- команда живая
- кто-то реально работает
- понятно, где сейчас задача и кто застрял
- orchestrator контролирует процесс

---

## 3. Подход

Не делать сразу сложную VS Code extension.

### Для MVP выбрать:
**Web dashboard внутри проекта**

Почему:
- быстрее сделать
- легче дебажить
- не зависит от VS Code
- можно открыть через браузер
- проще подключить к OpenClaw/blackboard

Пиксельный стиль добавить следующим слоем.

---

## 4. Архитектура по этапам

## Этап 1 — Team Room Dashboard

Сделать рабочую веб-панель, где есть:

### Блок A. Agents
Карточки агентов:
- имя
- роль
- статус
- текущая задача
- last update

### Блок B. Tasks
Список активных задач:
- task id
- title
- current phase
- current owner
- status

### Блок C. Pipeline view
По каждой задаче:
- research
- frontend
- review
- qa
- done

### Блок D. Activity log
Показывать последние события:
- задача создана
- аналитик завершил research
- frontend закончил build
- review approve
- qa pass

### Цель этапа 1
Получить полезную live-панель без пиксельной графики.

---

## Этап 2 — Pixel Office View

На этом этапе добавить визуальный режим “офис”.

### Что будет видно
- комната/офис
- столы агентов
- персонажи агентов
- состояния агентов через анимации

### Состояния
- `idle`
- `researching`
- `building`
- `reviewing`
- `testing`
- `waiting`
- `blocked`
- `done`

### Визуальные сигналы
- читает → книжка / лупа / reading pose
- пишет → typing pose
- ждёт → speech bubble
- blocked → warning bubble
- done → check / sparkle

### Цель этапа 2
Сделать систему “живой” и визуально приятной.

---

## Этап 3 — Interactive Control Layer

Добавить управление:
- клик по агенту → детали
- клик по задаче → открыть task card
- фильтр по проектам
- выделение blocked задач
- возможно кнопка “open workspace” / “open task”

Позже можно добавить:
- drag-to-desk assignment
- manual task routing
- ручной retry шага

---

## 5. Откуда брать данные

## 5.1 Blackboard
Основной источник:
- `projects/multi-agent/team/blackboard/tasks.active.json`
- `projects/multi-agent/team/blackboard/tasks/*.md`
- `projects/multi-agent/team/blackboard/tasks.archive.jsonl`

Что даёт:
- текущие задачи
- pipeline
- текущую фазу
- историю в work log

---

## 5.2 Agent metadata
Из конфигурации/структуры агентов:
- id агента
- имя
- роль
- иконка/аватар

Можно завести отдельный manifest:

```json
[
  { "id": "business-analyst", "name": "Scout", "emoji": "🔎", "role": "Research" },
  { "id": "frontend", "name": "Builder", "emoji": "🎨", "role": "Frontend" },
  { "id": "reviewer", "name": "Guardian", "emoji": "🛡️", "role": "Review" },
  { "id": "qa", "name": "Probe", "emoji": "🧪", "role": "QA" }
]
```

---

## 5.3 Runtime status layer

Чтобы визуализация была надёжной, нужен дополнительный слой статусов.

### Предлагаемый файл
`projects/multi-agent/team/runtime/agents-status.json`

Пример:

```json
[
  {
    "id": "business-analyst",
    "state": "researching",
    "taskId": "TASK-000001",
    "updatedAt": "2026-03-12T10:19:30Z",
    "note": "Collecting references"
  }
]
```

### Кто обновляет
На MVP лучше всего:
- **orchestrator** обновляет статус, когда передаёт задачу агенту
- агент при завершении может дописывать итог через orchestrator flow

### Почему так лучше
- не надо строить сложный live tap в сессии агента
- статусы будут предсказуемыми
- визуализация будет проще

---

## 6. Рекомендуемая структура проекта

```text
projects/multi-agent/
  README.md
  MVP-TEAM-PLAN.md
  PIXEL-TEAM-ROOM-PLAN.md

  team/
    blackboard/
    mailbox/
    runtime/
      agents-status.json
      agents-manifest.json

  dashboard/
    package.json
    vite.config.js
    index.html
    src/
      main.js
      App.vue
      components/
        AgentCard.vue
        TaskBoard.vue
        PipelineView.vue
        ActivityFeed.vue
        PixelOffice.vue
      data/
      utils/
```

---

## 7. Технический стек

Для первой версии:
- **Vue 3**
- **Tailwind CSS**
- **Vite**

Почему:
- у нас уже есть готовый frontend skill
- быстро стартовать
- легко собрать dashboard

Для pixel-режима:
- либо **DOM + CSS**
- либо **Canvas**

### Что выбрать сначала
Для MVP проще:
- сначала **DOM + CSS + grid**
- потом при желании перейти к canvas

То есть в первой пиксельной версии не нужен сложный game engine.

---

## 8. Функциональность версии 1

### Обязательно
- список агентов
- список активных задач
- current owner / current phase
- activity feed
- автоперечитывание JSON каждые N секунд
- переключение между:
  - dashboard view
  - office view (даже если сначала упрощённый)

### Необязательно сразу
- websocket/live streaming
- drag-and-drop
- редактор офиса
- настоящая анимационная pathfinding-модель

---

## 9. Как обновлять UI

Самый простой MVP-подход:
- фронтенд делает polling local JSON файлов каждые 2–5 секунд
- читает:
  - `tasks.active.json`
  - `agents-status.json`
  - `agents-manifest.json`

Если позже будет нужно — перейти на websocket/push.

---

## 10. Состояния агентов

Нужно заранее зафиксировать словарь состояний:

- `idle`
- `researching`
- `building`
- `reviewing`
- `testing`
- `waiting`
- `blocked`
- `done`

### Цвета/смыслы
- `idle` — muted gray
- `researching` — blue
- `building` — purple
- `reviewing` — amber
- `testing` — green-blue
- `waiting` — yellow
- `blocked` — red
- `done` — green

---

## 11. Первый MVP-сценарий

### Пользовательский сценарий
1. Мария открывает Team Room
2. Видит карточки агентов
3. Видит активную задачу `TASK-000001`
4. Видит, что current phase = frontend / review / qa
5. Видит последние логи
6. Открывает задачу и понимает, что происходит

---

## 12. Что не делать сразу

Не делать на первой итерации:
- сложную анимацию передвижения по комнате
- редактор офиса
- multiplayer-like поведение
- live integration с терминалами
- чтение внутренних transcript-форматов в реальном времени
- full VS Code extension

Это всё можно потом.

---

## 13. MVP roadmap

### Шаг 1
Создать `team/runtime/` и базовые JSON:
- `agents-manifest.json`
- `agents-status.json`

### Шаг 2
Создать `dashboard/` на Vue 3 + Tailwind

### Шаг 3
Сделать 4 основных компонента:
- Agent cards
- Task board
- Pipeline view
- Activity feed

### Шаг 4
Добавить простой office view

### Шаг 5
Связать orchestrator с `agents-status.json`

### Шаг 6
Прогнать Team Room на реальной задаче

---

## 14. Что считать успехом

Проект успешен, если:
- Team Room показывает реальную задачу и реальных агентов
- статусы обновляются без ручной магии
- можно быстро понять, кто чем занят
- панель реально помогает следить за командой
- а не просто красиво мигает

---

## 15. Мой рекомендуемый следующий шаг

Следующий практический шаг:

**Создать `team/runtime/agents-manifest.json` и `team/runtime/agents-status.json`, а затем начать `dashboard/` как Vue 3 + Tailwind приложение.**
