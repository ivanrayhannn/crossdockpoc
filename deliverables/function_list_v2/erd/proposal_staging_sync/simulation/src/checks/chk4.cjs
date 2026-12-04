const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage();
  await pg.route(/fonts\./, r => r.abort());
  await pg.goto('file://' + process.argv[2]);
  console.log(await pg.evaluate(() => { const bad = [];
    STEPS.forEach((s, i) => { const seen = {};
      [['K', s.K, r => r.per + r.p], ['E', s.E, r => r.per + r.p + r.d + r.ot], ['G', s.G, r => r.per + r.p + r.d]].forEach(([t, a, k]) => a.filter(r => r.st === 0).forEach(r => { const kk = t + k(r); if (seen[kk]) bad.push(i + ' ' + kk); seen[kk] = 1; })); });
    return 'dup unsent: ' + JSON.stringify(bad); }));
  await b.close();
})();
