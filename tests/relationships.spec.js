const { test, expect } = require('@playwright/test');

async function ready(page) {
  await page.goto('/');
  await page.waitForSelector('#loading', { state: 'hidden' });
}

test.describe('Relationship navigation', () => {
  test('criterion detail discloses typed relationships and provenance', async ({ page }) => {
    await ready(page);
    const firstCard = page.locator('.sc-card').first();
    await firstCard.locator('.rel-disclosure > summary').click();
    await expect(firstCard.locator('.rel-section').first()).toBeVisible();
    await expect(firstCard.getByText('Testing rules and coverage limits')).toBeVisible();
    await expect(firstCard.getByText('Repair patterns', { exact: true })).toBeVisible();
    await expect(firstCard.locator('a[href*="repair%3Aimages-and-svg"]')).toBeVisible();
    await expect(firstCard.locator('.rel-status').first()).toBeVisible();
    await expect(firstCard.getByText(/not proof of coverage/)).toBeVisible();
  });

  test('rule-first lookup answers an aria-dialog-name finding honestly', async ({ page }) => {
    await page.goto('/#explore/axe%3Aaria-dialog-name');
    await expect(page.locator('#explore-detail-heading')).toBeVisible();
    await expect(page.locator('#explore-detail-heading')).toContainText('aria-dialog-name');
    await expect(page.locator('.rel-notice')).toContainText('best-practice');
    await expect(page.locator('.rel-notice')).toContainText('not tagged with a WCAG success criterion');
    await expect(page.locator('.explore-groups')).toContainText('Candidate');
    await expect(page.locator('.explore-groups')).toContainText('no WCAG tag');
    await expect(page.locator('.explore-groups')).toContainText('Dialogs and modal overlays');
    await expect(page.getByText('Repair patterns')).toHaveCount(0);
  });

  test('a repair pattern exposes its canonical barrier, verification and upstream links', async ({ page }) => {
    await page.goto('/#explore/repair%3Adialogs');
    await expect(page.locator('#explore-detail-heading')).toContainText('Dialogs and modal overlays');
    await expect(page.locator('.explore-groups')).toContainText('The dialog has no accessible name');
    await expect(page.locator('.explore-groups')).toContainText('verified by');
    await expect(page.locator('.explore-groups')).toContainText('drupal-dialog-upstream');
    await expect(page.locator('.explore-groups')).toContainText('Use the native HTML dialog element');
    await expect(page.locator('.explore-links')).toContainText('Canonical record');
    await expect(page.getByText('Assessment gaps', { exact: false })).toBeVisible();
  });

  test('an unknown entity is reported, not invented', async ({ page }) => {
    await page.goto('/#explore/axe%3Anot-a-real-rule');
    await expect(page.getByRole('heading', { name: 'Entity not found' })).toBeVisible();
    await expect(page.getByText(/coverage gap, not a repair instruction/)).toBeVisible();
  });

  test('the view tablist supports arrow keys', async ({ page }) => {
    await ready(page);
    await page.locator('#tab-cards').focus();
    await page.keyboard.press('ArrowRight');
    await expect(page.locator('#tab-spine')).toBeFocused();
    await page.keyboard.press('End');
    await expect(page.locator('#tab-explore')).toBeFocused();
    await page.keyboard.press('Home');
    await expect(page.locator('#tab-cards')).toBeFocused();
  });

  test('criterion deep links still focus the matching card', async ({ page }) => {
    await ready(page);
    await page.goto('/#2.4.11');
    const card = page.locator('#sc-2_4_11');
    await expect(card).toBeVisible();
    await expect(card).toHaveClass(/highlighted/);
  });

  test('AAA opportunities use a normative basis', async ({ page }) => {
    await page.goto('/#explore/wcag%3A1.4.3');
    await expect(page.locator('#explore-detail-heading')).toContainText('Contrast (Minimum)');
    await page.getByText('has AAA enhancement', { exact: false }).first().click();
    await expect(page.locator('.explore-groups')).toContainText('Contrast (Enhanced)');
    await expect(page.locator('.explore-groups')).toContainText('4.5:1 to 7:1');
  });

  test('a deep link moves focus to the entity heading', async ({ page }) => {
    await page.goto('/#explore/wcag%3A4.1.2');
    await expect(page.locator('#explore-detail-heading')).toBeVisible();
    await expect
      .poll(() => page.evaluate(() => document.activeElement && document.activeElement.id))
      .toBe('explore-detail-heading');
  });

  test('the Explore view reflows at 320 CSS pixels', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 800 });
    await page.goto('/#explore/wcag%3A4.1.2');
    await expect(page.locator('#explore-detail-heading')).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth
    );
    expect(overflow).toBeLessThanOrEqual(1);
  });

  test('the relationship table is a text alternative', async ({ page }) => {
    await page.goto('/#explore/wcag%3A4.1.2');
    await page.locator('.rel-table-details > summary').click();
    await expect(page.locator('.rel-table')).toBeVisible();
    await expect(page.locator('.rel-table caption')).toContainText('Direct relationships for');
    await expect(page.locator('.rel-table thead th').first()).toHaveText('Direction');
  });

  test('two-hop exploration is bounded and labelled', async ({ page }) => {
    await page.goto('/#explore/wcag%3A4.1.2');
    await page.getByRole('button', { name: 'Two-hop neighbourhood' }).click();
    await expect(page.locator('.rel-two-hop')).toBeVisible();
    await expect(page.locator('.rel-two-hop')).toContainText('Bounded exploration');
    await expect(page.locator('.rel-two-hop')).toContainText('not an exhaustive traversal');
  });

  test('relationship data failure leaves the criterion views usable', async ({ page }) => {
    await page.route('**/data/relationships.json', route => route.abort());
    await ready(page);
    const firstCard = page.locator('.sc-card').first();
    await firstCard.locator('.rel-disclosure > summary').click();
    await expect(firstCard.locator('.rel-error')).toContainText('Could not load relationships');
    // The criterion itself still renders from master_spine.json.
    await expect(firstCard.locator('.sc-title')).toBeVisible();
  });
});
