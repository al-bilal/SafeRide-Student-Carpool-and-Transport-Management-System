// Captures documentation screenshots from a running SafeRide that has demo data.
//   python -m saferide.seed --data-dir <dir>
//   SAFERIDE_DATA_DIR=<dir> python -m saferide.main --port 8765
//   node e2e/screenshots.mjs http://127.0.0.1:8765 ../docs/screenshots
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { chromium } from '@playwright/test'

const base = process.argv[2] ?? 'http://127.0.0.1:8000'
const out = process.argv[3] ?? '../docs/screenshots'
mkdirSync(out, { recursive: true })

const browser = await chromium.launch()
const problems = []

async function session(viewport, email) {
  const context = await browser.newContext({ viewport, reducedMotion: 'reduce' })
  const page = await context.newPage()
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().includes('401')) problems.push(`${page.url()} ${m.text()}`)
  })
  page.on('pageerror', (e) => problems.push(`${page.url()} ${e.message}`))
  if (email) {
    await page.goto(`${base}/login`)
    await page.getByLabel('University email').fill(email)
    await page.getByLabel('Password').fill('SafeRide123')
    await page.getByRole('button', { name: 'Log in' }).click()
    await page.waitForURL(/\/(driver|passenger)$/)
  }
  return { context, page }
}

async function shot(page, path, name, fullPage = true) {
  if (path) await page.goto(base + path)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(500)
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  if (overflow > 0) problems.push(`${name}: page scrolls sideways by ${overflow}px`)
  // Grow the window to the page height so fixed navigation stays where a user sees it.
  const viewport = page.viewportSize()
  if (fullPage) {
    const height = await page.evaluate(() => document.documentElement.scrollHeight)
    await page.setViewportSize({ width: viewport.width, height: Math.max(height, viewport.height) })
    await page.waitForTimeout(150)
  }
  await page.screenshot({ path: join(out, `${name}.png`) })
  await page.setViewportSize(viewport)
}

const desktop = { width: 1280, height: 860 }
const mobile = { width: 390, height: 844 }

for (const [size, viewport] of [['desktop', desktop], ['mobile', mobile]]) {
  const visitor = await session(viewport)
  await shot(visitor.page, '/', `${size}-landing`)
  await shot(visitor.page, '/how-it-works', `${size}-how-it-works`)
  await shot(visitor.page, '/register', `${size}-role-selection`)
  await shot(visitor.page, '/register/driver', `${size}-register`)
  await shot(visitor.page, '/login', `${size}-login`)
  await visitor.context.close()

  const driver = await session(viewport, 'ali.raza@uol.edu.pk')
  for (const [path, name] of [
    ['/driver', 'dashboard'],
    ['/driver/rides', 'my-rides'],
    ['/driver/rides/new', 'publish'],
    ['/driver/requests', 'requests'],
    ['/driver/passengers', 'passengers'],
    ['/driver/upcoming', 'upcoming'],
    ['/driver/expenses', 'expenses'],
    ['/driver/vehicles', 'vehicles'],
    ['/driver/profile', 'profile'],
  ]) {
    await shot(driver.page, path, `${size}-driver-${name}`)
  }
  await driver.page.goto(`${base}/driver/upcoming`)
  await driver.page.getByRole('link', { name: 'Open ride' }).first().click()
  await shot(driver.page, null, `${size}-driver-ride-details`)
  await driver.context.close()

  const rider = await session(viewport, 'sara.khan@uol.edu.pk')
  for (const [path, name] of [
    ['/passenger', 'dashboard'],
    ['/passenger/find', 'find'],
    ['/passenger/results', 'results'],
    ['/passenger/bookings', 'bookings'],
    ['/passenger/history', 'history'],
    ['/passenger/expenses', 'expenses'],
    ['/passenger/notifications', 'notifications'],
  ]) {
    await shot(rider.page, path, `${size}-passenger-${name}`)
  }
  await rider.page.goto(`${base}/passenger/results?destination=COMSATS`)
  await rider.page.getByRole('link', { name: /View ride from/ }).first().click()
  await shot(rider.page, null, `${size}-passenger-ride-details`)
  await rider.context.close()
}

await browser.close()
console.log(problems.length ? problems.join('\n') : 'No console errors or horizontal overflow.')
