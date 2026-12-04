const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message)); pg.on('console', m => m.type()==='error' && errs.push(m.text()));
  await pg.route(/fonts\./, r => r.abort());
  await pg.goto('file://' + process.argv[2]);
  console.log(await pg.evaluate(() => RES.map((x, i) => `${i} ${x.s.id} | K ${x.K.map(r=>r.p.slice(-3)+':'+r.op).join(',')} | pre ${x.f.pre.length} kan ${x.f.kan.length} post ${x.f.post.length} | ok ${x.ok.every(([,v])=>v.chk.ok)} | wrong ${x.wrong.map(w=>w.rows.some(r=>r.chk&&!r.chk.ok)).join(',')} | sc ${x.rpa.sc} ${x.rpa.g}/${x.rpa.ap} | del ${x.deleted.map(d=>d.tag).join(',')}`).join('\n')));
  for (const [i, f] of (process.argv[3]||'').split(',').filter(Boolean).map(s=>s.split(':'))) { await pg.click('#pick-' + i); await pg.screenshot({ path: f, fullPage: true }); }
  console.log('ERR', errs); await b.close();
})();
