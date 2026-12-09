const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;

test.describe('QA checklist scope', () => {
  test('states that checklist marks are not a conformance conclusion', async ({ page }) => {
    await page.goto('/qa.html');
    await page.waitForSelector('#qa-loading', { state: 'hidden' });
    await expect(page.locator('.qa-scope-note')).toContainText('does not');
    await expect(page.locator('.qa-scope-note')).toContainText('conformance conclusion');
    await expect(page.locator('.qa-scope-note')).toContainText('local storage');
    await expect(
      page.locator('.qa-scope-note a[href*="explore"]')
    ).toHaveAttribute('href', /explore/);
  });

  for (const theme of ['light', 'dark']) {
    test(`has no accessibility violations in ${theme} mode`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme });
      await page.goto('/qa.html');
      await page.waitForSelector('#qa-loading', { state: 'hidden' });

      const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
        .analyze();
      expect(results.violations).toEqual([]);
    });
  }
});
