import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

export default defineConfig({
  testDir: './tests',
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:5187', channel: process.env.TEST_BROWSER || 'chrome' },
  webServer: [
    { command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5187 --strictPort',
      env: { VITE_API_URL: 'http://127.0.0.1:8197/api' }, url: 'http://127.0.0.1:5187' },
    { command: (existsSync('../backend/.venv/Scripts/python.exe') ? '"' + resolve('../backend/.venv/Scripts/python.exe') + '"' : 'python') + ' -B ../backend/tests/browser_server.py',
      url: 'http://127.0.0.1:8197/api/health' }
  ]
})
