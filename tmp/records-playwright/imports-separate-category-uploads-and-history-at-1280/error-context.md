# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: imports.spec.js >> separate category uploads and history at 1280
- Location: tests\imports.spec.js:4:3

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('table', { name: 'Bank statements records' }).getByText('Sample', { exact: true }).first()
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByRole('table', { name: 'Bank statements records' }).getByText('Sample', { exact: true }).first() with timeout 5000ms
  - waiting for getByRole('table', { name: 'Bank statements records' }).getByText('Sample', { exact: true }).first()

```

```yaml
- complementary:
  - text: Z Z-Reconcile Financial reconciliation WS
  - strong: Connected workspace
  - text: Uploaded datasets ⌄
  - navigation:
    - link "▥ Performance":
      - /url: /performance
    - link "⌂ Overview":
      - /url: /
    - link "⇄ Reconciliation":
      - /url: /reconciliation
    - link "↥ Data import":
      - /url: /imports
    - link "▤ Invoice intelligence":
      - /url: /invoices
    - link "✦ Finance copilot":
      - /url: /copilot
    - link "✓ Approval center":
      - /url: /approvals
    - link "◒ Risk & analytics":
      - /url: /risk
    - link "⚙ Rules & settings":
      - /url: /rules
    - link "◷ Automation":
      - /url: /automation
    - link "▥ Reports & audit":
      - /url: /reports
  - strong: Live updates with polling fallback
  - text: Ledger data refreshes automatically
- main:
  - paragraph: Workspace / Data import
  - heading "Data import" [level=1]
  - button "Search"
  - button "Notifications"
  - text: browser@example.test · admin
  - button "Sign out"
  - paragraph: Data import
  - heading "Records by category" [level=2]
  - paragraph: Browse imported records, filter results or upload a file.
  - navigation "Import categories":
    - link "Bank statements":
      - /url: /imports?category=bank_statements
    - link "Client invoices":
      - /url: /imports?category=client_invoices
    - link "Vendor invoices":
      - /url: /imports?category=vendor_invoices
    - link "Payroll":
      - /url: /imports?category=payroll
    - link "SaaS subscriptions":
      - /url: /imports?category=saas_subscriptions
    - link "Employee expenses":
      - /url: /imports?category=employee_expenses
  - region "Bank statements":
    - heading "Bank statements" [level=2]
    - paragraph: Bank transaction records
    - button "Choose file"
    - paragraph: or drop a CSV, XLSX or JSON file here
    - paragraph: Valid rows are saved immediately to Bank statements.
    - status: 1280statement.csv · 1 imported · 0 rejected
    - heading "Imported records" [level=3]
    - searchbox "Search Bank statements"
    - button "Search"
    - button "Reset"
    - group: Filters
    - table "Bank statements records":
      - rowgroup:
        - row "Date Description Reference Status Amount":
          - columnheader "Date"
          - columnheader "Description"
          - columnheader "Reference"
          - columnheader "Status"
          - columnheader "Amount"
      - rowgroup:
        - row "2026-12-17 Payment 50 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 50"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 49 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 49"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 48 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 48"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 47 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 47"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 46 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 46"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 45 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 45"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 44 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 44"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 43 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 43"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 42 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 42"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 41 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 41"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 40 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 40"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 39 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 39"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 38 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 38"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 37 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 37"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 36 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 36"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 35 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 35"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 34 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 34"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 33 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 33"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 32 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 32"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 31 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 31"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 30 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 30"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 29 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 29"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 28 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 28"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 27 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 27"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 26 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 26"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 25 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 25"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 24 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 24"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 23 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 23"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 22 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 22"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 21 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 21"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 20 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 20"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 19 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 19"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 18 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 18"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 17 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 17"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 16 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 16"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 15 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 15"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 14 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 14"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 13 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 13"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 12 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 12"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 11 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 11"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 10 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 10"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 9 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 9"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 8 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 8"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 7 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 7"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 6 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 6"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 5 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 5"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 4 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 4"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 3 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 3"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 2 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 2"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
        - row "2026-12-17 Payment 1 — unmatched 10.00 INR":
          - cell "2026-12-17"
          - cell "Payment 1"
          - cell "—"
          - cell "unmatched"
          - cell "10.00 INR"
    - group "/imports/bank_statements/records pages":
      - button "Previous" [disabled]
      - text: Page 1
      - button "Next"
    - heading "Import history" [level=3]
    - table:
      - rowgroup:
        - row "File Uploaded Imported Rejected Status":
          - columnheader "File"
          - columnheader "Uploaded"
          - columnheader "Imported"
          - columnheader "Rejected"
          - columnheader "Status"
      - rowgroup:
        - row "1280statement.csv 2026-12-17 07:03 UTC 1 0 completed":
          - cell "1280statement.csv"
          - cell "2026-12-17 07:03 UTC"
          - cell "1"
          - cell "0"
          - cell "completed"
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test'
  2  | 
  3  | for (const width of [1280, 360]) {
  4  |   test('separate category uploads and history at ' + width, async ({page}) => {
  5  |     await page.setViewportSize({width, height:820})
  6  |     await page.route('https://fonts.googleapis.com/**', route => route.abort())
  7  |     await page.goto('/imports')
  8  |     await page.getByLabel('Access key').fill('browser-only')
  9  |     await page.getByRole('button', {name:'Sign in'}).click()
  10 |     const categories = page.getByRole('navigation',{name:'Import categories'})
  11 |     const select = name => categories.getByText(name,{exact:true}).click()
  12 |     for (const name of ['Bank statements','Client invoices','Vendor invoices','SaaS subscriptions','Employee expenses','Payroll']) {
  13 |       await select(name)
  14 |       await expect(page.getByRole('heading',{name,exact:true})).toBeVisible()
  15 |     }
  16 |     const upload = async (name, contents) => {
  17 |       name = width + name
  18 |       await page.locator('input[type=file]').setInputFiles({name, mimeType:'text/csv', buffer:Buffer.from(contents)})
  19 |       await expect(page.getByText(name,{exact:true})).toBeVisible()
  20 |     }
  21 |     await upload('salary.csv','employee_name,pay_date,amount\nExample,2026-01-01,'+width)
  22 |     const payroll = page.getByRole('table', {name:'Payroll records'})
  23 |     await expect(payroll.getByText(width + '.00 INR', {exact:true})).toBeVisible()
  24 |     await page.getByLabel('Search Payroll').fill('missing employee')
  25 |     await page.getByRole('button', {name:'Search',exact:true}).last().click()
  26 |     await expect(page.getByText(/No matching records/)).toBeVisible()
  27 |     await page.getByLabel('Search Payroll').fill('example')
  28 |     await page.locator('.ledger summary').click()
  29 |     await page.locator('input[name=min_amount]').fill(String(width))
  30 |     await page.locator('input[name=max_amount]').fill(String(width))
  31 |     await page.getByText('Apply filters').click()
  32 |     await expect(payroll.locator('tbody tr')).toHaveCount(1)
  33 |     await page.locator('.ledger').getByText('Reset').click()
  34 |     await expect(page.getByLabel('Search Payroll')).toHaveValue('')
  35 |     await select('Vendor invoices')
  36 |     await expect(page.getByText('No files imported in Vendor invoices yet.')).toBeVisible()
  37 |     await select('Bank statements')
  38 |     await upload('statement.csv','description,date,amount\nSample,2026-01-01,'+width)
> 39 |     await expect(page.getByRole('table',{name:'Bank statements records'}).getByText('Sample',{exact:true}).first()).toBeVisible()
     |                                                                                                                     ^ Error: expect(locator).toBeVisible() failed
  40 |     await expect(page.getByText(width+'salary.csv',{exact:true})).toHaveCount(0)
  41 |     await select('Payroll')
  42 |     await expect(page.getByText(width+'salary.csv',{exact:true}).first()).toBeVisible()
  43 |     await expect(page.getByText(width+'statement.csv',{exact:true})).toHaveCount(0)
  44 |     expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  45 |   })
  46 | }
  47 | 
```