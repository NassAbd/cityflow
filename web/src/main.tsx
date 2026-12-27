import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Activity,
  AlertCircle,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Bot,
  CalendarDays,
  Check,
  ChevronDown,
  CircleDot,
  Clock3,
  Coffee,
  Database,
  Download,
  Footprints,
  GitCompare,
  Hourglass,
  Layers3,
  LoaderCircle,
  MapPin,
  Orbit,
  Route,
  Sparkles,
  Wifi,
  Zap,
} from 'lucide-react'
import {
  config,
  archive,
  plan,
  type Config,
  type Origin,
  type Mode,
  type Mission,
  type MissionInput,
  type Segment,
} from './api'
import { clock, day, duration, distance, minutes, modeName } from './format'
import { Compare, Observability, Overview, ProofLink } from './inspect'
import './styles.css'

type Page = 'plan' | 'trace' | 'compare'
const pages = [
  { key: 'plan', label: 'Planificateur', Icon: Route },
  { key: 'trace', label: 'Observabilité', Icon: Activity },
  { key: 'compare', label: 'Comparer', Icon: GitCompare },
] as const
const exampleNames = ['Deux sorties culturelles', 'Un concert en soirée']
function EventCard({ e, open }: { e: Segment; open: () => void }) {
  const art = /concert|musique/i.test(e.category)
    ? 'music'
    : /littérature|lecture/i.test(e.category)
      ? 'books'
      : 'art'
  return (
    <article className="event">
      <img src={'/' + art + '.svg'} alt="" />
      <div className="grow">
        <div className="flex items-center flex-wrap gap-2">
          <span className="cat">{e.category}</span>
          <span className="dot" /> <b className="price">Gratuit</b>
        </div>
        <h3>{e.title}</h3>
        <div className="place">
          <MapPin size={14} />
          {e.location}
        </div>
        <div className="flex items-center flex-wrap gap-x-4 gap-y-2 actions">
          <ProofLink onClick={open} />
          <a href={e.url} target="_blank" rel="noreferrer">
            Fiche officielle <ArrowUpRight size={14} />
          </a>
        </div>
        <details className="about">
          <summary>Détails de l’activité</summary>
          <p>{e.description} Places disponibles inconnues.</p>
        </details>
      </div>
    </article>
  )
}
function Schedule({
  run,
  open,
}: {
  run: Mission
  open: (tab: string) => void
}) {
  const intent = run.intent
  if (!intent || !run.segments.length)
    return (
      <section className="panel problem">
        <AlertCircle size={25} />
        <h2>
          {run.status === 'clarification'
            ? 'Quelques précisions nécessaires'
            : run.status === 'unsupported'
              ? 'Demande hors périmètre'
              : run.status === 'incomplete'
                ? 'Aucun parcours complet'
                : 'Exécution interrompue'}
        </h2>
        <p>{run.message}</p>
        <button className="softButton" onClick={() => open('timeline')}>
          Consulter le détail <ArrowRight size={16} />
        </button>
      </section>
    )
  const walks = run.segments.filter((a) => a.type === 'trajet')
  const walking = walks.reduce((sum, w) => sum + minutes(w.start, w.end), 0)
  const end = run.segments.at(-1)!.end
  return (
    <section className="panel schedule">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h2>
          <CalendarDays size={21} />
          {day(intent.day)}
        </h2>
        {run.calendar_url && (
          <a download href={run.calendar_url} className="outline">
            <Download size={16} />
            Télécharger l’ICS
          </a>
        )}
      </header>
      <div className="pills">
        <span>
          <Clock3 />
          {intent.start.slice(0, 5)} – {intent.return_before ? 'avant ' : ''}
          {intent.end.slice(0, 5)}
        </span>
        <span>
          <Layers3 />
          {intent.goals.length} activité{intent.goals.length > 1 ? 's' : ''}
        </span>
        <span title="Marche avec marges de sécurité">
          <Footprints />
          {duration(walking)} à pied
        </span>
        <span className="total">Total · {run.total_cents} €</span>
      </div>
      <div className="itinerary">
        <div className="row anchor">
          <time>{intent.start.slice(0, 5)}</time>
          <i>
            <MapPin size={15} />
          </i>
          <b>Départ de Châtelet</b>
        </div>
        {run.segments.map((e, i) => {
          const next = run.segments[i + 1],
            pause = next ? minutes(e.end, next.start) : 0
          return e.type === 'trajet' ? (
            <div className="interlude" key={i}>
              <div className="row">
                <div />
                <i />
                <div className="travel">
                  <Footprints size={15} />
                  <span>Marche · {distance(e.distance_m)}</span>
                  <span className="dot" />
                  {duration(minutes(e.start, e.end))}
                </div>
              </div>
              {pause > 0 && (
                <div className="row">
                  <div />
                  <i />
                  <div className="travel">
                    <Coffee size={14} />
                    Temps libre · {duration(pause)}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="row stop" key={i}>
              <time>
                {clock(e.start)}
                <small>{clock(e.end)}</small>
              </time>
              <i>
                <span />
              </i>
              <EventCard e={e} open={() => open('proof')} />
            </div>
          )
        })}
        <div className="row anchor">
          <time>{clock(end)}</time>
          <i>
            <MapPin size={15} />
          </i>
          <b>Retour à Châtelet</b>
        </div>
      </div>
      <p className="info">
        <Check size={16} />
        Chaque marche inclut une marge de 5 min. Les horaires sont ceux de
        Paris. Les places ne sont pas garanties.
      </p>
      <details className="constraints">
        <summary>Contraintes comprises</summary>
        <p>
          Châtelet aller-retour à pied · {intent.goals.join(' puis ')} · gratuit
          · adultes · en présentiel · sans réservation obligatoire
          {intent.min_minutes
            ? ' · ' + intent.min_minutes + ' min minimum par activité'
            : ''}
          .
        </p>
      </details>
    </section>
  )
}

function App() {
  const [archiveId] = useState(() =>
    new URLSearchParams(location.search).get('mission'),
  )
  const [savedAt, setSavedAt] = useState('')
  const [cfg, setCfg] = useState<Config>()
  const [page, setPage] = useState<Page>('plan')
  const [tab, setTab] = useState('timeline')
  const [origin, setOrigin] = useState<Origin>('replay')
  const [mode, setMode] = useState<Mode>('standard')
  const [prompt, setPrompt] = useState('')
  const [menu, setMenu] = useState('')
  const [busy, setBusy] = useState(true)
  const [progress, setProgress] = useState<Mission>()
  const [runs, setRuns] = useState<Mission[]>([])
  const [error, setError] = useState('')
  const [original, setOriginal] = useState<MissionInput>()
  const [confirm, setConfirm] = useState<MissionInput>()
  const dialog = useRef<HTMLDialogElement>(null)
  const active = runs[0]
  const dirty =
    original &&
    (original.prompt !== prompt ||
      original.mode !== mode ||
      original.origin !== origin)
  async function launch(input: MissionInput, compare = false) {
    setBusy(true)
    setError('')
    setProgress(undefined)
    setMenu('')
    setConfirm(undefined)
    try {
      const r = await plan(input, setProgress)
      if (compare) setRuns((old) => [old[0], r])
      else {
        setOriginal(input)
        setRuns([r])
        setPage('plan')
      }
      setCfg(await config())
    } catch {
      setError(
        'Le service local ne répond pas ou la requête a été refusée. Vérifiez le serveur avant de réessayer.',
      )
    } finally {
      setBusy(false)
    }
  }
  useEffect(() => {
    if (archiveId !== null) {
      void archive(archiveId)
        .then(({ result, saved_at }) => {
          setRuns([result])
          setSavedAt(saved_at)
        })
        .catch(() => setError('Cette archive locale est indisponible.'))
        .finally(() => setBusy(false))
      return
    }
    void config()
      .then((c) => {
        setCfg(c)
        const prompt = c.examples[0].prompt
        setPrompt(prompt)
        void launch({ prompt, mode: 'standard', origin: 'replay' })
      })
      .catch(() => {
        setBusy(false)
        setError(
          'API locale indisponible. Démarrez CityFlow, puis actualisez la page.',
        )
      })
    const close = (e: PointerEvent) => {
      if (!(e.target as Element).closest('.popup')) setMenu('')
    }
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenu('')
    }
    document.addEventListener('pointerdown', close)
    document.addEventListener('keydown', esc)
    return () => {
      document.removeEventListener('pointerdown', close)
      document.removeEventListener('keydown', esc)
    }
  }, [archiveId])
  useEffect(() => {
    if (confirm) dialog.current?.showModal()
    else dialog.current?.close()
  }, [confirm])
  const nav = (p: Page) => {
    setMenu('')
    setPage(p)
    window.scrollTo(0, 0)
  }
  const open = (t: string) => {
    setTab(t)
    nav('trace')
  }
  const compare = () => {
    if (original) {
      const input: MissionInput = {
        ...original,
        mode: original.mode === 'standard' ? 'agentic' : 'standard',
      }
      if (input.origin === 'live') setConfirm(input)
      else void launch(input, true)
    }
  }
  const toggle = (s: string) => setMenu((x) => (x === s ? '' : s))
  return (
    <>
      <header className="top">
        <div className="wrap">
          <button className="logo" onClick={() => nav('plan')}>
            <img src="/mark.svg" alt="" />
            CityFlow
          </button>
          <nav>
            {pages
              .filter((p) => !archiveId || p.key !== 'compare')
              .map(({ key, label, Icon }) => (
                <button
                  key={key}
                  disabled={(!active && key !== 'plan') || busy}
                  className={page === key ? 'sel' : ''}
                  onClick={() =>
                    key === 'trace' ? open('timeline') : nav(key)
                  }
                >
                  <Icon size={17} />
                  {label}
                </button>
              ))}
          </nav>
          {archiveId !== null ? (
            <a className="outline headerAction" href="/">
              Nouvelle demande
            </a>
          ) : (
            <div className="popup headerAction">
              <button
                className="source"
                disabled={busy}
                onClick={() => toggle('source')}
                aria-expanded={menu === 'source'}
              >
                <i className={origin} />
                {origin === 'replay' ? 'Démo hors ligne' : 'En direct'}{' '}
                <ChevronDown size={15} />
              </button>
              {menu === 'source' && (
                <div className="popover right-0">
                  <button
                    onClick={() => {
                      setOrigin('replay')
                      setMenu('')
                      nav('plan')
                    }}
                  >
                    <Database />
                    <span>
                      Démo hors ligne
                      <small>Deux parcours enregistrés, sans crédits.</small>
                    </span>
                    {origin === 'replay' && <Check />}
                  </button>
                  <button
                    onClick={() => {
                      setOrigin('live')
                      setMenu('')
                      nav('plan')
                    }}
                  >
                    <Wifi />
                    <span>
                      En direct
                      <small>
                        {cfg?.services.nebius.ready
                          ? 'Accès local configuré. Crédits requis.'
                          : cfg?.services.nebius.reason || 'Connexion requise'}
                      </small>
                    </span>
                    {origin === 'live' && <Check />}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </header>
      <main className="wrap">
        {archiveId !== null && (
          <p className="notice">
            Archive personnelle · Consultation en lecture seule{' '}
            {savedAt && `· Enregistrée le ${new Date(savedAt).toLocaleString('fr-FR')}`}
          </p>
        )}
        {archiveId === null && active?.recording === 'saved' && (
          <a className="notice" href={'?mission=' + active.id}>
            Ouvrir la mission enregistrée
          </a>
        )}
        {active?.recording === 'failed' && (
          <p className="notice warn">
            Enregistrement local impossible. La mission reste consultable
            pendant cette session.
          </p>
        )}
        {archiveId === null && page === 'plan' && (
          <>
            <section className="hero">
              <img className="sky" src="/paris.svg" alt="" />
              <div className="compose">
                <h1>
                  Votre journée à Paris<span>.</span>
                </h1>
                <p className="subtitle">
                  Des sorties culturelles gratuites, à pied depuis Châtelet.
                </p>
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    if (!busy && prompt.trim().length > 2)
                      void launch({ prompt, origin, mode })
                  }}
                >
                  <textarea
                    aria-label="Votre demande"
                    placeholder="Décrivez votre sortie idéale, la date et vos horaires…"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    disabled={busy}
                    maxLength={900}
                  />
                  <div className="formbar">
                    <div className="selector" aria-label="Mode d’exécution">
                      {(['standard', 'agentic'] as const).map((m) => (
                        <button
                          key={m}
                          type="button"
                          disabled={busy}
                          className={mode === m ? 'sel' : ''}
                          onClick={() => setMode(m)}
                          aria-pressed={mode === m}
                          title={
                            m === 'standard'
                              ? 'Replis fixes'
                              : 'Expérimental · choix d’outils si nécessaire'
                          }
                        >
                          {m === 'standard' ? <Zap /> : <Bot />}
                          {modeName(m)}
                        </button>
                      ))}
                    </div>
                    <div className="popup examples">
                      <button
                        type="button"
                        disabled={busy}
                        aria-expanded={menu === 'example'}
                        onClick={() => toggle('example')}
                      >
                        <BookOpen />
                        Exemples
                        <ChevronDown />
                      </button>
                      {menu === 'example' && (
                        <div className="popover">
                          {cfg?.examples.map((item, i) => (
                            <button
                              type="button"
                              key={item.id}
                              onClick={() => {
                                setPrompt(item.prompt)
                                setMenu('')
                              }}
                            >
                              <CalendarDays />
                              <span>
                                {exampleNames[i]}
                                <small>
                                  {i
                                    ? '29 janvier 2027 · 17 h – 23 h 30'
                                    : '6 février 2027 · 9 h – 22 h'}
                                </small>
                              </span>
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                    <button
                      className="primary"
                      disabled={
                        busy ||
                        prompt.trim().length < 3 ||
                        (origin === 'live' && !cfg?.services.nebius.ready)
                      }
                    >
                      {busy ? <LoaderCircle className="spin" /> : <Sparkles />}
                      {busy ? 'En cours…' : 'Générer le programme'}
                    </button>
                  </div>
                </form>
              </div>
            </section>
            {origin === 'live' && (
              <div className="notice">
                <CircleDot />
                {cfg?.services.nebius.ready ? (
                  <>
                    En direct · Nebius configuré.
                    {cfg.services.nebius.remaining?.calls !== undefined &&
                      ` Jusqu’à ${cfg.services.nebius.remaining.calls} générations restantes.`}
                    {cfg.services.tavily.ready
                      ? cfg.services.tavily.remaining?.credits === undefined
                        ? ' Tavily configuré.'
                        : ` Jusqu’à ${cfg.services.tavily.remaining.credits} crédits Tavily restants.`
                      : ' Tavily indisponible.'}
                    {' N’indiquez aucune donnée privée.'}
                  </>
                ) : (
                  cfg?.services.nebius.reason +
                  ' Le rejeu hors ligne reste accessible.'
                )}
              </div>
            )}
            {origin === 'replay' &&
              cfg &&
              !cfg.examples.some((e) => e.prompt === prompt) && (
                <div className="notice">
                  <Database />
                  La démo rejoue les deux exemples enregistrés. Pour cette
                  demande personnalisée, sélectionnez « En direct ».
                </div>
              )}
            {dirty && active && !busy && (
              <div className="notice">
                <Orbit />
                Résultat précédent · {modeName(active.mode)} ·{' '}
                {active.origin === 'live' ? 'En direct' : 'Rejeu hors ligne'}.
                Générez pour appliquer les changements.
              </div>
            )}
          </>
        )}
        {error && (
          <div className="notice warn">
            <AlertCircle />
            {error}
          </div>
        )}
        {busy && (
          <section aria-live="polite" className="panel loading">
            <LoaderCircle className="spin" />
            <div>
              <h2>
                {progress?.steps.at(-1)?.label || 'Préparation du parcours'}
              </h2>
              <p>
                {progress
                  ? progress.steps.length +
                    ' étapes engagées · ' +
                    progress.tool_calls +
                    ' appels aux outils'
                  : 'Connexion au moteur local…'}
              </p>
            </div>
          </section>
        )}
        {active && page === 'plan' && !busy && (
          <div className="layout">
            <Schedule run={active} open={open} />
            <Overview run={active} open={open} archived={archiveId !== null} />
          </div>
        )}
        {active && page === 'trace' && (
          <Observability
            run={active}
            initial={tab}
            archived={archiveId !== null}
            diagnostic={cfg?.diagnostic}
          />
        )}
        {active && page === 'compare' && original && (
          <Compare
            prompt={original.prompt}
            runs={runs}
            start={compare}
            busy={busy}
          />
        )}
        <footer>
          <span>
            <MapPin size={14} /> Paris · Europe/Paris
          </span>
          <div>
            Données issues de{' '}
            <a href="https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/">
              Que Faire à Paris ? — Ville de Paris
            </a>{' '}
            (<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>)
            ·{' '}
            <a href="https://www.data.gouv.fr/datasets/bd-topo-r">
              IGN · BD TOPO®
            </a>{' '}
            ·{' '}
            <a href="https://www.data.gouv.fr/datasets/base-adresse-nationale">
              BAN via IGN
            </a>{' '}
            · <a href="/licenses.txt">Licences</a>
          </div>
        </footer>
      </main>
      <dialog ref={dialog} onClose={() => setConfirm(undefined)}>
        <Hourglass />
        <h2>Confirmer la comparaison</h2>
        <p>
          Cette action lance une autre mission en direct. Les plafonds de
          crédits et de requêtes s’appliquent à nouveau.
        </p>
        <div className="flex gap-2">
          <button className="outline" onClick={() => setConfirm(undefined)}>
            Annuler
          </button>
          <button
            className="primary"
            onClick={() => confirm && void launch(confirm, true)}
          >
            Continuer <ArrowRight size={16} />
          </button>
        </div>
      </dialog>
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
