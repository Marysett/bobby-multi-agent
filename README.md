# Multi-agent MVP (Relay / Blackboard + Mailbox)

This folder captures the agreed MVP implementation of the “relay / baton passing” multi-agent workflow.

## Goals
- Human talks **only** to the **Orchestrator** (HITL: clarification/approval loop).
- Orchestrator decomposes a user goal into tasks, creates markdown task cards and a per-task pipeline (relay route).
- Agents pick up work **pull-based** via **polling** on a single machine filesystem.
- Agents coordinate via a minimal **P2P mailbox** (file-based messages).
- Keep it MVP: no optional subsystems (no events bus, no processed mailbox history, no lock directory unless explicitly added later).

## Minimal folder structure

```
team/
  README.md

  blackboard/
    tasks.active.json
    tasks.archive.jsonl
    tasks/
      TASK-000001__slug.md
      TASK-000002__slug.md

  mailbox/
    inbox/
```

### What goes where
- `tasks.active.json` — small list of active tasks with minimal machine-readable fields, including **per-task pipeline** and `phaseIdx`.
- `tasks/<TASK...>.md` — human-readable task description + decisions + work log; agents append what they did.
- `tasks.archive.jsonl` — append-only archive of done tasks, to keep `tasks.active.json` small.
- `mailbox/inbox/` — P2P messages (JSON files) between agents; each message contains `to` so agents can filter.

## Task representation (MVP)

### Example task entry (`tasks.active.json`)

```json
[
  {
    "id": "TASK-000017",
    "title": "Add CSV/XLSX viewer",
    "mdPath": "tasks/TASK-000017__csv-xlsx-viewer.md",

    "pipeline": [
      ["spec", "orchestrator"],
      ["frontend_impl", "frontend"],
      ["frontend_review", "reviewer"],
      ["qa_smoke", "qa"],
      ["done", "orchestrator"]
    ],

    "phaseIdx": 1,
    "createdAt": "2026-02-26T20:10:00+03:00",
    "updatedAt": "2026-02-26T20:10:00+03:00"
  }
]
```

### Meaning
- `pipeline`: ordered relay route. Each step is `[phaseName, role]`.
- `phaseIdx`: current step index. Current role is `pipeline[phaseIdx][1]`.
- Relay move forward: agent finishes step → writes to MD → increments `phaseIdx`.

## Agent pickup loop (polling, single machine)
- Each agent runs as a process.
- Every N seconds/minutes it reads `tasks.active.json`.
- It filters tasks whose current role matches the agent role.
- It selects one task and begins work.
- After completing its step:
  1) appends to `TASK-....md` (what was done, links/notes)
  2) increments `phaseIdx`
  3) updates `updatedAt`

> Note: For MVP we intentionally omitted a dedicated locking mechanism. If multiple workers of the same role run concurrently, a lock/claim should be added later.

## P2P Mailbox (minimal)

### Folder
- `team/mailbox/inbox/` (single inbox)

### Message format (example)
Filename example:
- `2026-02-26T194500Z__from_qa__to_backend__TASK-0007__bug.json`

Content example:

```json
{
  "id": "msg-2026-02-26T19:45:00Z-001",
  "ts": "2026-02-26T19:45:00Z",
  "from": "qa",
  "to": "backend",
  "taskId": "TASK-0007",
  "kind": "bug",
  "title": "Save crashes",
  "body": "Steps... Expected... Actual..."
}
```

### Reading
- Agents poll `mailbox/inbox/` and process messages where `to == myRole`.

## Terminology for the diagram
- Human ↔ Orchestrator: **HITL (Human-in-the-loop)**
- Orchestrator ↔ Agents coordination: **Blackboard coordination** / **Shared-state coordination**
- Agent ↔ Agent: **P2P Mailbox**

## Agreed constraints
- Single-machine filesystem.
- Minimal structure only (no optional subsystems).
- Archive is `jsonl`.
- Pipeline is **per-task** (not by type), compact form in tasks JSON.
