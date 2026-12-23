// Corre app/mezcla.js en Node con la respuesta guardada de Open-Meteo (om.json) y los pesos de sitio/.
const fs = require('fs');
global.window = {};
global.fetch = async url => ({ok: true, json: async () => JSON.parse(fs.readFileSync(url.includes('pesos.json') ? 'sitio/datos/pesos.json' : 'om.json', 'utf8'))});
eval(fs.readFileSync('app/mezcla.js', 'utf8'));
window.Mezcla.pronosticar(-31.42, -64.50, 'Villa Carlos Paz').then(r => process.stdout.write(JSON.stringify(r)));
