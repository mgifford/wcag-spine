const { test, expect } = require('@playwright/test');

function parseColor(value) {
  const match = value.match(/rgba?\(([^)]+)\)/);
  if (!match) throw new Error(`Unsupported colour value: ${value}`);
  const parts = match[1].split(',').map(part => parseFloat(part.trim()));
  return {
    r: parts[0],
    g: parts[1],
    b: parts[2],
    a: parts.length > 3 ? parts[3] : 1,
  };
}

function channel(value) {
  const normalised = value / 255;
  return normalised <= 0.04045
    ? normalised / 12.92
    : Math.pow((normalised + 0.055) / 1.055, 2.4);
}

function luminance(colour) {
  return (
    0.2126 * channel(colour.r) +
    0.7152 * channel(colour.g) +
    0.0722 * channel(colour.b)
  );
}

function contrastRatio(foreground, background) {
  const fg = parseColor(foreground);
  const bg = parseColor(background);
  const blended = {
    r: fg.r * fg.a + bg.r * (1 - fg.a),
    g: fg.g * fg.a + bg.g * (1 - fg.a),
    b: fg.b * fg.a + bg.b * (1 - fg.a),
    a: 1,
  };
  const lighter = Math.max(luminance(blended), luminance(bg));
  const darker = Math.min(luminance(blended), luminance(bg));
  return (lighter + 0.05) / (darker + 0.05);
}

/**
 * Returns the rendered foreground colour and the nearest opaque background
 * colour. Walking ancestors catches table cells and badges whose own
 * background is transparent.
 */
async function renderedColours(locator) {
  return locator.evaluate(element => {
    let node = element;
    let background = 'rgba(0, 0, 0, 0)';
    while (node) {
      const candidate = getComputedStyle(node).backgroundColor;
      if (candidate && !/^rgba?\(\s*0,\s*0,\s*0,\s*0\s*\)$/.test(candidate)) {
        background = candidate;
        break;
      }
      node = node.parentElement;
    }
    return { foreground: getComputedStyle(element).color, background };
  });
}

test.describe('User preference support', () => {
  test('every page declares light and dark colour schemes', async ({ page }) => {
    for (const path of ['/', '/qa.html', '/sources.html']) {
      await page.goto(path);
      const result = await page.evaluate(() => ({
        meta: document.querySelector('meta[name="color-scheme"]')?.content,
        computed: getComputedStyle(document.documentElement).colorScheme,
      }));
      expect(result.meta).toBe('light dark');
      expect(result.computed).toContain('light');
      expect(result.computed).toContain('dark');
    }
  });

  for (const scheme of ['light', 'dark']) {
    test(`skip link meets 4.5:1 in ${scheme} mode`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await page.goto('/');
      const { foreground, background } = await renderedColours(page.locator('.skip-link'));
      expect(contrastRatio(foreground, background)).toBeGreaterThanOrEqual(4.5);
    });
  }

  test('coverage full-coverage counts meet 4.5:1 in dark mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.click('#tab-coverage');
    const cell = page.locator('.cov-num.cov-full').first();
    await cell.scrollIntoViewIfNeeded();
    const { foreground, background } = await renderedColours(cell);
    expect(contrastRatio(foreground, background)).toBeGreaterThanOrEqual(4.5);
  });

  test('prefers-contrast: more strengthens muted text', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.emulateMedia({ contrast: 'more' });
    const colours = await page.evaluate(() => ({
      muted: getComputedStyle(document.querySelector('.control-group label')).color,
      text: getComputedStyle(document.body).color,
    }));
    expect(colours.muted).toBe(colours.text);
  });

  test('reduced motion removes the spine hover scale', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.click('#tab-spine');
    const vertebra = page.locator('.spine-vertebra').first();
    await vertebra.scrollIntoViewIfNeeded();
    await vertebra.hover();
    const transform = await vertebra.evaluate(element => getComputedStyle(element).transform);
    expect(transform).toBe('none');
  });
});

test.describe('Card layout under user overrides', () => {
  test('cards do not clip at the default desktop width', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    const clippedCards = await page.evaluate(() =>
      Array.from(document.querySelectorAll('.sc-card'))
        .filter(card => card.scrollWidth > card.clientWidth + 2)
        .length
    );
    expect(clippedCards).toBe(0);
  });

  test('cards do not clip at 200% text size', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.evaluate(() => {
      document.documentElement.style.fontSize = '200%';
    });
    const clippedCards = await page.evaluate(() =>
      Array.from(document.querySelectorAll('.sc-card'))
        .filter(card => card.scrollWidth > card.clientWidth + 2)
        .length
    );
    expect(clippedCards).toBe(0);
  });

  test('cards do not clip when text spacing is increased', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('#loading', { state: 'hidden' });
    await page.addStyleTag({
      content: `*{line-height:1.5!important;letter-spacing:0.12em!important;word-spacing:0.16em!important}p{margin-block-end:2em!important}`,
    });
    const clippedCards = await page.evaluate(() =>
      Array.from(document.querySelectorAll('.sc-card'))
        .filter(card => card.scrollWidth > card.clientWidth + 2)
        .length
    );
    expect(clippedCards).toBe(0);
  });
});

test.describe('QA status state', () => {
  test('pressed status has a non-colour border cue and survives forced colours', async ({ page }) => {
    await page.goto('/qa.html');
    await page.waitForSelector('#qa-loading', { state: 'hidden' });

    const passButton = page.locator('.qa-status-btn[data-status="pass"]').first();
    await passButton.click();
    await page.waitForTimeout(300);

    const normal = await passButton.evaluate(button => {
      const style = getComputedStyle(button);
      return {
        pressed: button.getAttribute('aria-pressed'),
        borderStyle: style.borderStyle,
        borderWidth: style.borderWidth,
      };
    });
    expect(normal.pressed).toBe('true');
    expect(normal.borderStyle).toBe('double');
    expect(normal.borderWidth).toBe('4px');

    await page.emulateMedia({ forcedColors: 'active' });
    const forced = await passButton.evaluate(button => {
      const style = getComputedStyle(button);
      return { borderStyle: style.borderStyle, borderWidth: style.borderWidth };
    });
    expect(forced.borderStyle).toBe('double');
    expect(forced.borderWidth).toBe('4px');
  });
});

test.describe('Storage failure', () => {
  test('checklist still renders when localStorage is blocked', async ({ page }) => {
    await page.addInitScript(() => {
      Storage.prototype.getItem = function getItem() {
        throw new DOMException('Storage is blocked', 'SecurityError');
      };
    });

    await page.goto('/#checklist/1.1.1');
    await expect(page.locator('#checklist-view')).toBeVisible();
    await expect(page.locator('#checklist-view')).toContainText('Non-text Content');
  });
});
