<script setup>
import { computed, onMounted, ref } from 'vue'

const manifest = ref([])
const statuses = ref([])
const live = ref([])
const tasks = ref([])
const taskDetails = ref([])
const activity = ref([])
const error = ref('')
const loading = ref(true)
const refreshing = ref(false)
const selectedTaskId = ref(null)

const loadData = async (background = false) => {
  try {
    if (background) refreshing.value = true
    else loading.value = true
    error.value = ''

    const [manifestRes, statusesRes, liveRes, tasksRes, detailsRes, activityRes] = await Promise.all([
      fetch('/data/agents-manifest.json'),
      fetch('/data/agents-status.json'),
      fetch('/data/agent-live.json'),
      fetch('/data/tasks.active.json'),
      fetch('/data/tasks.detailed.json'),
      fetch('/data/activity-feed.json'),
    ])

    manifest.value = await manifestRes.json()
    statuses.value = await statusesRes.json()
    live.value = await liveRes.json()
    tasks.value = await tasksRes.json()
    taskDetails.value = await detailsRes.json()
    activity.value = await activityRes.json()

    if (!selectedTaskId.value && tasks.value.length) selectedTaskId.value = tasks.value[0].id
  } catch (e) {
    error.value = e?.message || 'Failed to load dashboard data'
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

onMounted(() => {
  loadData()
  setInterval(() => loadData(true), 5000)
})

const statusMap = computed(() => Object.fromEntries(statuses.value.map((s) => [s.id, s])))
const liveMap = computed(() => Object.fromEntries(live.value.map((s) => [s.id, s])))
const manifestMap = computed(() => Object.fromEntries(manifest.value.map((a) => [a.id, a])))
const detailsMap = computed(() => Object.fromEntries(taskDetails.value.map((t) => [t.id, t])))

const now = () => Date.now()
const secondsAgo = (ts) => {
  if (!ts) return null
  const diff = Math.max(0, Math.floor((now() - new Date(ts).getTime()) / 1000))
  return diff
}

const freshnessLabel = (ts) => {
  const s = secondsAgo(ts)
  if (s == null) return 'no updates'
  if (s < 5) return 'just now'
  if (s < 60) return `${s}s ago`
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  return `${h}h ago`
}

const freshnessKind = (ts, state) => {
  const s = secondsAgo(ts)
  if (s == null) return 'unknown'
  if (state === 'done' || state === 'idle') {
    if (s < 120) return 'fresh'
    if (s < 900) return 'calm'
    return 'stale'
  }
  if (s < 20) return 'fresh'
  if (s < 90) return 'ok'
  if (s < 240) return 'slow'
  return 'stale'
}

const freshnessBadgeClasses = {
  fresh: 'border-emerald-400/20 bg-emerald-400/10 text-emerald-200',
  ok: 'border-cyan-400/20 bg-cyan-400/10 text-cyan-200',
  calm: 'border-slate-400/20 bg-slate-400/10 text-slate-300',
  slow: 'border-yellow-400/20 bg-yellow-400/10 text-yellow-200',
  stale: 'border-red-400/20 bg-red-400/10 text-red-200',
  unknown: 'border-slate-400/20 bg-slate-400/10 text-slate-300',
}

const agentCards = computed(() => manifest.value.map((agent) => {
  const runtime = statusMap.value[agent.id] || { state: 'idle', taskId: null, note: 'No status', updatedAt: null }
  return {
    ...agent,
    runtime,
    freshness: freshnessKind(runtime.updatedAt, runtime.state),
    freshnessLabel: freshnessLabel(runtime.updatedAt),
  }
}))

const sortedTasks = computed(() => [...tasks.value].sort((a, b) => {
  const statusRank = (task) => task.status === 'active' ? 0 : 1
  const rankDiff = statusRank(a) - statusRank(b)
  if (rankDiff !== 0) return rankDiff
  return new Date(b.updatedAt || b.createdAt || 0) - new Date(a.updatedAt || a.createdAt || 0)
}))

const activeTask = computed(() => sortedTasks.value.find((task) => task.status === 'active') || null)
const selectedTask = computed(() => detailsMap.value[selectedTaskId.value] || detailsMap.value[activeTask.value?.id] || null)

const phaseLabel = (task) => {
  if (!task?.pipeline?.length) return 'unknown'
  const phase = task.pipeline[task.phaseIdx]
  return phase ? `${phase[0]} → ${phase[1]}` : 'done'
}

const roleToAgentId = {
  orchestrator: 'main',
  'business-analyst': 'business-analyst',
  frontend: 'frontend',
  reviewer: 'reviewer',
  qa: 'qa',
}

const formatDuration = (ms) => {
  if (ms == null || Number.isNaN(ms) || ms < 0) return null
  const sec = Math.max(1, Math.round(ms / 1000))
  if (sec < 60) return `${sec}s`
  const min = Math.floor(sec / 60)
  const rem = sec % 60
  if (min < 60) return rem ? `${min}m ${rem}s` : `${min}m`
  const hrs = Math.floor(min / 60)
  const remMin = min % 60
  return remMin ? `${hrs}h ${remMin}m` : `${hrs}h`
}

const pipelineSteps = (task) => {
  const events = [...(task?.events || [])].sort((a, b) => new Date(a.ts) - new Date(b.ts))
  return (task?.pipeline || []).map((step, index, arr) => {
    const [phase, role] = step
    const agentId = roleToAgentId[role] || role
    const roleEvents = events.filter((e) => e.agent === agentId)
    const startTs = index === 0
      ? (task?.createdAt || roleEvents[0]?.ts || null)
      : (roleEvents[0]?.ts || null)

    let endTs = null
    if (index < arr.length - 1) {
      const nextRole = arr[index + 1][1]
      const nextAgentId = roleToAgentId[nextRole] || nextRole
      endTs = events.find((e) => e.agent === nextAgentId)?.ts || task?.updatedAt || null
    } else {
      endTs = task?.updatedAt || null
    }

    const durationMs = startTs && endTs ? Math.max(0, new Date(endTs) - new Date(startTs)) : null
    const summary = roleEvents[0]?.message || null
    const details = roleEvents.map((e) => e.message).filter(Boolean)

    return {
      phase,
      role,
      state: index < task.phaseIdx ? 'done' : index === task.phaseIdx ? 'current' : 'todo',
      durationLabel: formatDuration(durationMs),
      durationMs,
      ts: roleEvents[0]?.ts || startTs,
      summary: summary ? compactMessage(summary, 220) : null,
      details,
    }
  })
}

const taskTotalDuration = (task) => {
  if (!task?.createdAt || !task?.updatedAt) return null
  return formatDuration(Math.max(0, new Date(task.updatedAt) - new Date(task.createdAt)))
}

const stateClasses = {
  idle: 'bg-slate-500/15 text-slate-300 border-slate-400/20',
  orchestrating: 'bg-cyan-500/15 text-cyan-200 border-cyan-400/20',
  researching: 'bg-blue-500/15 text-blue-200 border-blue-400/20',
  building: 'bg-violet-500/15 text-violet-200 border-violet-400/20',
  reviewing: 'bg-amber-500/15 text-amber-200 border-amber-400/20',
  testing: 'bg-emerald-500/15 text-emerald-200 border-emerald-400/20',
  waiting: 'bg-yellow-500/15 text-yellow-200 border-yellow-400/20',
  blocked: 'bg-red-500/15 text-red-200 border-red-400/20',
  done: 'bg-emerald-500/15 text-emerald-200 border-emerald-400/20',
}

const compactMessage = (message, max = 170) => {
  if (!message) return 'No live update yet'
  const clean = message.replace(/\s+/g, ' ').trim()
  return clean.length > max ? `${clean.slice(0, max - 1)}…` : clean
}

const fallbackLiveText = (agent, runtime) => {
  if (runtime.state === 'idle') return 'Жду новую задачу.'
  if (runtime.state === 'done') return 'Задача завершена, жду следующую.'
  if (runtime.note) return runtime.note
  return `${agent.name} is working.`
}

const agentLiveView = computed(() => {
  const map = {}
  for (const agent of manifest.value) {
    const runtime = statusMap.value[agent.id] || { state: 'idle', taskId: null, note: 'No status', updatedAt: null }
    const liveUpdate = liveMap.value[agent.id] || null
    const taskDetail = detailsMap.value[runtime.taskId] || null
    const worklogEvents = (taskDetail?.events || [])
      .filter((event) => event.agent === agent.id)
      .sort((a, b) => new Date(b.ts) - new Date(a.ts))
    const latestWorklog = worklogEvents[0] || null

    const usesLive = Boolean(
      liveUpdate && (
        !runtime.taskId ||
        liveUpdate.taskId === runtime.taskId
      )
    )

    map[agent.id] = {
      text: usesLive ? compactMessage(liveUpdate.text) : compactMessage(latestWorklog?.message || fallbackLiveText(agent, runtime)),
      updatedAt: usesLive ? liveUpdate.updatedAt : (latestWorklog?.ts || runtime.updatedAt || null),
      source: usesLive ? 'live' : (latestWorklog ? 'worklog' : 'status'),
    }
  }
  return map
})

const officeAgents = computed(() => agentCards.value.filter((a) => a.id !== 'main').map((agent) => ({
  ...agent,
  liveView: agentLiveView.value[agent.id] || null,
})))
const sortedActivity = computed(() => [...activity.value].sort((a, b) => new Date(b.ts) - new Date(a.ts)))
const prettyTs = (ts) => new Date(ts).toLocaleString()
</script>

<template>
  <div class="min-h-screen bg-slate-950 px-6 py-8 lg:px-10">
    <div class="mx-auto max-w-7xl space-y-8">
      <header class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p class="text-sm uppercase tracking-[0.28em] text-cyan-300">Multi-agent control room</p>
          <h1 class="mt-3 text-4xl font-semibold tracking-tight text-white md:text-5xl">Pixel Team Room</h1>
          <p class="mt-4 max-w-3xl text-lg leading-8 text-slate-300">Live view of your OpenClaw MVP team: orchestrator, analyst, frontend, reviewer, and QA.</p>
        </div>
        <div class="flex items-center gap-3">
          <div v-if="refreshing && !loading" class="rounded-full border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-slate-300">Refreshing…</div>
          <button @click="loadData()" class="inline-flex items-center justify-center rounded-none border-2 border-cyan-300/30 bg-cyan-300/10 px-5 py-3 text-sm font-bold uppercase tracking-[0.16em] text-cyan-100 transition hover:bg-cyan-300/15">Refresh now</button>
        </div>
      </header>

      <div v-if="error" class="card p-5 text-red-200">{{ error }}</div>
      <div v-else-if="loading" class="card p-5 text-slate-300">Loading Team Room…</div>

      <template v-else>
        <section class="card p-6 md:p-8">
            <div class="flex items-center justify-between gap-4">
              <div>
                <p class="text-sm uppercase tracking-[0.24em] text-slate-400">Office view</p>
                <h2 class="mt-2 text-2xl font-semibold text-white">Team floor</h2>
              </div>
              <div class="rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-300">{{ officeAgents.length }} active roles</div>
            </div>
            <div class="mt-6 pixel-office p-4 md:p-6">
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="pixel-room-label">Northstar Office · Team Room</div>
                <div class="pixel-room-label">Live scene · {{ officeAgents.length }} desks</div>
              </div>

              <div class="pixel-team-grid relative mt-5 min-h-[520px] gap-6">
                <div v-for="agent in officeAgents" :key="agent.id" class="pixel-desk" :class="agent.runtime.state !== 'idle' && agent.runtime.state !== 'done' ? 'pixel-desk-active' : 'pixel-desk-idle'">
                  <div class="flex items-start justify-between gap-3">
                    <div>
                      <div class="text-lg font-semibold text-white">{{ agent.name }}</div>
                      <div class="text-xs uppercase tracking-[0.18em] text-slate-400">{{ agent.role }}</div>
                    </div>
                    <div class="inline-flex rounded-none border px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em]" :class="stateClasses[agent.runtime.state] || stateClasses.idle">{{ agent.runtime.state }}</div>
                  </div>

                  <div class="pixel-stage">
                    <div class="pixel-monitor">Desk {{ agent.name }}</div>
                    <div class="pixel-task-chip">{{ agent.runtime.taskId || 'Idle' }}</div>
                    <div class="pixel-avatar" :class="agent.runtime.state !== 'idle' && agent.runtime.state !== 'done' ? 'pixel-avatar-active' : ''">
                      <img v-if="agent.sprite" :src="agent.sprite" :alt="agent.name" />
                      <span v-else class="text-5xl">{{ agent.emoji }}</span>
                    </div>
                  </div>

                  <div class="mt-4">
                    <div class="pixel-bubble min-h-[74px]">{{ agent.liveView?.text || agent.runtime.note }}</div>
                  </div>

                  <div class="pixel-meta">
                    <div class="inline-flex rounded-none border px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em]" :class="freshnessBadgeClasses[agent.freshness]">{{ agent.freshnessLabel }}</div>
                    <div v-if="agent.runtime.state !== 'idle' && agent.runtime.state !== 'done'" class="inline-flex rounded-none border border-cyan-300/30 bg-cyan-300/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-100">active</div>
                    <div v-if="agent.liveView?.source === 'live'" class="inline-flex rounded-none border border-violet-400/30 bg-violet-400/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-violet-200">live</div>
                    <div v-if="agent.freshness === 'stale' && !['idle', 'done'].includes(agent.runtime.state)" class="inline-flex rounded-none border border-red-400/30 bg-red-400/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-red-200">stale</div>
                  </div>
                </div>
              </div>
            </div>
        </section>

        <section class="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
          <div class="pixel-panel p-6 md:p-8">
            <div class="flex items-center justify-between gap-4">
              <div>
                <p class="pixel-title text-sm text-slate-400">Tasks</p>
                <h2 class="mt-2 text-2xl font-semibold text-white">Task board</h2>
              </div>
              <div class="rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-300">{{ tasks.length }} task(s)</div>
            </div>
            <div class="mt-6 space-y-4">
              <button v-for="task in sortedTasks" :key="task.id" @click="selectedTaskId = task.id" class="block w-full rounded-[1.5rem] border p-5 text-left transition" :class="selectedTaskId === task.id ? 'border-cyan-400/40 bg-cyan-400/10' : 'border-white/10 bg-white/5 hover:border-white/20'">
                <div class="flex items-start justify-between gap-4">
                  <div>
                    <div class="text-sm uppercase tracking-[0.24em] text-slate-400">{{ task.id }}</div>
                    <h3 class="mt-2 text-lg font-semibold text-white">{{ task.title }}</h3>
                  </div>
                  <div class="rounded-full border border-white/10 px-3 py-1 text-xs font-medium text-slate-300">{{ task.status }}</div>
                </div>
                <div class="mt-3 flex flex-wrap items-center gap-2 text-sm text-slate-300">
                  <span>Current: {{ phaseLabel(task) }}</span>
                  <span v-if="taskTotalDuration(task)" class="inline-flex rounded-full border border-cyan-400/20 bg-cyan-400/10 px-2.5 py-1 text-[11px] font-medium text-cyan-100">Total: {{ taskTotalDuration(task) }}</span>
                  <span class="inline-flex rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-slate-300">Updated: {{ freshnessLabel(task.updatedAt || task.createdAt) }}</span>
                </div>
              </button>
            </div>
          </div>

          <div class="pixel-panel p-6 md:p-8">
            <div class="flex items-center justify-between gap-4">
              <div>
                <p class="pixel-title text-sm text-slate-400">Timeline</p>
                <h2 class="mt-2 text-2xl font-semibold text-white">Task timeline</h2>
              </div>
            </div>
            <template v-if="selectedTask">
              <div class="mt-6">
                <div class="text-sm uppercase tracking-[0.24em] text-slate-400">Selected task</div>
                <h3 class="mt-2 text-2xl font-semibold text-white">{{ selectedTask.id }}</h3>
                <p class="mt-2 text-slate-300">{{ selectedTask.title }}</p>
                <div class="mt-3 flex flex-wrap items-center gap-2">
                  <div v-if="taskTotalDuration(selectedTask)" class="inline-flex rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs font-medium text-cyan-100">Total worked: {{ taskTotalDuration(selectedTask) }}</div>
                  <div class="inline-flex rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium text-slate-300">Updated: {{ freshnessLabel(selectedTask.updatedAt || selectedTask.createdAt) }}</div>
                </div>
                <div class="mt-3 text-sm text-slate-500 break-all">{{ selectedTask.taskCardPath }}</div>
              </div>
              <div class="mt-6 space-y-4">
                <div v-for="(step, index) in pipelineSteps(selectedTask)" :key="`${step.phase}-${step.role}`" class="task-timeline-step rounded-[1.25rem] border p-4" :class="step.state === 'done' ? 'border-emerald-400/20 bg-emerald-400/10' : step.state === 'current' ? 'border-cyan-400/20 bg-cyan-400/10' : 'border-white/10 bg-white/5'">
                  <div class="flex items-start justify-between gap-4">
                    <div>
                      <div class="text-sm uppercase tracking-[0.24em] text-slate-400">Step {{ index + 1 }}</div>
                      <div class="mt-1 text-lg font-semibold text-white">{{ step.phase }}</div>
                      <div class="text-sm text-slate-300">{{ manifestMap[step.role]?.emoji || '•' }} {{ manifestMap[step.role]?.name || step.role }}</div>
                    </div>
                    <div class="rounded-full border px-3 py-1 text-xs font-medium capitalize" :class="step.state === 'done' ? 'border-emerald-400/20 text-emerald-200' : step.state === 'current' ? 'border-cyan-400/20 text-cyan-200' : 'border-white/10 text-slate-300'">{{ step.state }}</div>
                  </div>

                  <div class="mt-3 flex flex-wrap items-center gap-2 text-xs uppercase tracking-[0.16em] text-slate-400">
                    <span v-if="step.durationLabel" class="inline-flex rounded-full border border-white/10 bg-slate-950/40 px-2.5 py-1">Worked: {{ step.durationLabel }}</span>
                    <span v-if="step.ts" class="inline-flex rounded-full border border-white/10 bg-slate-950/40 px-2.5 py-1">{{ prettyTs(step.ts) }}</span>
                  </div>

                  <div v-if="step.summary" class="mt-4 rounded-2xl border border-white/10 bg-slate-950/40 px-4 py-3 text-sm text-slate-200">{{ step.summary }}</div>

                  <details v-if="step.details && step.details.length > 1" class="mt-3">
                    <summary class="cursor-pointer text-sm font-medium text-cyan-200">Details</summary>
                    <div class="mt-3 space-y-3">
                      <div v-for="(detail, detailIndex) in step.details" :key="detailIndex" class="rounded-2xl border border-white/10 bg-slate-950/40 p-4 text-sm text-slate-300">{{ detail }}</div>
                    </div>
                  </details>
                </div>
              </div>
            </template>
            <template v-else>
              <div class="mt-6 text-slate-300">Select a task to see its pipeline.</div>
            </template>
          </div>
        </section>

        <section class="pixel-panel p-6 md:p-8">
          <div class="flex items-center justify-between gap-4">
            <div>
              <p class="pixel-title text-sm text-slate-400">Recent events</p>
              <h2 class="mt-2 text-2xl font-semibold text-white">Activity feed</h2>
            </div>
          </div>
          <div class="mt-6 space-y-4">
            <article v-for="event in sortedActivity" :key="`${event.ts}-${event.agent}-${event.type}`" class="pixel-inset p-5">
              <div class="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                <div>
                  <div class="text-sm uppercase tracking-[0.24em] text-slate-400">{{ event.taskId }} · {{ event.type }}</div>
                  <h3 class="mt-2 text-lg font-semibold text-white">{{ manifestMap[event.agent]?.emoji || '•' }} {{ manifestMap[event.agent]?.name || event.agent }}</h3>
                  <p class="mt-2 text-slate-300">{{ event.message }}</p>
                </div>
                <div class="text-sm text-slate-500">{{ prettyTs(event.ts) }}</div>
              </div>
            </article>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>
