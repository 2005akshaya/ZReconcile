import { test, expect } from '@playwright/test'

for (const width of [1280, 360]) {
  test('separate category uploads and history at ' + width, async ({page}) => {
    await page.setViewportSize({width, height:820})
    await page.route('https://fonts.googleapis.com/**', route => route.abort())
    await page.goto('/imports')
    await page.getByLabel('Access key').fill('browser-only')
    await page.getByRole('button', {name:'Sign in'}).click()
    const categories = page.getByRole('navigation',{name:'Import categories'})
    const select = async name => {
      await categories.getByText(name,{exact:true}).click()
      await expect(page.getByRole('heading',{name,exact:true})).toBeVisible()
    }
    for (const name of ['Bank statements','Client invoices','Vendor invoices','SaaS subscriptions','Employee expenses','Payroll']) {
      await select(name)
    }
    const upload = async (name, contents) => {
      name = width + name
      await page.locator('input[type=file]').setInputFiles({name, mimeType:'text/csv', buffer:Buffer.from(contents)})
      await expect(page.getByText(name,{exact:true})).toBeVisible()
    }
    await upload('salary.csv','employee_name,pay_date,amount\nExample,2026-01-01,'+width)
    const payroll = page.getByRole('table', {name:'Payroll records'})
    await expect(payroll.getByText(width + '.00 INR', {exact:true})).toBeVisible()
    await page.getByLabel('Search Payroll').fill('missing employee')
    await page.getByRole('button', {name:'Search',exact:true}).last().click()
    await expect(page.getByText(/No matching records/)).toBeVisible()
    await page.getByLabel('Search Payroll').fill('example')
    await page.locator('.ledger summary').click()
    await page.locator('input[name=min_amount]').fill(String(width))
    await page.locator('input[name=max_amount]').fill(String(width))
    await page.getByText('Apply filters').click()
    await expect(payroll.locator('tbody tr')).toHaveCount(1)
    await page.locator('.ledger').getByText('Reset').click()
    await expect(page.getByLabel('Search Payroll')).toHaveValue('')
    await select('Vendor invoices')
    await expect(page.getByText('No files imported in Vendor invoices yet.')).toBeVisible()
    await select('Bank statements')
    await upload('statement.csv','description,date,amount\nSample,2026-01-01,'+width)
    await expect(page.getByRole('table',{name:'Bank statements records'}).getByText('Sample',{exact:true}).first()).toBeVisible()
    await expect(page.getByText(width+'salary.csv',{exact:true})).toHaveCount(0)
    await select('Payroll')
    await expect(page.getByText(width+'salary.csv',{exact:true}).first()).toBeVisible()
    await expect(page.getByText(width+'statement.csv',{exact:true})).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  })
}
    await page.getByText('Use access key').click()
