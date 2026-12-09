const { test, expect } = require('@playwright/test');

test.describe('Automation coverage framing', () => {
  test('Coverage view distinguishes rule-engine mapping from WCAG conformance', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.click('#tab-coverage');

    const coverage = page.locator('#coverage-view');
    await expect(coverage).toContainText('rule-engine coverage, not WCAG conformance');
    await expect(coverage).toContainText('All 3 engines mapped');
    await expect(page.locator('#view-description')).toContainText('not WCAG conformance');
    await expect(
      coverage.locator('a[href="testing-methods.md#the-automation-gap"]')
    ).toHaveCount(1);
  });
});
