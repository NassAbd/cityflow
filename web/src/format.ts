import type { Mission } from './api'
export function day(iso: string, short = false) {
  const s = new Date(iso.slice(0, 10) + 'T12:00:00+01:00').toLocaleDateString(
    'fr-FR',
    {
      weekday: short ? undefined : 'long',
      day: 'numeric',
      month: short ? 'short' : 'long',
      year: 'numeric',
      timeZone: 'Europe/Paris',
    },
  )
  return s[0].toUpperCase() + s.slice(1)
}
export const clock = (iso: string) => iso.slice(11, 16)
export const elapsed = (ms: number) =>
  ms < 1000 ? ms + ' ms' : (ms / 1000).toFixed(2).replace('.', ',') + ' s'
export const minutes = (a: string, b: string) =>
  Math.round((Date.parse(b) - Date.parse(a)) / 60000)
export const duration = (m: number) =>
  m < 60
    ? m + ' min'
    : Math.floor(m / 60) +
      ' h' +
      (m % 60 ? ' ' + String(m % 60).padStart(2, '0') : '')
export const distance = (m: number) =>
  m < 1000
    ? Math.round(m) + ' m'
    : (m / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 }) + ' km'
export const cost = (amount: number) =>
  (amount
    ? amount.toLocaleString('fr-FR', { maximumFractionDigits: 7 })
    : '0') + ' $'
export const modeName = (m: Mission['mode']) =>
  m === 'standard' ? 'Standard' : 'Agentique'
export const statusName = {
  success: 'Terminée',
  running: 'En cours',
  unsupported: 'Hors périmètre',
  clarification: 'À préciser',
  incomplete: 'Incomplète',
  error: 'Erreur',
  blocked: 'Suspendue',
}
export const proofName = {
  Verified: 'Vérifié',
  Unknown: 'Inconnu',
  Contradicted: 'Contradiction',
}
