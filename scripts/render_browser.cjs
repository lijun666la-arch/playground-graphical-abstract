const { chromium } = require('playwright');
const fs = require('node:fs/promises');

async function render() {
  const [source, png, pdf, width, height, scale] = process.argv.slice(2);
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_BIN || undefined,
    headless: true,
  });
  try {
    const context = await browser.newContext({
      javaScriptEnabled: false,
      serviceWorkers: 'block',
      viewport: { width: Math.ceil(Number(width)), height: Math.ceil(Number(height)) },
      deviceScaleFactor: Number(scale),
    });
    await context.route('**/*', (route) => route.abort());
    const page = await context.newPage();
    await page.emulateMedia({ media: 'screen' });
    const svg = (await fs.readFile(source, 'utf8')).replace(/^\s*<\?xml[^?]*\?>/u, '');
    await page.setContent('<!doctype html><meta charset=utf-8>' +
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; ' +
      'style-src \'unsafe-inline\'; img-src data:; font-src data:">' +
      '<style>@page{margin:0}html,body{margin:0}#figure>svg{display:block;' +
      'width:' + width + 'px;height:' + height + 'px}</style>' +
      '<div id="figure">' + svg + '</div>');
    const figure = page.locator('#figure > svg');
    if (await figure.count() !== 1) throw new Error('Expected one SVG root');
    await page.evaluate(() => document.fonts.ready);
    const issues = await figure.evaluate((root) => [...root.querySelectorAll('text[data-fit]')]
      .flatMap((el) => {
        const [x, y, w, h] = el.dataset.fit.split(/\s+/u).map(Number);
        const b = el.getBBox();
        const tolerance = 1;
        return b.width > 0 && b.height > 0 && b.x >= x - tolerance &&
          b.y >= y - tolerance && b.x + b.width <= x + w + tolerance &&
          b.y + b.height <= y + h + tolerance ? [] : [el.textContent];
      }));
    if (issues.length) throw new Error('Text exceeds its reserved box: ' + issues.join(' | '));
    await figure.screenshot({ path: png, timeout: 12000 });
    await page.pdf({ path: pdf, width: width + 'px', height: height + 'px',
      printBackground: true, pageRanges: '1' });
    process.stdout.write(browser.version());
  } finally {
    await browser.close();
  }
}
render().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
