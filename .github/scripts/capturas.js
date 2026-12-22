const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({channel: 'chrome'});
  for (const [name, scheme, w, h] of [['movil', 'light', 390, 2200], ['movil-osc', 'dark', 390, 1200], ['compu', 'light', 1200, 1400]]) {
    const p = await b.newPage({viewport: {width: w, height: h}, colorScheme: scheme, deviceScaleFactor: 1});
    const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => m.type()==='error' && errs.push(m.text()));
    await p.goto('http://localhost:8765/', {waitUntil: 'domcontentloaded'});
    await p.waitForTimeout(9000);
    await p.screenshot({path: `capturas/${name}.png`});
    console.log(name, errs.filter(e=>!/ERR_|net::|Failed to load/.test(e)).join(' | '));
  }
  await b.close();
})();
