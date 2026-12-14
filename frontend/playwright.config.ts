import { existsSync, mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { defineConfig } from '@playwright/test'

const port = 8766
const venvPython = resolve(
  '../backend/.venv',
  process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
)
const python = process.env.SAFERIDE_PYTHON ?? (existsSync(venvPython) ? venvPython : 'python')

// A throwaway data directory per run, so browser tests never touch real records.
// Workers re-read this file and inherit the variable, so only one directory is made.
process.env.SAFERIDE_E2E_DIR ??= mkdtempSync(join(tmpdir(), 'saferide-e2e-'))

export default defineConfig({
  testDir: './e2e',
  timeout: 90_000,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1280, height: 800 } } },
    { name: 'tablet', use: { viewport: { width: 820, height: 1180 }, hasTouch: true } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 }, hasTouch: true } },
  ],
  webServer: {
    command: `"${python}" -m saferide.main --port ${port}`,
    cwd: '../backend',
    url: `http://127.0.0.1:${port}/api/health`,
    reuseExistingServer: false,
    env: { SAFERIDE_DATA_DIR: process.env.SAFERIDE_E2E_DIR },
  },
})
