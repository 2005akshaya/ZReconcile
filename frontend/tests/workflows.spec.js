import { test, expect } from '@playwright/test'

test.beforeEach(async ({page}) => {
  await page.route('https://fonts.googleapis.com/**', route => route.abort())
  await page.goto('/')
})

test('pager component boundaries', async ({page}) => {
  await page.evaluate(async () => {
    await import('/tests/pager.jsx')
  })
  await expect(page.getByText('Previous')).toBeDisabled()
  await page.getByText('Next').click()
  await expect(page.getByText('Next')).toBeDisabled()
  await page.getByText('Previous').click()
  await expect(page.getByText('Page 1')).toBeVisible()
})

test('sign in, browse, filter, recover and sign out', async ({page}) => {
  await page.getByText('Use access key').click()
  await page.getByLabel('Access key').fill('browser-only')
  await page.getByRole('button', {name:'Sign in'}).click()
  await page.getByRole('link', {name:/Reconciliation/}).click()
  await page.getByText('Next', {exact:true}).click()
  await expect(page.getByText('Payment 0', {exact:true})).toBeVisible()
  await page.getByRole('combobox').selectOption('review')
  await expect(page.getByText('Next', {exact:true})).toHaveCount(0)
  await expect(page.getByText('Payment 0', {exact:true})).toBeVisible()
  await page.route('**/api/transactions*', route => route.abort())
  await page.getByRole('combobox').selectOption('unmatched')
  await expect(page.getByText('Retry', {exact:true})).toBeVisible()
  await page.unroute('**/api/transactions*')
  await page.getByText('Retry', {exact:true}).click()
  await expect(page.getByText('Payment 50', {exact:true})).toBeVisible()
  await page.getByText('Sign out').click()
  await expect(page.getByLabel('Email')).toBeVisible()
})
