const { test, expect } = require('@playwright/test');

/* Regression tests for WCAG 2.2 AA failures that axe-core does not report.
   Passing these tests is not evidence of conformance. */

async function open(page, path) {
  await page.goto(path);
  await page.waitForSelector('#loading, #qa-loading', { state: 'hidden' }).catch(() => {});
  await page.addScriptTag({
    content: `window.wcag = (() => {
      const ctx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
      const parse = colour => {
        ctx.clearRect(0, 0, 1, 1);
        ctx.fillStyle = colour;
        ctx.fillRect(0, 0, 1, 1);
        const d = ctx.getImageData(0, 0, 1, 1).data;
        return [d[0], d[1], d[2], d[3] / 255];
      };
      const lum = c => {
        const f = c.slice(0, 3).map(v => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
        return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2];
      };
      const background = el => {
        for (let node = el; node; node = node.parentElement) {
          const c = parse(getComputedStyle(node).backgroundColor);
          if (c[3] === 1) return c;
        }
        return parse('Canvas');
      };
      const ratio = (colour, bg) => {
        const c = parse(colour);
        const x = lum([0, 1, 2].map(i => c[i] * c[3] + bg[i] * (1 - c[3])));
        const y = lum(bg);
        return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
      };
      return { background, ratio };
    })();`,
  });
}

for (const colorScheme of ['light', 'dark']) {
  test.describe(`${colorScheme} mode`, () => {
    test.use({ colorScheme, reducedMotion: 'reduce' });

    for (const [path, selector] of [
      ['/qa.html', 'body > header a, .qa-sc-header a'],
      ['/sources.html', 'body > header a'],
      ['/#table', '#sc-table th a'],
    ]) {
      test(`2.4.7 focus ring contrasts with its surface: ${path} ${selector}`, async ({ page }) => {
        await open(page, path);
        await page.locator(selector).first().waitFor();
        const ratios = await page.locator(selector).evaluateAll(links => links.map(link => {
          link.focus({ focusVisible: true });
          const style = getComputedStyle(link);
          return style.outlineStyle === 'none' ? 0 : wcag.ratio(style.outlineColor, wcag.background(link.parentElement));
        }));
        expect(Math.min(...ratios)).toBeGreaterThanOrEqual(3);
      });
    }

    for (const path of ['/', '/#explore', '/qa.html', '/#checklist/111']) {
      test(`1.4.3 and 1.4.11 placeholders and control borders: ${path}`, async ({ page }) => {
        await open(page, path);
        const controls = page.locator([
          '.control-group input', '.control-group select', '#qa-sc-select', '.qa-item-notes',
          '.qa-action-btn', '.qa-status-btn', '.checklist-back-btn', '.checklist-reset-btn',
        ].join(','));
        await controls.locator('visible=true').first().waitFor();
        const failures = await controls.evaluateAll(els => els.filter(el => el.checkVisibility()).flatMap(el => {
          const out = [];
          const border = wcag.ratio(getComputedStyle(el).borderTopColor, wcag.background(el.parentElement));
          if (border < 3) out.push(`${el.className || el.id} border ${border.toFixed(2)}`);
          if (el.placeholder) {
            const text = wcag.ratio(getComputedStyle(el, '::placeholder').color, wcag.background(el));
            if (text < 4.5) out.push(`${el.className || el.id} placeholder ${text.toFixed(2)}`);
          }
          return out;
        }));
        expect(failures).toEqual([]);
      });
    }

    test('1.4.11 pressed QA status keeps a neutral background behind its icon', async ({ page }) => {
      await open(page, '/qa.html');
      const group = page.locator('.qa-status-group').first();
      const idle = await group.locator('[data-status="pass"]').evaluate(el => getComputedStyle(el).backgroundColor);
      await group.locator('[data-status="fail"]').click();
      const pressed = page.locator('.qa-status-btn[data-status="fail"][aria-pressed="true"]').first();
      await page.mouse.move(0, 0);
      await expect(pressed).toHaveCSS('background-color', idle);
    });
  });
}

for (const width of [1280, 800]) {
  test(`2.4.11 the sticky bar does not hide focused controls at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 720 });
    await open(page, '/qa.html');
    await page.locator('.qa-item-notes').last().focus();
    const hidden = [];
    for (let i = 0; i < 70; i++) {
      await page.keyboard.press('Shift+Tab');
      const result = await page.evaluate(() => {
        const el = document.activeElement;
        const bar = document.getElementById('qa-controls');
        if (!document.getElementById('qa-main').contains(el)) return null;
        const covered = el.getBoundingClientRect().top < bar.getBoundingClientRect().bottom - 1;
        return covered ? el.id || el.textContent.trim() : null;
      });
      if (result) hidden.push(result);
    }
    expect(hidden).toEqual([]);
  });
}

for (const path of ['/#cards', '/#spine', '/#table', '/#act', '/#coverage', '/#explore', '/#checklist/111', '/qa.html', '/sources.html']) {
  test(`1.4.10 reflows at 320 CSS pixels: ${path}`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await open(page, path);
    await page.locator('main section:visible, .qa-item').first().waitFor();
    const { scroll, client } = await page.evaluate(() => ({
      scroll: document.documentElement.scrollWidth,
      client: document.documentElement.clientWidth,
    }));
    expect(scroll).toBeLessThanOrEqual(client);
  });
}

test('2.5.3 accessible names contain the visible label', async ({ page }) => {
  await open(page, '/qa.html');
  await expect(page.getByRole('button', { name: 'Previous SC', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Next SC', exact: true })).toBeVisible();
  await open(page, '/#checklist/111');
  await expect(page.getByRole('link', { name: /^W3C Understanding .*SC 1\.1\.1/ })).toBeVisible();
});
