// Abre la app publicada con un lugar elegido (Villa Carlos Paz) y cuenta qué muestra.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({channel: 'chrome'});
  const p = await b.newPage({viewport: {width: 390, height: 1700}, deviceScaleFactor: 1});
  await p.addInitScript(() => localStorage.setItem('lugar', JSON.stringify({p: [-31.42, -64.5], nombre: 'Villa Carlos Paz', fuente: 'busqueda', t: Date.now()})));
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('https://iggarcia2.github.io/clima-cordoba/?prueba=' + Date.now(), {waitUntil: 'load'});
  await p.waitForTimeout(12000);
  const t = async s => (await p.locator(s).first().textContent()).trim();
  console.log(`::notice title=lugar::${await t('#lugar-nombre')} | ${await t('#temp-ahora')} (${await p.locator('#temp-ahora').getAttribute('title')}) | ${await t('#max-min')}`);
  console.log(`::notice title=lluvia::${await t('#llueve')}`);
  console.log(`::notice title=pie::${await t('#actualizado')}`);
  console.log(`::notice title=dias::${(await p.locator('#dias li').allTextContents()).slice(0, 3).join(' / ').replace(/\s+/g, ' ')}`);
  if (errs.length) console.log(`::warning title=errores::${errs.join(' | ')}`);
  await p.screenshot({path: 'capturas/lugar.png'});
  await b.close();
})();
