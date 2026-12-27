export type Mode = 'standard' | 'agentic'
export type Origin = 'live' | 'replay'
type Availability = {
  ready: boolean
  reason: string
  remaining?: Record<string, number>
}
interface Action {
  name: string
  target: string
}
export interface Diagnostic {
  utc: string
  model: string
  alternatives: Action[]
  action: Action
  newly_verified: number
  candidates: number
  usage: Usage
  total_ms: number
  day: string
}
export interface Config {
  diagnostic: Diagnostic
  model: string
  examples: { id: string; prompt: string }[]
  services: { nebius: Availability; tavily: Availability }
}
export interface MissionInput {
  prompt: string
  mode: Mode
  origin: Origin
}
interface Usage {
  calls: number
  tokens_in: number
  tokens_out: number
  cost_usd: number
  tavily_credits: number
  tavily_reserved: number
}
export interface Step {
  kind: 'decision' | 'tool' | 'validation' | 'model'
  label: string
  tool: string
  status: 'pending' | 'ok' | 'warning' | 'error'
  ms: number
  summary: string
  params: Record<string, string | number>
  arguments_valid: boolean
  source: string
  alternatives: string[]
  action: string
  reason: string
}
export interface Proof {
  label: string
  status: 'Verified' | 'Contradicted' | 'Unknown'
  value: string
  source: string
  raw: string
  detail: string
  checked_at: string
}
export interface Segment {
  type: 'trajet' | 'activité'
  start: string
  end: string
  title: string
  description: string
  url: string
  location: string
  category: string
  proofs: Proof[]
  distance_m: number
  seconds_engine: number
  margin_min: number
}
export interface Mission {
  id: string
  mode: Mode
  origin: Origin
  status:
    | 'running'
    | 'success'
    | 'incomplete'
    | 'error'
    | 'blocked'
    | 'clarification'
    | 'unsupported'
  message: string
  model: string
  recorded_at: string
  time_ms: number
  tool_calls: number
  cache_hits: number
  usage: Usage
  recording?: 'saved' | 'failed' | null
  recorded_usage: Usage | null
  activated: boolean
  recovered: boolean
  trigger: string
  intent: {
    day: string
    start: string
    end: string
    return_before: boolean
    goals: string[]
    min_minutes: number | null
    max_eur: number
  } | null
  steps: Step[]
  segments: Segment[]
  findings: {
    title: string
    reason: string
    status: Proof['status']
    url: string
  }[]
  counts: Record<string, number>
  total_cents: number | null
  calendar_url: string | null
}
async function read<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    signal: AbortSignal.timeout(15000),
  })
  if (!res.ok)
    throw new Error(
      (await res.json().catch(() => ({}))).detail ||
        'Le service local ne répond pas.',
    )
  return res.json()
}
export const archive = (key: string) =>
  read<{ saved_at: string; result: Mission }>(
    '/api/archives/' + encodeURIComponent(key),
  )
export const config = () => read<Config>('/api/config')
export async function plan(
  input: MissionInput,
  progress: (r: Mission) => void,
) {
  const { id } = await read<{ id: string }>('/api/missions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CityFlow': '1' },
    body: JSON.stringify(input),
  })
  for (let i = 0; i < 2400; i++) {
    const r = await read<Mission>('/api/missions/' + id)
    if (r.status !== 'running') return r
    progress(r)
    await new Promise((resolve) => setTimeout(resolve, 300))
  }
  throw new Error(
    'Le suivi a expiré. Vérifiez le serveur avant de relancer une mission.',
  )
}
