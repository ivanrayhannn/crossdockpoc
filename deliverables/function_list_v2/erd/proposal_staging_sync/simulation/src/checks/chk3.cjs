const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1500, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.route(/fonts\./, r => r.abort());
  await pg.goto('file://' + process.argv[2]);
  console.log(await pg.evaluate(() => STEPS.map((s, i) => i + ' ' + s.label + ' | stgdel ' + (s.deleted||[]).map(d => d.tag + '(' + d.why + ')').join(',') + ' | 0rows K' + s.K.filter(r=>r.st===0).length + ' E' + s.E.filter(r=>r.st===0).length + ' G' + s.G.filter(r=>r.st===0).length + ' maxst ' + Math.max(...[...s.K, ...s.E, ...s.G].map(r=>r.st))).join('\n')));
  if (process.argv[3]) { await pg.click('#step-' + process.argv[4]); await pg.waitForTimeout(100); await pg.screenshot({ path: process.argv[3], fullPage: true }); }
  console.log('ERR', errs); await b.close();
})();
