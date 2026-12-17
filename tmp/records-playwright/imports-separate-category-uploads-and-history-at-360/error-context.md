# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: imports.spec.js >> separate category uploads and history at 360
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
  - button "Menu": ☰
  - paragraph: Workspace / Data import
  - heading "Data import" [level=1]
  - button "Search"
  - button "Notifications"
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
    - status: 360statement.csv · 1 imported · 0 rejected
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
        - row "Date 2026-12-17 Description Payment 50 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 50"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 49 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 49"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 48 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 48"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 47 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 47"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 46 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 46"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 45 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 45"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 44 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 44"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 43 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 43"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 42 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 42"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 41 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 41"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 40 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 40"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 39 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 39"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 38 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 38"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 37 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 37"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 36 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 36"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 35 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 35"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 34 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 34"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 33 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 33"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 32 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 32"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 31 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 31"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 30 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 30"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 29 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 29"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 28 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 28"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 27 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 27"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 26 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 26"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 25 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 25"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 24 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 24"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 23 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 23"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 22 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 22"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 21 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 21"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 20 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 20"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 19 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 19"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 18 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 18"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 17 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 17"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 16 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 16"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 15 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 15"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 14 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 14"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 13 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 13"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 12 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 12"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 11 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 11"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 10 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 10"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 9 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 9"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 8 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 8"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 7 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 7"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 6 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 6"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 5 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 5"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 4 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 4"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 3 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 3"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 2 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 2"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
        - row "Date 2026-12-17 Description Payment 1 Reference — Status unmatched Amount 10.00 INR":
          - cell "Date 2026-12-17"
          - cell "Description Payment 1"
          - cell "Reference —"
          - cell "Status unmatched"
          - cell "Amount 10.00 INR"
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
        - row "File 360statement.csv Uploaded 2026-12-17 07:04 UTC Imported 1 Rejected 0 Status completed":
          - cell "File 360statement.csv"
          - cell "Uploaded 2026-12-17 07:04 UTC"
          - cell "Imported 1"
          - cell "Rejected 0"
          - cell "Status completed"
        - row "File 1280statement.csv Uploaded 2026-12-17 07:03 UTC Imported 1 Rejected 0 Status completed":
          - cell "File 1280statement.csv"
          - cell "Uploaded 2026-12-17 07:03 UTC"
          - cell "Imported 1"
          - cell "Rejected 0"
          - cell "Status completed"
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