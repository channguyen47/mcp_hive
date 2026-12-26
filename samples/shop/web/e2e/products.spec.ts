import { expect, test } from '@playwright/test';

test('the page shows the products the API returns', async ({ page }) => {
  await page.route('**/api/products', (route) => route.fulfill({ json: [{ id: 1, name: 'Silk', price: 450000, stock: 3 }] }));
  await page.goto('/');
  await expect(page.getByRole('listitem')).toContainText('Silk');
});
