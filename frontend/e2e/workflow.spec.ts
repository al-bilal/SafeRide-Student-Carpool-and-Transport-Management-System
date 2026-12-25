import { expect, test, type Browser, type Page } from '@playwright/test'

const PASSWORD = 'Password123'

/** Unique people per viewport project and repeat, because every run shares one server. */
function cast() {
  const { project, repeatEachIndex } = test.info()
  const n = { desktop: 1, tablet: 2, mobile: 3 }[project.name] ?? 4
  const tag = `${n}${repeatEachIndex}`
  const word = `${['One', 'Two', 'Three', 'Four'][n - 1]}${'x'.repeat(repeatEachIndex)}`
  return {
    driver: { name: `Driver ${word}`, email: `driver${tag}@uol.edu.pk`, id: `UOL-D${tag}` },
    passenger: { name: `Rider ${word}`, email: `rider${tag}@uol.edu.pk`, id: `UOL-P${tag}` },
    plate: `LEA-${tag}34`,
    origin: `Johar Town Block ${word}.`,
    tomorrow: new Date(Date.now() + 86_400_000).toLocaleDateString('en-CA'),
  }
}

async function newPage(browser: Browser, problems: string[]): Promise<Page> {
  const { viewport, baseURL, hasTouch } = test.info().project.use
  const context = await browser.newContext({ viewport, baseURL, hasTouch })
  const page = await context.newPage()
  page.on('pageerror', (error) => problems.push(error.message))
  return page
}

async function register(page: Page, role: 'driver' | 'passenger', who: { name: string; email: string; id: string }) {
  await page.goto('/register')
  await page.getByRole('link', { name: role === 'driver' ? /I have a car/ : /I need a ride/ }).click()
  await page.getByLabel('Full name').fill(who.name)
  await page.getByLabel('University email').fill(who.email)
  await page.getByLabel('Student ID').fill(who.id)
  await page.getByLabel('Mobile number').fill('0300 1234567')
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
  await page.getByLabel('Confirm password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(new RegExp(`/${role}$`))
}

async function logOut(page: Page) {
  await page.getByRole('button', { name: 'Profile menu' }).click()
  await page.getByRole('menuitem', { name: 'Log out' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('empty seats')
}

async function logIn(page: Page, email: string, password = PASSWORD) {
  await page.goto('/login')
  await page.getByLabel('University email').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page).toHaveURL(/\/(driver|passenger)(\/|$)/)
}

async function noSidewaysScroll(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `sideways scroll on ${page.url()}`).toBeLessThanOrEqual(0)
}

test('driver publishes, passenger books, driver approves, everything updates', async ({ browser }) => {
  const who = cast()
  const problems: string[] = []
  const driver = await newPage(browser, problems)
  const passenger = await newPage(browser, problems)

  await test.step('driver registers, logs out and logs in', async () => {
    await register(driver, 'driver', who.driver)
    await logOut(driver)
    await logIn(driver, who.driver.email)
  })

  await test.step('driver registers a vehicle', async () => {
    await driver.goto('/driver/vehicles/new')
    await driver.getByLabel('Make').fill('Toyota')
    await driver.getByLabel('Model').fill('Corolla')
    await driver.getByLabel('Registration number').fill(who.plate)
    await driver.getByLabel('Color').fill('White')
    await driver.getByRole('button', { name: 'Add vehicle' }).click()
    await expect(driver.getByText(who.plate)).toBeVisible()
  })

  await test.step('driver publishes a ride', async () => {
    await driver.goto('/driver/rides/new')
    await driver.getByLabel('Departure', { exact: true }).fill(who.origin)
    await driver.getByLabel('Destination').fill('University of Lahore')
    await driver.getByLabel('Travel date').fill(who.tomorrow)
    await driver.getByLabel('Departure time').fill('07:45')
    await driver.getByLabel('Estimated fuel expense (Rs.)').fill('1200')
    await driver.getByRole('button', { name: 'Publish ride' }).click()
    await expect(driver.getByRole('heading', { name: 'Ride details' })).toBeVisible()
    await expect(driver.getByText('3 of 3 seats free')).toBeVisible()
  })

  await test.step('passenger registers, searches and requests a seat', async () => {
    await register(passenger, 'passenger', who.passenger)
    await passenger.getByLabel('From').fill(who.origin.toLowerCase())
    await passenger.getByRole('button', { name: 'Search' }).click()
    await expect(passenger.getByText('1 ride found')).toBeVisible()
    await noSidewaysScroll(passenger)
    await passenger.getByRole('link', { name: /View ride from/ }).click()
    await expect(passenger.getByText('Your estimated share').locator('..')).toContainText('Rs. 600')
    await passenger.getByRole('button', { name: 'Request 1 seat' }).click()
    await expect(passenger.getByText('Request sent').first()).toBeVisible()
    await expect(passenger.getByRole('heading', { name: 'Waiting for the driver to answer' })).toBeVisible()
  })

  await test.step('driver accepts; seats and expenses update', async () => {
    await driver.goto('/driver/requests')
    await noSidewaysScroll(driver)
    await driver.getByRole('button', { name: `Accept ${who.passenger.name}` }).click()
    await expect(driver.getByText('No requests waiting')).toBeVisible()
    await driver.goto('/driver/rides')
    await expect(driver.getByText('2 of 3 seats free')).toBeVisible()
    await driver.getByRole('link', { name: /View ride from/ }).click()
    await expect(driver.getByText('Each passenger seat pays').locator('..')).toContainText('Rs. 600')
    await noSidewaysScroll(driver)
  })

  await test.step('passenger sees the confirmed ride', async () => {
    await passenger.goto('/passenger')
    await expect(passenger.getByText('Your next journey')).toBeVisible()
    await expect(passenger.getByRole('article')).toContainText('Accepted')
    await expect(passenger.getByRole('article')).toContainText('Rs. 600')
    await noSidewaysScroll(passenger)
  })

  await test.step('records survive a reload', async () => {
    await passenger.reload()
    await expect(passenger.getByRole('article')).toContainText(who.origin)
  })

  expect(problems).toEqual([])
})

test('editing, cancelling, rejecting and account actions work', async ({ browser }) => {
  const who = cast()
  const problems: string[] = []
  const driver = await newPage(browser, problems)
  const passenger = await newPage(browser, problems)
  await logIn(driver, who.driver.email)
  await logIn(passenger, who.passenger.email)

  await test.step('passenger cancels the confirmed booking and the seat returns', async () => {
    await passenger.goto('/passenger/bookings')
    await passenger.getByRole('button', { name: 'Cancel booking' }).click()
    await passenger.getByRole('dialog').getByRole('button', { name: 'Cancel booking' }).click()
    await expect(passenger.getByText('Booking cancelled.')).toBeVisible()
    await driver.goto('/driver/rides')
    await expect(driver.getByText('3 of 3 seats free')).toBeVisible()
  })

  await test.step('driver edits the ride and the vehicle', async () => {
    await driver.getByRole('link', { name: /View ride from/ }).click()
    await driver.getByRole('link', { name: 'Edit ride' }).click()
    await driver.getByLabel('Estimated fuel expense (Rs.)').fill('900')
    await driver.getByRole('button', { name: 'Save changes' }).click()
    await expect(driver.getByText('Fuel estimate Rs. 900.')).toBeVisible()
    await driver.goto('/driver/vehicles')
    await driver.getByRole('link', { name: `Edit ${who.plate}` }).click()
    await driver.getByLabel('Color').fill('Black')
    await driver.getByRole('button', { name: 'Save changes' }).click()
    await expect(driver.getByText('Black Toyota Corolla')).toBeVisible()
  })

  await test.step('driver rejects a new request', async () => {
    await passenger.goto(`/passenger/results?departure=${encodeURIComponent(who.origin)}`)
    await passenger.getByRole('link', { name: /View ride from/ }).click()
    await passenger.getByRole('button', { name: 'Request 1 seat' }).click()
    await driver.goto('/driver/requests')
    await driver.getByRole('button', { name: `Reject ${who.passenger.name}` }).click()
    await driver.getByRole('dialog').getByRole('button', { name: 'Decline request' }).click()
    await expect(driver.getByText('No requests waiting')).toBeVisible()
    await passenger.goto('/passenger/history')
    await expect(passenger.getByText('Rejected')).toBeVisible()
  })

  await test.step('driver cancels the ride, then can remove the vehicle', async () => {
    await driver.goto('/driver/rides')
    await driver.getByRole('link', { name: /View ride from/ }).click()
    await driver.getByRole('button', { name: 'Cancel ride' }).click()
    await driver.getByRole('dialog').getByRole('button', { name: 'Cancel ride' }).click()
    await expect(driver.getByText('Cancelled', { exact: true }).first()).toBeVisible()
    await driver.goto('/driver/vehicles')
    await driver.getByRole('button', { name: `Remove ${who.plate}` }).click()
    await driver.getByRole('dialog').getByRole('button', { name: 'Remove vehicle' }).click()
    await expect(driver.getByText('No vehicles yet')).toBeVisible()
  })

  await test.step('notifications, profile and password', async () => {
    await passenger.goto('/passenger/notifications')
    await passenger.getByRole('button', { name: 'Mark all as read' }).click()
    await expect(passenger.getByRole('link', { name: 'Notifications', exact: true })).toBeVisible()
    await passenger.goto('/passenger/profile')
    await passenger.getByLabel('Full name').fill(`${who.passenger.name} Edited`)
    await passenger.getByRole('button', { name: 'Save profile' }).click()
    await expect(passenger.getByText('Profile saved.')).toBeVisible()
    await passenger.getByLabel('Current password').fill(PASSWORD)
    await passenger.getByLabel('New password').fill('Changed123')
    await passenger.getByRole('button', { name: 'Change password' }).click()
    await expect(passenger.getByRole('heading', { name: 'Log in' })).toBeVisible()
    await logIn(passenger, who.passenger.email, 'Changed123')
  })

  expect(problems).toEqual([])
})

test('every section is reachable and fits the screen', async ({ browser }) => {
  const who = cast()
  const problems: string[] = []
  const page = await newPage(browser, problems)

  for (const path of ['/', '/about', '/how-it-works', '/login', '/register', '/register/driver', '/missing']) {
    await page.goto(path)
    await expect(page.getByRole('heading').first()).toBeVisible()
    await noSidewaysScroll(page)
  }

  await logIn(page, who.driver.email)
  const sections = [
    'My rides', 'Publish a ride', 'Booking requests', 'Confirmed passengers',
    'Upcoming trips', 'Ride history', 'Expenses', 'Vehicles', 'Dashboard',
  ]
  const narrow = (page.viewportSize()?.width ?? 0) < 1024
  for (const section of sections) {
    if (narrow) await page.getByRole('button', { name: 'More' }).click()
    const scope = narrow ? page.getByRole('dialog') : page.locator('aside')
    await scope.getByRole('link', { name: section, exact: true }).click()
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await noSidewaysScroll(page)
  }
  expect(problems).toEqual([])
})
