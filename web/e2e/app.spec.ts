import { readFile } from 'node:fs/promises'
import { expect, test as base, type Page } from '@playwright/test'
import type { MissionInput } from '../src/api'

const test = base.extend<{ missions: MissionInput[] }>({
  missions: [
    async ({ page }, use) => {
      const submitted: MissionInput[] = []
      // Exercise the real HTTP service, but never let a UI regression start a live job.
      await page.route('**/api/missions', async (route) => {
        const input: MissionInput = route.request().postDataJSON()
        submitted.push(input)
        if (input.origin !== 'replay') {
          await route.abort()
          return
        }
        await route.continue()
      })
      await use(submitted)
      expect(submitted.every((input) => input.origin === 'replay')).toBe(true)
    },
    { auto: true },
  ],
})

const downloadLink = (page: Page) =>
  page.getByRole('link', { name: /Télécharger.*ICS/i })
const generate = (page: Page) =>
  page.getByRole('button', { name: 'Générer le programme' })

test.beforeEach(async ({ page }) => {
  await page.goto('/')
  await expect(
    page.getByRole('heading', { name: /6 février 2027/i }),
  ).toBeVisible()
  await expect(generate(page)).toBeEnabled()
})

test('the first demo produces a sourced walk and downloads its five calendar entries', async ({
  page,
  missions,
}) => {
  expect(missions).toHaveLength(1)
  expect(missions[0]).toMatchObject({ origin: 'replay', mode: 'standard' })
  await expect(page.getByRole('article')).toHaveCount(2)
  await expect(
    page.getByRole('heading', { name: /Café littéraire/ }),
  ).toBeVisible()
  await expect(
    page.getByRole('heading', { name: 'Une journée à Versailles' }),
  ).toBeVisible()
  await expect(page.getByText('Départ de Châtelet')).toBeVisible()
  await expect(page.getByText('Retour à Châtelet')).toBeVisible()
  await expect(page.getByText('Total · 0 €')).toBeVisible()
  const links = page.getByRole('link', { name: 'Fiche officielle' })
  await expect(links).toHaveCount(2)
  for (const link of await links.all()) {
    await expect(link).toHaveAttribute(
      'href',
      /^https:\/\/www\.paris\.fr\/evenements\//,
    )
  }
  const downloading = page.waitForEvent('download')
  await downloadLink(page).click()
  const download = await downloading
  expect(download.suggestedFilename()).toBe('cityflow-2027-02-06.ics')
  const calendar = (await readFile(await download.path(), 'utf8')).replace(
    /\r?\n[ \t]/g,
    '',
  )
  expect(calendar).toContain('BEGIN:VCALENDAR')
  expect(calendar).toContain('TZID:Europe/Paris')
  expect(calendar.match(/^BEGIN:VEVENT/gm)).toHaveLength(5)
  expect(calendar.match(/^END:VEVENT/gm)).toHaveLength(5)
  expect(new Set(calendar.match(/^UID:.+/gm)).size).toBe(5)
  expect(calendar).toContain('DTSTART;TZID=Europe/Paris:20270206T110000')
  expect(calendar).toContain('DTEND;TZID=Europe/Paris:20270206T173000')
  expect(calendar).toContain('SUMMARY:Une journée à Versailles')
  expect(calendar.trim().endsWith('END:VCALENDAR')).toBe(true)
})

test('inspect source evidence, unknown capacity and the actual tool trace', async ({
  page,
  missions,
}) => {
  await page.getByRole('button', { name: 'Séance vérifiée' }).first().click()
  await expect(
    page.getByRole('heading', { name: 'Observabilité' }),
  ).toBeVisible()
  await expect(
    page.getByText('Date et heures locales', { exact: true }),
  ).toHaveCount(2)
  await expect(
    page.getByText('Places disponibles', { exact: true }),
  ).toHaveCount(2)
  await expect(page.getByText('Inconnu', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('Capture historique')).toBeVisible()
  await page.getByRole('button', { name: 'Outils', exact: true }).click()
  await page
    .getByText('Recherche dans Paris Data', { exact: true })
    .first()
    .click()
  await expect(
    page.getByText('search_events', { exact: true }).first(),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Chronologie' }).click()
  await expect(
    page.getByText('Compréhension de la demande', { exact: true }),
  ).toBeVisible()
  expect(missions).toHaveLength(1)
})

test('changing the example and opening comparison wait for explicit execution', async ({
  page,
  missions,
}) => {
  await page.getByRole('button', { name: 'Exemples' }).click()
  await page.getByRole('button', { name: /Un concert en soirée/ }).click()
  const input = page.getByRole('textbox', { name: 'Votre demande' })
  await expect(input).toHaveValue(/29 janvier 2027/)
  await expect(page.getByText(/Résultat précédent/)).toBeVisible()
  expect(missions).toHaveLength(1)
  await generate(page).click()
  await expect(
    page.getByRole('heading', { name: /29 janvier 2027/i }),
  ).toBeVisible()
  await expect(page.getByRole('article')).toHaveCount(1)
  await expect(
    page.getByRole('heading', { name: 'Auditions 26-27' }),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Comparer', exact: true }).click()
  const launch = page.getByRole('button', { name: 'Lancer en mode Agentique' })
  await expect(launch).toBeVisible()
  expect(missions).toHaveLength(2)
  await launch.click()
  await expect(
    page.getByText('Contraintes respectées', { exact: true }),
  ).toHaveCount(2)
  await expect(page.getByText('Auditions 26-27', { exact: true })).toHaveCount(
    2,
  )
  expect(missions).toHaveLength(3)
  expect(missions[2]).toEqual({ ...missions[1], mode: 'agentic' })
  await page.getByRole('button', { name: 'Planificateur' }).click()
  await page.getByRole('button', { name: 'Comparer', exact: true }).click()
  await expect(launch).toHaveCount(0)
  expect(missions).toHaveLength(3)
})

test('a custom offline prompt cannot reuse the previous plan or calendar', async ({
  page,
  missions,
}) => {
  await page
    .getByRole('textbox', { name: 'Votre demande' })
    .fill('Demain, je veux un concert entre 14 h et 21 h.')
  await expect(page.getByText(/La démo rejoue les deux exemples/)).toBeVisible()
  await generate(page).click()
  await expect(
    page.getByRole('heading', { name: 'Quelques précisions nécessaires' }),
  ).toBeVisible()
  await expect(page.getByText(/Le mode démo rejoue uniquement/)).toBeVisible()
  await expect(downloadLink(page)).toHaveCount(0)
  await expect(page.getByRole('article')).toHaveCount(0)
  expect(missions).toHaveLength(2)
})

test.describe('mobile layout', () => {
  test.use({
    viewport: { width: 375, height: 812 },
    hasTouch: true,
    isMobile: true,
  })
  test('the schedule, evidence and comparison fit the viewport', async ({
    page,
  }) => {
    const fits = async () => {
      await page.evaluate(() => document.fonts.ready)
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(375)
    }
    await fits()
    await expect(downloadLink(page)).toBeVisible()
    await page.getByRole('button', { name: 'Séance vérifiée' }).first().click()
    await expect(page.getByText('Capture historique')).toBeVisible()
    await fits()
    await page.getByRole('button', { name: 'Comparer', exact: true }).click()
    await expect(
      page.getByRole('button', { name: 'Lancer en mode Agentique' }),
    ).toBeVisible()
    await fits()
  })
})

test('inspect the isolated Tavily diagnostic without spending credits', async ({
  page,
  missions,
}) => {
  await page.getByRole('button', { name: 'Observabilité' }).click()
  await page.getByText('Choix d’outil enregistré').click()
  await expect(
    page.getByText(/0 horaire supplémentaire confirmé/),
  ).toBeVisible()
  await expect(page.getByText('search_official · exposition')).toBeVisible()
  expect(missions).toHaveLength(1)
})

test('live mode reads backend eligibility without submitting a live mission', async ({
  page,
  missions,
}) => {
  await page
    .getByRole('button', { name: 'Démo hors ligne', exact: true })
    .click()
  await page.getByRole('button', { name: /En direct/ }).click()
  await expect(
    page.getByRole('button', { name: 'En direct', exact: true }),
  ).toBeVisible()
  await expect(generate(page)).toBeDisabled()
  expect(missions).toHaveLength(1)
})

for (const width of [390, 1440]) {
  test(`archived and normal header actions share the right edge at ${width}px`, async ({
    page,
    missions,
  }) => {
    await page.setViewportSize({ width, height: 900 })
    const rightEdge = async (selector: string) =>
      page.locator(selector).evaluate((el) => el.getBoundingClientRect().right)
    const normalEdge = await rightEdge('.source')
    expect(Math.abs(normalEdge - (await rightEdge('.top .wrap')))).toBeLessThan(
      2,
    )
    await expect(
      page.getByText('Rejeu hors ligne', { exact: true }),
    ).toBeVisible()
    const trace = JSON.parse(
      await readFile('../validation/phase1.1/E-agentic/trace.json', 'utf8'),
    )
    await page.route('**/api/archives/' + trace.id, (route) =>
      route.fulfill({
        json: {
          saved_at: '2026-12-27T09:00:00Z',
          result: trace,
        },
      }),
    )
    const before = missions.length
    await page.goto('/?mission=' + trace.id)
    const link = page.getByRole('link', { name: 'Nouvelle demande' })
    await expect(
      page.getByText(/Archive personnelle.*lecture seule/i),
    ).toBeVisible()
    await expect(
      page.getByText('Exécution originale en direct', { exact: true }),
    ).toBeVisible()
    expect(Math.abs((await rightEdge('.top a')) - normalEdge)).toBeLessThan(2)
    await expect(link).toHaveCSS('border-top-style', 'solid')
    await page
      .getByRole('button', { name: 'Observabilité', exact: true })
      .click()
    await expect(page.locator('.pageTitle')).toContainText(
      'Exécution originale en direct',
    )
    await expect(generate(page)).toHaveCount(0)
    expect(missions).toHaveLength(before)
  })
}
