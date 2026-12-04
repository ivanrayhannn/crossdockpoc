const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.route(/fonts\./, r => r.abort());
  await pg.goto('file://' + process.argv[2]);
  for (const k of ['erd', 'ldm', 'stg']) { await pg.click('#dm-' + k); const el = await pg.$('#dmp-' + k); await el.screenshot({ path: process.argv[3] + k + '.png' }); }
  const w = await pg.evaluate(() => document.documentElement.scrollWidth); console.log('scrollWidth', w, 'ERR', errs); await b.close();
})();
