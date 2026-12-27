import { useState } from 'react'
import {
  Activity,
  ArrowRight,
  BadgeCheck,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  CircleAlert,
  Clock3,
  Coins,
  Cpu,
  Database,
  ExternalLink,
  FileCheck2,
  GitCompare,
  ListChecks,
  LoaderCircle,
  Wrench,
  Zap,
} from 'lucide-react'
import type { Mission, Step, Diagnostic } from './api'
import { cost, day, elapsed, modeName, proofName, statusName } from './format'

export function Status({ run }: { run: Mission }) {
  return (
    <span className={'status ' + run.status}>
      <i />
      {statusName[run.status]}
    </span>
  )
}
const label = {
  tool: 'Outil',
  model: 'Modèle',
  validation: 'Contrôle',
  decision: 'Décision',
}
const stepStatus = {
  ok: 'Réussi',
  warning: 'À examiner',
  error: 'Erreur',
  pending: 'En cours',
}
function Source({ source }: { source: string }) {
  return source.startsWith('https://') ? (
    <a href={source} target="_blank" rel="noreferrer">
      {new URL(source).hostname} <ExternalLink size={13} />
    </a>
  ) : (
    <span>{source}</span>
  )
}
function Trace({ step: s, index }: { step: Step; index: number }) {
  return (
    <details className={'trace ' + s.status}>
      <summary>
        <span className="number">{String(index + 1).padStart(2, '0')}</span>
        <div className="grow min-w-0">
          <b>{s.label}</b>
          <p>{s.summary || 'En cours…'}</p>
        </div>
        <span className="time">{elapsed(s.ms)}</span>
        <ChevronDown size={16} />
      </summary>
      <div className="traceBody">
        <div className="flex flex-wrap gap-2">
          <code>{s.tool}</code>
          <span>
            {label[s.kind]} · {stepStatus[s.status]}
          </span>
        </div>
        <dl>
          <dt>Source</dt>
          <dd>
            <Source source={s.source} />
          </dd>
          {Object.entries(s.params).map(([k, v]) => (
            <div key={k} className="contents">
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
          {['decision', 'tool'].includes(s.kind) && (
            <>
              <dt>Arguments</dt>
              <dd>{s.arguments_valid ? 'Conformes' : 'Refusés'}</dd>
            </>
          )}
          {s.action && (
            <>
              <dt>Action retenue</dt>
              <dd>{s.action}</dd>
              <dt>Motif</dt>
              <dd>{s.reason}</dd>
            </>
          )}
          {!!s.alternatives.length && (
            <>
              <dt>Choix autorisés</dt>
              <dd>
                {s.alternatives.map((t) => (
                  <div key={t}>{t}</div>
                ))}
              </dd>
            </>
          )}
        </dl>
      </div>
    </details>
  )
}
function executionLabel(run: Mission, archived: boolean) {
  if (run.origin === 'replay') return 'Rejeu hors ligne'
  return archived ? 'Exécution originale en direct' : 'En direct'
}

export function Overview({
  run,
  open,
  archived,
}: {
  run: Mission
  archived: boolean
  open: (tab: string) => void
}) {
  const total = run.usage.tokens_in + run.usage.tokens_out
  const entries = [
    { Icon: Clock3, k: 'Durée', v: elapsed(run.time_ms) },
    { Icon: Bot, k: 'Appels LLM', v: run.usage.calls },
    { Icon: Wrench, k: 'Appels outils', v: run.tool_calls },
    { Icon: Coins, k: 'Tokens', v: total.toLocaleString('fr-FR') },
  ]
  const groups = [
    ['Compréhension', ['intent', 'check_intent']],
    ['Recherche des activités', ['search_events', 'verify_event']],
    [
      'Recherche complémentaire',
      [
        'fixed_transition',
        'select_tool',
        'search_official',
        'extract_official',
      ],
    ],
    ['Calcul des trajets', ['geocode_location', 'calculate_route']],
    ['Validation du programme', ['solve_schedule', 'validate_plan']],
    ['Création du calendrier', ['export_calendar']],
  ] as const
  return (
    <aside className="panel overview">
      <header className="flex items-center justify-between gap-2">
        <h2>
          <Activity size={21} />
          Exécution
        </h2>
        <Status run={run} />
      </header>
      <div className="mt-4 flex items-center justify-between gap-2 text-sm">
        <span className="modeTag">
          {run.mode === 'standard' ? <Zap size={14} /> : <Bot size={14} />}{' '}
          {modeName(run.mode)}
        </span>
        <span className="subtle">{executionLabel(run, archived)}</span>
      </div>
      <div className="metrics">
        {entries.map(({ Icon, k, v }) => (
          <div key={k}>
            <span>
              <Icon size={15} />
              {k}
            </span>
            <b>{v}</b>
          </div>
        ))}
      </div>
      <div className="flex items-center gap-2 summaryLine">
        <span>Coût estimé</span>
        <strong>{cost(run.usage.cost_usd)}</strong>
      </div>
      <div className="summaryLine">
        <span>Boucle agentique</span>
        <strong>{run.activated ? 'Activée' : 'Non activée'}</strong>
      </div>
      <div className="traceList">
        {groups.map(([name, tools]) => {
          const matched = run.steps.filter((t) =>
            (tools as readonly string[]).includes(t.tool),
          )
          if (!matched.length) return null
          const err = matched.some(
            (t) => t.status === 'error' || t.status === 'warning',
          )
          return (
            <button
              key={name}
              onClick={() => open('timeline')}
              title={
                err
                  ? matched
                      .filter(
                        (t) => t.status === 'warning' || t.status === 'error',
                      )
                      .map((t) => t.summary)
                      .join(' · ')
                  : undefined
              }
            >
              <i className={err ? 'alert' : ''}>
                {err ? <CircleAlert size={14} /> : <Check size={12} />}
              </i>
              {name}
              <span>{elapsed(matched.reduce((a, t) => a + t.ms, 0))}</span>
            </button>
          )
        })}
      </div>
      <button className="softButton w-full" onClick={() => open('timeline')}>
        Explorer les traces <ArrowRight size={16} />
      </button>
    </aside>
  )
}
function Evidence({ run }: { run: Mission }) {
  return (
    <div className="evidence">
      {run.segments
        .filter((a) => a.title)
        .map((a) => (
          <section key={a.url}>
            <h3>{a.title}</h3>
            <a href={a.url} target="_blank" rel="noreferrer">
              Fiche officielle · Paris.fr <ExternalLink size={14} />
            </a>
            {a.proofs.map((p) => (
              <div className="fact" key={p.label}>
                <div>
                  <b>{p.label}</b>
                  <p>{p.value}</p>
                  {p.raw && p.raw !== p.value && (
                    <small>Source · {p.raw}</small>
                  )}
                  {p.detail && <small>{p.detail}</small>}
                </div>
                <span className={'proof ' + p.status}>
                  {proofName[p.status]}
                </span>
              </div>
            ))}
            <small>
              Consultation du {day(a.proofs[0].checked_at, true)} · Ville de
              Paris
            </small>
          </section>
        ))}
      {run.findings.length > 0 && (
        <section>
          <h3>Fiches écartées ou à vérifier</h3>
          {run.findings.map((item, i) => (
            <div className="fact" key={i}>
              <div>
                {item.url ? (
                  <a href={item.url} target="_blank" rel="noreferrer">
                    {item.title} <ExternalLink size={12} />
                  </a>
                ) : (
                  item.title
                )}
                <p>{item.reason}</p>
              </div>
              <span className={'proof ' + item.status}>
                {proofName[item.status]}
              </span>
            </div>
          ))}
        </section>
      )}
      {!run.segments.length && !run.findings.length && (
        <p>Aucune preuve admissible à présenter pour cette mission.</p>
      )}
    </div>
  )
}
function RecordedChoice({ record: r }: { record: Diagnostic }) {
  return (
    <details className="archive">
      <summary>
        <Bot size={17} /> Choix d’outil enregistré <ChevronDown size={16} />
      </summary>
      <p>
        <b>Essai distinct du {day(r.utc, true)}</b> · {r.model}
      </p>
      <p>
        {r.candidates} expositions avec un horaire incertain pour le{' '}
        {day(r.day, true)}. Parmi {r.alternatives.length} actions autorisées,
        Nebius a choisi Tavily Search.
      </p>
      {r.alternatives.map((a) => (
        <div key={a.name + a.target} className="counts">
          <code>
            {a.name} · {a.target}
          </code>
          {a.name === r.action.name && a.target === r.action.target && (
            <Check size={16} />
          )}
        </div>
      ))}
      <p>
        {r.newly_verified} horaire supplémentaire confirmé. Les horaires restent
        inconnus. Aucun calendrier généré.
      </p>
      <p>
        {elapsed(r.total_ms)} · {r.usage.tavily_credits} crédit Tavily ·{' '}
        {cost(r.usage.cost_usd)} estimé pour Nebius. Chiffres exclus des
        compteurs de la mission.
      </p>
    </details>
  )
}
export function Observability({
  run,
  initial,
  archived,
  diagnostic,
}: {
  run: Mission
  initial: string
  archived: boolean
  diagnostic?: Diagnostic
}) {
  const [view, setView] = useState(initial)
  const u = run.usage
  const items =
    view === 'tools'
      ? run.steps.filter((s) => s.kind === 'tool' || s.kind === 'decision')
      : run.steps
  return (
    <div className="inspection">
      <div className="pageTitle">
        <div>
          <h1>Observabilité</h1>
          <p>
            {modeName(run.mode)} ·{' '}
            {run.origin === 'replay'
              ? 'Rejeu hors ligne du ' + day(run.recorded_at, true)
              : executionLabel(run, archived)}{' '}
            · Mission <code>{run.id}</code>
          </p>
        </div>
        <Status run={run} />
      </div>
      <div className="panel stats">
        {[
          ['Durée', elapsed(run.time_ms)],
          ['Appels LLM', u.calls],
          ['Appels outils', run.tool_calls],
          ['Tokens entrée / sortie', u.tokens_in + ' / ' + u.tokens_out],
          ['Nebius estimé', cost(u.cost_usd)],
          [
            'Tavily déclaré / réservé',
            u.tavily_credits + ' / ' + u.tavily_reserved,
          ],
        ].map(([k, v]) => (
          <div key={k}>
            <p>{k}</p>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <div className="layout">
        <div className="panel log">
          <div className="tabs">
            {[
              ['timeline', 'Chronologie'],
              ['tools', 'Outils'],
              ['proof', 'Preuves'],
            ].map(([key, title]) => (
              <button
                key={key}
                className={view === key ? 'sel' : ''}
                onClick={() => setView(key)}
              >
                {title}
              </button>
            ))}
          </div>
          {view === 'proof' ? (
            <Evidence run={run} />
          ) : (
            items.map((s, i) => <Trace step={s} index={i} key={view + i} />)
          )}
          {view !== 'proof' && !items.length && (
            <p className="p-6">Aucun appel enregistré.</p>
          )}
        </div>
        <aside className="panel context">
          <h2>
            <Cpu size={21} />
            Contexte
          </h2>
          <h4>Modèle {run.origin === 'replay' ? 'de la capture' : ''}</h4>
          <p>{run.model || 'Aucune génération confirmée'}</p>
          <h4>Boucle agentique</h4>
          <p>{run.activated ? 'Activée' : 'Non activée'}</p>
          <h4>Difficulté rencontrée</h4>
          <p>{run.trigger || 'Aucune impasse du solveur signalée.'}</p>
          <h4>Résultat</h4>
          <p>{run.message}</p>
          {run.recorded_usage && (
            <div className="note">
              <Database size={16} />{' '}
              <div>
                <b>Capture historique</b>
                <p>
                  {run.recorded_usage.tokens_in} tokens d’entrée et{' '}
                  {run.recorded_usage.tokens_out} de sortie lors de l’extraction
                  originale. Aucun appel externe au rejeu.
                </p>
              </div>
            </div>
          )}
          {run.origin === 'live' && (
            <p className="mt-3">{run.cache_hits} réponse(s) REST en cache.</p>
          )}
          {diagnostic && <RecordedChoice record={diagnostic} />}
          {Object.keys(run.counts).length > 0 && (
            <>
              <h4>Filtrage</h4>
              {Object.entries(run.counts).map(([name, n]) => (
                <div key={name} className="counts">
                  <span>{name}</span>
                  <b>{n}</b>
                </div>
              ))}
            </>
          )}
        </aside>
      </div>
    </div>
  )
}
function Column({
  run,
  mode,
  start,
  busy,
}: {
  run?: Mission
  mode: Mission['mode']
  start: () => void
  busy: boolean
}) {
  return (
    <section className="panel context">
      <header className="flex justify-between items-center">
        <h2>
          {mode === 'standard' ? <Zap /> : <Bot />}
          {modeName(mode)}
        </h2>
        {run && <Status run={run} />}
      </header>
      {!run ? (
        <div className="empty">
          <GitCompare size={30} />
          <p>Ce mode n’a pas encore été exécuté pour cette demande.</p>
          <button className="primary" disabled={busy} onClick={start}>
            {busy ? <LoaderCircle className="spin" /> : <ArrowRight />}Lancer en
            mode {modeName(mode)}
          </button>
        </div>
      ) : (
        <>
          <p className="my-4">{run.message}</p>
          {run.segments
            .filter((a) => a.title)
            .map((a) => (
              <div className="compAct" key={a.title}>
                <BadgeCheck size={16} />
                {a.title}
              </div>
            ))}
          {[
            [
              'Contraintes respectées',
              run.status === 'success' ? 'Oui' : 'Aucun plan validé',
            ],
            ['Durée', elapsed(run.time_ms)],
            ['Appels LLM / outils', run.usage.calls + ' / ' + run.tool_calls],
            [
              'Tokens entrée / sortie',
              run.usage.tokens_in + ' / ' + run.usage.tokens_out,
            ],
            ['Coût Nebius estimé', cost(run.usage.cost_usd)],
            ['Crédits Tavily', run.usage.tavily_credits],
            ['Activation de l’agent', run.activated ? 'Oui' : 'Non'],
            ['Difficulté', run.trigger || 'Aucune signalée'],
            [
              'Récupération',
              run.recovered
                ? 'Réussie'
                : run.trigger
                  ? 'Sans résultat'
                  : 'Sans objet',
            ],
          ].map(([name, value]) => (
            <div className="counts" key={name}>
              <span>{name}</span>
              <b>{value}</b>
            </div>
          ))}
        </>
      )}
    </section>
  )
}
export function Compare({
  runs,
  prompt,
  start,
  busy,
}: {
  runs: Mission[]
  prompt: string
  start: () => void
  busy: boolean
}) {
  return (
    <div>
      <div className="pageTitle">
        <div>
          <h1>Comparer les modes</h1>
          <p>Une même demande, deux stratégies de recherche.</p>
        </div>
      </div>
      <div className="panel compareInput">
        <ListChecks size={23} />
        <div>
          <b>
            {runs[0].origin === 'live'
              ? 'Exécution en direct'
              : 'Rejeu hors ligne'}
          </b>
          <p>{prompt}</p>
        </div>
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        {(['standard', 'agentic'] as const).map((mode) => (
          <Column
            key={mode}
            mode={mode}
            run={runs.find((r) => r.mode === mode)}
            start={start}
            busy={busy}
          />
        ))}
      </div>
      <p className="footnote">
        <FileCheck2 size={16} />
        {runs[0].origin === 'live'
          ? 'Un deuxième lancement consomme des crédits. Le cache partagé peut réduire la latence du second passage.'
          : 'Mesures locales sur les mêmes captures. Ces durées excluent les latences des API distantes.'}
      </p>
    </div>
  )
}
export function ProofLink({ onClick }: { onClick: () => void }) {
  return (
    <button className="verify" onClick={onClick}>
      <BadgeCheck size={15} />
      Séance vérifiée <ChevronRight size={13} />
    </button>
  )
}
