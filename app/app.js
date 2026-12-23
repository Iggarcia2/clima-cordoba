// Clima Córdoba: muestra el pronóstico combinado, si llueve ahora y el radar para el lugar elegido.
// En Córdoba capital usa lo que arma GitHub Actions cada 3 horas (datos/pronostico.json); en cualquier otro
// lugar hace la misma cuenta en el navegador (mezcla.js). "¿Llueve ahora?" sale de datos/lluvia_ahora.json y del radar.
{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const kmh = ms => ms == null ? null : Math.round(ms * 3.6);
const r0 = x => x == null ? '--' : Math.round(x);
const DIAS = ['dom','lun','mar','mié','jue','vie','sáb'];
let ultimaCarga = 0, datos = {}, radarVisto = null;

// ---------- lugar ----------
const CBA = [-31.41, -64.19], AERO = [-31.32, -64.21];
const kmTxt = km => km < 10 ? km.toFixed(1).replace('.', ',') : String(Math.round(km));
const kmEntre = (a, b) => { const r = Math.PI / 180, x = (b[1] - a[1]) * r * Math.cos((a[0] + b[0]) / 2 * r), y = (b[0] - a[0]) * r; return Math.hypot(x, y) * 6371; };
// El lugar elegido se guarda sólo en este aparato: la ubicación del teléfono por un día, uno buscado hasta que lo cambies.
let lugar = {p: CBA, nombre: 'Córdoba', fuente: 'cba'};
let lugarGuardado = false;
try { const g = JSON.parse(localStorage.getItem('lugar') || 'null'); if (g && g.p && (g.fuente !== 'gps' || Date.now() - g.t < 864e5)) { lugar = g; lugarGuardado = true; } } catch {}
const centro = () => lugar.p;
const enCordoba = () => kmEntre(lugar.p, AERO) <= 15;
const aqui = () => lugar.fuente === 'gps' ? 'donde estás' : lugar.fuente === 'cba' ? 'en Córdoba' : `en ${lugar.nombre}`;
// coordenadas de las estaciones, para los datos que todavía no las traen
const COORDS = {SACO: [-31.32, -64.21], SAOC: [-33.09, -64.26], SAOD: [-31.95, -65.14], SAOL: [-34.14, -63.36], SAOM: [-32.68, -62.16],
  'SMN_ESTADO CORDOBA': [-31.32, -64.21], 'SMN_ESTADO CORDOBA AERO': [-31.32, -64.21], 'SMN_ESTADO CORDOBA OBSERVATORIO': [-31.42, -64.20],
  'SMN_ESTADO ESC. AVIACION MILITAR': [-31.44, -64.28], 'SMN_ESTADO PILAR OBS.': [-31.67, -63.88], 'SMN_ESTADO RIO CUARTO': [-33.12, -64.26],
  'SMN_ESTADO VILLA DOLORES': [-31.95, -65.13], 'SMN_ESTADO LABOULAYE': [-34.13, -63.37], 'SMN_ESTADO MARCOS JUAREZ': [-32.70, -62.15],
  'SMN_ESTADO VILLA MARIA DEL RIO SECO': [-29.90, -63.68], 'SMN_ESTADO RIO TERCERO': [-32.18, -64.11], 'SMN_ESTADO SAN FRANCISCO': [-31.43, -62.08],
  'SMN_ESTADO LA CUMBRE': [-30.97, -64.49], 'SMN_ESTADO VILLA MARIA': [-32.41, -63.24]};
// estaciones con su distancia al lugar elegido, la más cercana primero
function estacionesCerca(ll) {
  return Object.entries(ll?.estaciones || {}).filter(([k]) => !k.startsWith('_')).map(([k, e]) => {
    const c = e.lat != null && e.lon != null ? [e.lat, e.lon] : COORDS[k];
    return {...e, clave: k, km: c ? kmEntre(lugar.p, c) : null};
  }).sort((a, b) => (a.km ?? 1e9) - (b.km ?? 1e9));
}

// ---------- íconos ----------
const SOL = '<circle cx="32" cy="32" r="12" fill="#ffc43d"/><g stroke="#ffc43d" stroke-width="4" stroke-linecap="round">' +
  [0,45,90,135,180,225,270,315].map(a => {const r=a*Math.PI/180;return `<line x1="${32+19*Math.cos(r)}" y1="${32+19*Math.sin(r)}" x2="${32+25*Math.cos(r)}" y2="${32+25*Math.sin(r)}"/>`}).join('') + '</g>';
const LUNA = '<path d="M40 12a20 20 0 1 0 12 30A16 16 0 0 1 40 12z" fill="#ffe08a"/>';
const NUBE = (y=0, c='#e9eef5') => `<path transform="translate(0 ${y})" d="M20 50h28a11 11 0 0 0 0-22 15 15 0 0 0-28-3 10 10 0 0 0 0 25z" fill="${c}" stroke="#9fb0c8" stroke-width="1.5"/>`;
const GOTAS = '<g stroke="#2f8cff" stroke-width="3.5" stroke-linecap="round"><line x1="24" y1="56" x2="21" y2="62"/><line x1="34" y1="56" x2="31" y2="62"/><line x1="44" y1="56" x2="41" y2="62"/></g>';
const RAYO = '<path d="M34 50l-7 10h6l-4 9 11-13h-6l4-6z" fill="#ffc43d" stroke="#e0a100" stroke-width="1"/>';
function icono(tipo, noche) {
  const astro = noche ? LUNA : SOL;
  const body = {
    sol: astro,
    algo: `<g transform="translate(10 -6) scale(.75)">${astro}</g>` + NUBE(2),
    nube: NUBE(-4, '#d6dee9') ,
    lluvia: NUBE(-8, '#c9d4e2') + GOTAS,
    tormenta: NUBE(-10, '#aebbd0') + RAYO,
  }[tipo];
  return `<svg viewBox="0 0 64 64" aria-hidden="true">${body}</svg>`;
}
function tipoDia(d) {
  const p = d.prob_lluvia ?? 0;
  if (p >= 50 && d.situacion === 'tormenta_verano') return 'tormenta';
  if (p >= 50) return 'lluvia';
  if (p >= 25) return 'algo';
  return 'sol';
}
const nombreTipo = {sol:'Despejado', algo:'Algo nublado, poca chance de lluvia', nube:'Nublado', lluvia:'Lluvia', tormenta:'Tormentas'};

// ---------- fechas ----------
// fecha y hora de Córdoba (UTC-3, sin horario de verano), sin importar la zona del aparato
const ahoraCba = () => new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 13) + ':00';
const hoyLocal = () => ahoraCba().slice(0, 10);
const fechaDe = s => { const [y,m,d] = s.slice(0,10).split('-').map(Number); return new Date(y, m-1, d); };
function nombreDia(fecha) {
  const hoy = fechaDe(hoyLocal()), f = fechaDe(fecha), dif = Math.round((f - hoy) / 864e5);
  if (dif === 0) return 'Hoy';
  if (dif === 1) return 'Mañana';
  return `${DIAS[f.getDay()]} ${f.getDate()}`;
}
// "2026-12-22T15:04-03:00" o "2026-12-22 15:04" -> "15:04"
const horaDe = s => { const m = String(s||'').match(/[T ](\d{2}:\d{2})/); return m ? m[1] : ''; };
const horasDesde = iso => { const t = Date.parse(iso); return isNaN(t) ? null : (Date.now() - t) / 36e5; };
// hora local de Córdoba (UTC-3) de un instante ISO en UTC
const horaCba = iso => { const t = new Date(Date.parse(iso) - 3*36e5); return `${String(t.getUTCHours()).padStart(2,'0')}:${String(t.getUTCMinutes()).padStart(2,'0')}`; };

// ---------- datos ----------
async function leerJSON(nombre) {
  if (window.DATOS_EMBEBIDOS) return window.DATOS_EMBEBIDOS[nombre];
  const r = await fetch(`datos/${nombre}.json?t=${Date.now()}`, {cache: 'no-store'});
  if (!r.ok) throw new Error(`${nombre}: ${r.status}`);
  return r.json();
}
// Lluvia vista por el radar alrededor de Córdoba: lee los píxeles del último cuadro de RainViewer
// (un cuadro centrado en la ciudad, zoom 7: cada píxel mide unos 1,05 km).
const KM_PX = 1.05;
function leerCuadro(url) {
  return new Promise((ok, mal) => {
    const img = new Image(); img.crossOrigin = 'anonymous';
    img.onload = () => {
      try {
        const c = document.createElement('canvas'); c.width = c.height = 256;
        const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(img, 0, 0, 256, 256);
        ok(x.getImageData(0, 0, 256, 256).data);
      } catch (e) { mal(e); }
    };
    img.onerror = mal; img.src = url;
  });
}
// cob: máscara de cobertura de RainViewer (opaca = sin radar). Sólo cuenta lluvia donde hay radar.
function lluviaMasCercana(px, cob) {
  let mejor = null;
  for (let y = 0; y < 256; y += 2) for (let x = 0; x < 256; x += 2) {
    const i = (y * 256 + x) * 4 + 3;
    if (px[i] < 60 || (cob && cob[i] > 128)) continue;
    const dx = x - 128, dy = y - 128, d = Math.hypot(dx, dy) * KM_PX;
    if (!mejor || d < mejor.km) mejor = {km: d, dx, dy};
  }
  return mejor;
}
const RUMBOS = ['al este','al noreste','al norte','al noroeste','al oeste','al suroeste','al sur','al sureste'];
const rumbo = (dx, dy) => RUMBOS[Math.round(((Math.atan2(-dy, dx) * 180 / Math.PI) + 360) % 360 / 45) % 8];
async function radarSobreCordoba(host, cuadros) {
  if (!cuadros.length) return null;
  const [la, lo] = centro().map(x => x.toFixed(3));
  const url = f => `${host}${f.path}/256/7/${la}/${lo}/2/0_0.png`;
  const ult = cuadros[cuadros.length - 1], antes = cuadros[Math.max(cuadros.length - 4, 0)];
  const [a, b, cob] = await Promise.all([leerCuadro(url(ult)), leerCuadro(url(antes)).catch(() => null),
    leerCuadro(`${host}/v2/coverage/0/256/7/${la}/${lo}/0/0_0.png`).catch(() => null)]);
  // ¿hay radar sobre la ciudad? (centro del cuadro, unos 10 km a la redonda)
  let cubierto = 0, total = 0;
  if (cob) for (let y = 118; y <= 138; y += 2) for (let x = 118; x <= 138; x += 2) { total++; if (cob[(y * 256 + x) * 4 + 3] <= 128) cubierto++; }
  const sinCobertura = cob ? cubierto < total / 2 : false;
  const ahora = lluviaMasCercana(a, cob), previa = b && lluviaMasCercana(b, cob);
  return {time: ult.time, ahora, sinCobertura, acercando: ahora && previa ? previa.km - ahora.km : null};
}

// ---------- pantalla ----------
function pintarHoy(pr, ll, rvIn, actual) {
  let rv = rvIn;
  const ests = estacionesCerca(ll);
  // temperatura de ahora: la medida en un aeropuerto a menos de 20 km, si es de la última hora y media;
  // si no hay, la que estima Open-Meteo para el lugar; y si tampoco, la del pronóstico por hora
  const med = ests.find(e => e.fuente === 'METAR' && e.km != null && e.km <= 20 && e.temp != null && horasDesde(e.hora_utc) != null && horasDesde(e.hora_utc) < 1.6);
  const horas = pr?.horas || [];
  const ahoraH = horas[0];
  const est = actual && Number.isFinite(actual.temperature_2m) ? actual.temperature_2m : null;
  const temp = med ? med.temp : est ?? ahoraH?.temp;
  // si hay una medición o estimación de ahora, corrijo las próximas horas: la diferencia se va borrando en unas 6 horas
  if (pr && temp != null && ahoraH?.temp != null && !pr._corregido) {
    const dif = temp - ahoraH.temp;
    pr.horas.forEach((h, i) => { if (h.temp != null) h.temp = h.temp + dif * Math.exp(-i / 3); });
    pr._corregido = true;
  }
  $('temp-ahora').textContent = `${r0(temp)}°`;
  $('temp-ahora').title = med ? `Medido en ${med.nombre} a las ${horaCba(med.hora_utc)}` : est != null ? 'Estimado para este lugar (Open-Meteo)' : 'Pronóstico para esta hora';
  const hoy = (pr?.dias || []).find(d => d.fecha === hoyLocal()) || pr?.dias?.[0];
  $('max-min').textContent = hoy ? `Máx ${r0(hoy.tmax)}° · Mín ${r0(hoy.tmin)}° · Lluvia ${hoy.prob_lluvia ?? '--'}%` : '';
  $('situacion').textContent = hoy?.situacion_texto ? `Tipo de día: ${hoy.situacion_texto}` : '';

  // ¿llueve ahora? (estaciones a menos de 25 km que informan el tiempo presente, la más cercana primero)
  const cerca = ests.filter(e => e.fuente !== 'SMN' && e.km != null && e.km <= 25)
    .filter(e => { const h = e.hora_utc ? horasDesde(e.hora_utc) : null; return h == null || h < 3; });
  const lloviendo = cerca.find(e => e.lloviendo && !/hora anterior/i.test(e.tiempo_presente || '')), tormenta = cerca.find(e => e.tormenta_o_lluvia_cerca);
  const llovio = cerca.find(e => e.llovio_hace_poco || /hora anterior/i.test(e.tiempo_presente || ''));
  const ref = cerca.find(e => e.fuente === 'METAR') || cerca[0];
  const cuando = e => e?.hora_utc ? horaCba(e.hora_utc) : horaDe(e?.hora_local);
  const el = $('llueve');
  if (rv?.sinCobertura) rv = null;  // sin radar sobre Córdoba: no digo nada que no sepa
  const rCerca = rv?.ahora, enCiudad = rCerca && rCerca.km <= (lugar.fuente === 'cba' ? 8 : 5);
  const aca = aqui(), deVos = lugar.fuente === 'gps' ? ' de vos' : lugar.fuente === 'cba' ? '' : ` de ${lugar.nombre}`;
  const hr = rv ? new Date(rv.time * 1000).toLocaleTimeString('es-AR', {hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'America/Argentina/Cordoba'}) : '';
  el.classList.toggle('si', !!(lloviendo || tormenta || enCiudad));
  if (enCiudad) el.textContent = `El radar muestra lluvia ${aca} (${hr})`;
  else if (lloviendo) el.textContent = `Está lloviendo cerca (${lloviendo.nombre}, a ${kmTxt(lloviendo.km)} km, ${cuando(lloviendo)})`;
  else if (tormenta) el.textContent = `Hay tormenta o lluvia cerca (${tormenta.nombre}, ${cuando(tormenta)})`;
  else if (llovio) el.textContent = `No llueve ahora, pero llovió en la última hora (${llovio.nombre}, ${cuando(llovio)}).`;
  else if (ref) el.textContent = `No llueve ${aca} ahora (${ref.nombre}, ${cuando(ref)})`;
  else if (rv) el.textContent = `No llueve ${aca} ahora (radar, ${hr})`;
  else el.textContent = 'No hay estaciones que informen lluvia a menos de 25 km y el radar no llega a esta zona. Mirá el mapa del satélite.';
  if (rv && !enCiudad) {
    const extra = !rCerca || rCerca.km > 130 ? ' El radar no ve lluvia en 130 km a la redonda.'
      : ` Lluvia más cercana en el radar: ${Math.round(rCerca.km / 5) * 5} km ${rumbo(rCerca.dx, rCerca.dy)}${deVos}` +
        (rv.acercando > 5 ? ', acercándose.' : rv.acercando < -5 ? ', alejándose.' : '.');
    el.textContent += extra;
  }

  // aviso de lluvia en las próximas 12 horas
  const prox = horas.slice(0, 12).find(h => (h.prob_lluvia ?? 0) >= 50);
  const av = $('aviso');
  if (rCerca && !enCiudad && rCerca.km <= 40 && rv.acercando > 5) { av.hidden = false; av.textContent = `Se acerca lluvia: está a unos ${Math.round(rCerca.km / 5) * 5} km ${rumbo(rCerca.dx, rCerca.dy)}${deVos} y viene para acá.`; }
  else if (prox && !lloviendo && !enCiudad) { av.hidden = false; av.textContent = `Puede llover desde las ${horaDe(prox.hora)} (${prox.prob_lluvia}% de chance)`; }
  else av.hidden = true;

  const h = Number(ahoraCba().slice(11, 13)), noche = h < 7 || h >= 20;
  const tipo = enCiudad ? 'lluvia' : lloviendo ? (tormenta ? 'tormenta' : 'lluvia') : (ahoraH && ahoraH.prob_lluvia >= 50 ? 'lluvia' : hoy ? tipoDia(hoy) : 'sol');
  $('cielo').innerHTML = icono(tipo, noche && (tipo === 'sol' || tipo === 'algo'));
}

function pintarHoras(pr) {
  const horas = (pr?.horas || []).slice(0, 36);
  $('horas').innerHTML = horas.length ? horas.map((h, i) => {
    const hh = Number(horaDe(h.hora).slice(0, 2)), noche = hh < 7 || hh >= 20;
    const p = h.prob_lluvia ?? 0;
    return `<div class="hora${noche ? ' noche' : ''}"><small>${i === 0 ? 'Ahora' : esc(horaDe(h.hora).slice(0,2)) + ' h'}</small>` +
      `<b>${r0(h.temp)}°</b><div class="barra-lluvia" title="${p}% de chance de lluvia"><i style="height:${Math.max(p, 2)}%"></i></div>` +
      `<span class="prob">${p}%</span><small>${kmh(h.viento) ?? '--'} km/h</small></div>`;
  }).join('') : '<p class="nota">El pronóstico por hora llega con la próxima actualización.</p>';
}

function pintarDias(pr) {
  const dias = (pr?.dias || []).filter(d => d.fecha >= hoyLocal());
  const lo = Math.min(...dias.map(d => d.tmin ?? 99)), hi = Math.max(...dias.map(d => d.tmax ?? -99)), span = Math.max(hi - lo, 1);
  $('dias').innerHTML = dias.map(d => {
    const t = tipoDia(d), a = ((d.tmin - lo) / span) * 100, b = ((d.tmax - lo) / span) * 100;
    const mm = d.lluvia_mm != null && (d.prob_lluvia ?? 0) >= 25 ? `<small>${String(d.lluvia_mm).replace('.', ',')} mm</small>` : '';
    return `<li class="dia" title="${esc(nombreTipo[t])}"><span class="nombre">${esc(nombreDia(d.fecha))}<small>${esc(d.fecha.slice(8,10) + '/' + d.fecha.slice(5,7))}</small></span>` +
      icono(t) + `<span class="lluvia">${d.prob_lluvia ?? '--'}%${mm}</span>` +
      `<span class="rango"><span>${r0(d.tmin)}°</span><span class="pista"><i style="left:${a}%;right:${100 - b}%"></i></span><span>${r0(d.tmax)}°</span></span>` +
      `<span class="detalle">${esc(nombreTipo[t])} · viento ${kmh(d.viento) ?? '--'} km/h · ${esc((d.situacion_texto || '').split(' (')[0])}</span></li>`;
  }).join('');
}

function pintarEstaciones(ll) {
  // las del archivo horario del SMN llegan con mucho atraso: si el dato tiene más de 6 horas, no las muestro
  const est = estacionesCerca(ll).filter(e => !(e.antiguedad_horas > 6)).map(e => [e.clave, e]);
  const visto = new Set();
  const filas = est.map(([k, e], n) => {
    let estado = 'nada', txt;
    if (e.fuente === 'SMN' ) { txt = e.posible_lluvia ? 'Posible lluvia (por temperatura y humedad)' : `Humedad ${r0(e.hum)}%`; if (e.posible_lluvia) estado = 'cerca'; }
    else { txt = e.tiempo_presente || ''; const antes = e.llovio_hace_poco || /hora anterior/i.test(e.tiempo_presente || '');
      estado = e.lloviendo && !antes ? 'si' : (e.tormenta_o_lluvia_cerca || antes) ? 'cerca' : 'no'; }
    const cuando = e.hora_utc ? horaCba(e.hora_utc) : horaDe(e.hora_local);
    const clave = (e.nombre || k).toLowerCase() + e.fuente;
    if (visto.has(clave)) return ''; visto.add(clave);
    const viejo = e.antiguedad_horas > 3 ? ` · dato de hace ${Math.round(e.antiguedad_horas)} h` : '';
    const km = e.km != null ? ` · a ${kmTxt(e.km)} km` : '';
    return {orden: n, html: `<li class="${estado}"><span class="punto"></span><span>${esc(e.nombre)}<small>${esc(txt)} · ${esc(e.fuente)} ${esc(cuando)}${esc(km)}${viejo}</small></span><span class="t">${e.temp != null && e.temp !== '' ? r0(Number(e.temp)) + '°' : ''}</span></li>`};
  }).filter(Boolean).sort((a, b) => a.orden - b.orden);
  $('estaciones').innerHTML = filas.map(f => f.html).join('') || '<li>Sin datos de estaciones por ahora.</li>';
}

async function cargar() {
  const btn = $('recargar'); btn.classList.add('girando');
  try {
    pintarLugar();
    const local = enCordoba() || window.DATOS_EMBEBIDOS;
    const [ll, actual] = await Promise.all([leerJSON('lluvia_ahora').catch(() => null),
      local ? null : Mezcla.ahora(lugar.p[0], lugar.p[1]).catch(() => null)]);
    let pr = null, aviso = '';
    if (!local) {
      try { pr = await Mezcla.pronosticar(lugar.p[0], lugar.p[1], lugar.nombre); }
      catch { aviso = ' Open-Meteo no respondió y no pude calcular el pronóstico de este lugar, así que muestro el de Córdoba capital. Probá actualizar en un rato.'; }
    }
    if (!pr) pr = await leerJSON('pronostico').catch(() => null);
    if (pr?.horas) pr.horas = pr.horas.filter(h => h.hora >= ahoraCba());
    datos = {pr, ll, actual};
    pintarHoy(pr, ll, radarVisto, actual); pintarHoras(pr); pintarDias(pr); pintarEstaciones(ll);
    $('actualizado').textContent = !pr ? 'No se pudo leer el pronóstico. Probá actualizar.'
      : pr.calculado_en === 'navegador' ? `Pronóstico para ${lugar.nombre} calculado recién con los 9 modelos y los pesos que mejor anduvieron en Córdoba. El radar se lee en vivo.`
      : `Pronóstico de Córdoba capital calculado a las ${horaDe(pr.generado)} del ${pr.generado.slice(8,10)}/${pr.generado.slice(5,7)}; se recalcula cada 3 horas. El radar se lee en vivo.${aviso}`;
    ultimaCarga = Date.now();
  } finally { btn.classList.remove('girando'); }
}

// ---------- lugar: ubicación del teléfono o búsqueda ----------
let marcaYo = null;
function pintarLugar() {
  $('lugar-nombre').textContent = lugar.nombre;
  $('ubicar').classList.toggle('activo', lugar.fuente === 'gps');
  const d = $('donde');
  if (enCordoba()) { d.hidden = true; return; }
  d.hidden = false;
  d.textContent = lugar.fuente === 'gps' ? 'Todo está calculado para tu ubicación. Tocá el nombre de arriba para buscar otro lugar.'
    : `Todo está calculado para ${lugar.nombre}. Tocá el nombre de arriba para cambiarlo.`;
}
function elegir(nuevo) {
  lugar = nuevo; radarVisto = null;
  try { localStorage.setItem('lugar', JSON.stringify(lugar)); } catch {}
  $('buscador').hidden = true;
  if (mapa) { ponerMarcaYo(); mapa.setView(centro(), lugar.fuente === 'cba' ? 7 : 8); }
  cargar(); radar();
}
// nombre del lugar donde estás (OpenStreetMap); si no responde, queda "Tu ubicación"
async function nombreDe(lat, lon) {
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=14&accept-language=es&lat=${lat.toFixed(4)}&lon=${lon.toFixed(4)}`);
    const a = (await r.json()).address || {};
    return a.city || a.town || a.village || a.suburb || a.municipality || a.county || null;
  } catch { return null; }
}
function ubicar(pedido) {
  const aviso = t => { if (pedido) { $('donde').hidden = false; $('donde').textContent = t; } };
  if (!navigator.geolocation) { aviso('Este navegador no da la ubicación. Buscá tu ciudad tocando el nombre de arriba.'); return; }
  navigator.geolocation.getCurrentPosition(async p => {
    const pos = [p.coords.latitude, p.coords.longitude];
    elegir({p: pos, nombre: 'Tu ubicación', fuente: 'gps', t: Date.now()});
    const n = await nombreDe(...pos);
    if (n && lugar.fuente === 'gps') { lugar.nombre = n; try { localStorage.setItem('lugar', JSON.stringify(lugar)); } catch {} pintarLugar(); }
  }, () => {
    aviso('No pude saber dónde estás. Revisá el permiso de ubicación o buscá tu ciudad tocando el nombre de arriba.');
    if (pedido) abrirBuscador();
  }, {enableHighAccuracy: false, timeout: 15000, maximumAge: 10 * 6e4});
}
function ponerMarcaYo() {
  if (!mapa) return;
  if (lugar.fuente === 'cba') { if (marcaYo) { mapa.removeLayer(marcaYo); marcaYo = null; } return; }
  if (marcaYo) marcaYo.setLatLng(lugar.p);
  else marcaYo = L.marker(lugar.p, {icon: L.divIcon({className: '', html: '<div class="marca-yo"></div>', iconSize: [22, 22]}), title: lugar.nombre}).addTo(mapa);
}
// búsqueda de lugares (Open-Meteo, base de GeoNames)
let busquedaTimer = null, busquedaN = 0;
function abrirBuscador() { $('buscador').hidden = false; $('buscar').focus(); }
async function buscarLugar(q) {
  const n = ++busquedaN, ul = $('resultados');
  if (q.trim().length < 2) { ul.innerHTML = ''; return; }
  try {
    const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?count=6&language=es&format=json&name=${encodeURIComponent(q.trim())}`);
    const res = (await r.json()).results || [];
    if (n !== busquedaN) return;
    ul.innerHTML = res.length ? res.map((x, i) => `<li><button type="button" data-i="${i}">${esc(x.name)}<small>${esc([x.admin2, x.admin1, x.country].filter(Boolean).join(', '))}</small></button></li>`).join('')
      : '<li class="nota" style="color:#fff">No encontré ese lugar. Probá con otro nombre.</li>';
    ul.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
      const x = res[Number(b.dataset.i)];
      elegir({p: [x.latitude, x.longitude], nombre: x.name, fuente: 'busqueda', t: Date.now()});
    }));
  } catch { if (n === busquedaN) ul.innerHTML = '<li class="nota" style="color:#fff">No pude buscar ahora. Revisá la conexión.</li>'; }
}
$('lugar-boton').addEventListener('click', () => { const f = $('buscador'); f.hidden ? abrirBuscador() : (f.hidden = true); });
$('buscar').addEventListener('input', e => { clearTimeout(busquedaTimer); busquedaTimer = setTimeout(() => buscarLugar(e.target.value), 350); });
$('buscador').addEventListener('submit', e => { e.preventDefault(); clearTimeout(busquedaTimer); buscarLugar($('buscar').value); });
$('buscar-gps').addEventListener('click', () => ubicar(true));
$('buscar-cba').addEventListener('click', () => elegir({p: CBA, nombre: 'Córdoba', fuente: 'cba', t: Date.now()}));
$('buscar-cerrar').addEventListener('click', () => { $('buscador').hidden = true; });

// ---------- radar ----------
let mapa, satelite, capaRadar, capas = [], frames = [], satCapas = [], satTiempos = [], cuadro = 0, timer = null, jugando = true, sinRadar = false;
const PASOS = 12;  // cuadros de la animación: últimas 2 horas, cada 10 minutos
const horaTxt = ms => new Date(ms).toLocaleTimeString('es-AR', {hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'America/Argentina/Cordoba'});
// El satélite (NASA GIBS) publica cada 10 minutos con unos 50 de atraso: armo las últimas 2 horas disponibles.
function armarSatelite() {
  satelite.clearLayers();
  const base = Math.floor((Date.now() - 70 * 6e4) / 6e5) * 6e5;
  satTiempos = Array.from({length: PASOS}, (_, k) => base - (PASOS - 1 - k) * 6e5);
  satCapas = satTiempos.map(t => L.tileLayer(
    `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/GOES-East_ABI_Band13_Clean_Infrared/default/${new Date(t).toISOString().slice(0, 16)}:00Z/GoogleMapsCompatible_Level6/{z}/{y}/{x}.png`,
    {opacity: 0, maxNativeZoom: 6, maxZoom: 12, attribution: 'Satélite: NASA GIBS / NOAA GOES'}).addTo(satelite));
}
function mostrar(i) {
  const n = PASOS - 1;
  const ir = frames.length ? Math.round(i * (frames.length - 1) / n) : -1;
  capas.forEach((c, j) => c.setOpacity(j === ir ? 0.75 : 0));
  satCapas.forEach((c, j) => c.setOpacity(j === i ? 0.6 : 0));
  cuadro = i; $('radar-barra').value = i;
  const conSat = mapa && mapa.hasLayer(satelite);
  $('radar-hora').textContent = (sinRadar || !frames.length) && conSat ? `Satélite ${horaTxt(satTiempos[i])}`
    : ir >= 0 ? `Radar ${horaTxt(frames[ir].time * 1000)}` : '';
}
function animar() {
  clearTimeout(timer);
  if (!jugando) return;
  const sig = (cuadro + 1) % PASOS;
  timer = setTimeout(() => { mostrar(sig); animar(); }, sig === PASOS - 1 ? 1500 : 600);
}
async function radar() {
  if (!window.L || window.DATOS_EMBEBIDOS) {
    $('mapa').innerHTML = '<p class="nota" style="padding:16px">El radar se ve en la app publicada (esta vista previa no puede cargar mapas).</p>';
    return;
  }
  if (!mapa) {
    mapa = L.map('mapa', {zoomControl: true, attributionControl: true}).setView(centro(), lugar.fuente === 'cba' ? 7 : 8);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      {maxZoom: 12, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(mapa);
    satelite = L.layerGroup();
    capaRadar = L.layerGroup().addTo(mapa);
    L.control.layers(null, {'Lluvia (radar)': capaRadar, 'Nubes (satélite)': satelite}, {collapsed: false, position: 'topright'}).addTo(mapa);
    mapa.on('overlayadd overlayremove', () => mostrar(cuadro));
    ponerMarcaYo();
    L.marker(CBA, {icon: L.divIcon({className: '', html: '<div class="marca-cba"></div>', iconSize: [20, 20]})}).addTo(mapa);
  }
  $('radar-barra').max = PASOS - 1;
  armarSatelite();
  try {
    const r = await fetch('https://api.rainviewer.com/public/weather-maps.json', {cache: 'no-store'});
    const j = await r.json();
    capaRadar.clearLayers();
    frames = (j.radar?.past || []).slice(-PASOS);
    capas = frames.map(f => L.tileLayer(`${j.host}${f.path}/256/{z}/{x}/{y}/2/1_0.png`,
      {opacity: 0, maxNativeZoom: 7, maxZoom: 12, attribution: 'Radar: <a href="https://www.rainviewer.com/">RainViewer</a> · SMN'}).addTo(capaRadar));
    mostrar(PASOS - 1); animar();
    radarSobreCordoba(j.host, frames).then(rv => {
      radarVisto = rv; sinRadar = !!rv.sinCobertura;
      if (datos.pr || datos.ll) pintarHoy(datos.pr, datos.ll, rv, datos.actual);
      const nota = $('radar-nota');
      if (rv.sinCobertura) {
        if (!mapa.hasLayer(satelite)) satelite.addTo(mapa);
        nota.innerHTML = (lugar.fuente === 'cba' ? 'El radar de Córdoba' : 'El radar de esta zona') + ' no está llegando ahora a RainViewer, así que muestro el satélite de las últimas 2 horas (llega con 1 hora de atraso): lo blanco son nubes, y lo amarillo, rojo o verde, nubes de tormenta. ' +
          'El radar del SMN lo podés ver en su <a href="https://www.smn.gob.ar/radar" rel="noopener">página</a>.';
      } else nota.textContent = 'Últimas 2 horas, cada 10 minutos.';
      mostrar(cuadro);
    }).catch(() => {});
  } catch {
    sinRadar = true; satelite.addTo(mapa); mostrar(PASOS - 1); animar();
    $('radar-nota').textContent = 'No se pudo cargar el radar ahora, así que muestro el satélite. Probá actualizar en un rato.';
  }
}
$('radar-play').addEventListener('click', () => { jugando = !jugando; $('radar-play').textContent = jugando ? 'Pausar' : 'Animar'; animar(); });
$('radar-barra').addEventListener('input', e => { jugando = false; $('radar-play').textContent = 'Animar'; clearTimeout(timer); mostrar(Number(e.target.value)); });
$('radar-centro').addEventListener('click', () => mapa && mapa.setView(centro(), lugar.fuente === 'cba' ? 7 : 8));
$('ubicar').addEventListener('click', () => ubicar(true));
$('recargar').addEventListener('click', () => { cargar(); radar(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - ultimaCarga > 10 * 6e4) { cargar(); radar(); } });

cargar(); radar();
// la primera vez (o si la ubicación guardada venció) pido la del teléfono; si había un lugar buscado, lo respeto
if (!lugarGuardado && !window.DATOS_EMBEBIDOS) ubicar(false);
if ('serviceWorker' in navigator && !window.DATOS_EMBEBIDOS && location.protocol === 'https:') {
  // cuando llega una versión nueva de la app, recargo una vez para mostrarla
  const habia = !!navigator.serviceWorker.controller;
  let recargada = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (habia && !recargada) { recargada = true; location.reload(); } });
  navigator.serviceWorker.register('sw.js').then(r => r.update()).catch(() => {});
}
}
