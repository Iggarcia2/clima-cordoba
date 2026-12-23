// Pronóstico combinado para cualquier lugar, en el navegador.
// Es la misma cuenta que src/live.py (que la hace para Córdoba Aero cada 3 horas): baja los 9 modelos
// de Open-Meteo para el punto, clasifica cada día en una situación y combina los modelos con los pesos
// y correcciones aprendidos comparando contra el SMN en Córdoba (datos/pesos.json).
window.Mezcla = (() => {
  const MODELOS = ['ecmwf_ifs025', 'ecmwf_aifs025_single', 'gfs_seamless', 'icon_seamless', 'gem_seamless',
    'jma_seamless', 'ukmo_seamless', 'meteofrance_seamless', 'cma_grapes_global'];
  const SITUACIONES = {
    tormenta_verano: 'Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas)',
    lluvia: 'Día de lluvia (la mayoría de los modelos da 2 mm o más)',
    frente_frio: 'Entrada de frente frío (la máxima baja 5 °C o más)',
    calor: 'Calor fuerte (máxima de 34 °C o más)',
    frio: 'Frío o helada (mínima de 3 °C o menos)',
    viento: 'Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h)',
    normal_calido: 'Día común de la época cálida (oct-mar)',
    normal_frio: 'Día común de la época fría (abr-sep)',
  };
  const ok = v => v != null && Number.isFinite(v);
  const media = a => a.length ? a.reduce((s, x) => s + x, 0) / a.length : null;
  const mediana = a => { if (!a.length) return null; const b = [...a].sort((x, y) => x - y), k = b.length >> 1; return b.length % 2 ? b[k] : (b[k - 1] + b[k]) / 2; };
  // día local (Argentina, UTC-3) de una hora UTC "2026-12-22T15:00"
  const diaLocal = t => new Date(Date.parse(t + 'Z') - 3 * 36e5).toISOString().slice(0, 10);

  let pesos = null;
  async function leerPesos() {
    if (!pesos) pesos = await (await fetch('datos/pesos.json')).json();
    return pesos;
  }

  async function bajar(lat, lon) {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(3)}&longitude=${lon.toFixed(3)}` +
      `&hourly=temperature_2m,precipitation,wind_speed_10m,cape&models=${MODELOS.join(',')}` +
      `&wind_speed_unit=ms&timezone=GMT&past_days=1&forecast_days=7`;
    const r = await fetch(url);
    if (!r.ok) throw new Error('Open-Meteo ' + r.status);
    return r.json();
  }

  // por modelo: serie horaria y resumen diario (máx, mín, lluvia total, viento medio y energía de tormenta)
  function porModelo(d) {
    const h = d.hourly, tiempos = h.time, out = {};
    for (const m of MODELOS) {
      const T = h[`temperature_2m_${m}`];
      if (!T || T.every(v => v == null)) continue;
      const P = h[`precipitation_${m}`] || [], W = h[`wind_speed_10m_${m}`] || [], C = m === 'gfs_seamless' ? h[`cape_${m}`] || [] : null;
      const dias = {};
      tiempos.forEach((t, i) => {
        const f = diaLocal(t), x = dias[f] || (dias[f] = {t: [], p: [], w: [], c: []});
        if (ok(T[i])) x.t.push(T[i]);
        if (ok(P[i])) x.p.push(P[i]);
        if (ok(W[i])) x.w.push(W[i]);
        if (C && ok(C[i])) x.c.push(C[i]);
      });
      const diario = {};
      for (const [f, x] of Object.entries(dias)) {
        if (x.t.length < 22) continue;
        diario[f] = {tmax: Math.max(...x.t), tmin: Math.min(...x.t), lluvia: x.p.length >= 20 ? x.p.reduce((a, b) => a + b, 0) : null,
          viento: media(x.w), cape: C && x.c.length ? Math.max(...x.c) : null};
      }
      out[m] = {T, P, W, diario};
    }
    return {tiempos, modelos: out};
  }

  function situacion(f, cons, anterior) {
    const mes = Number(f.slice(5, 7)), calido = [10, 11, 12, 1, 2, 3].includes(mes);
    let s = calido ? 'normal_calido' : 'normal_frio';
    const dt = anterior && ok(anterior.tmax) && ok(cons.tmax) ? cons.tmax - anterior.tmax : null;
    const ge = (a, b) => ok(a) && a >= b, le = (a, b) => ok(a) && a <= b;
    if (ge(cons.viento, 4.5)) s = 'viento';
    if (le(cons.tmin, 3)) s = 'frio';
    if (ge(cons.tmax, 34)) s = 'calor';
    if (le(dt, -5)) s = 'frente_frio';
    if (ge(cons.frac_lluvia, 0.5)) s = 'lluvia';
    if (ge(cons.frac_lluvia, 0.5) && calido && (cons.cape || 0) >= 1000) s = 'tormenta_verano';
    return s;
  }

  // misma regla que weighted() de live.py
  function pesar(valores, var_, lead, situ, lluvia = false) {
    const p = (pesos.pesos[var_] || {})[String(lead)] || {};
    const t = p[situ] || p.todas || {};
    let num = 0, den = 0; const usados = [];
    for (const [m, v] of Object.entries(valores)) {
      if (!t[m] || !ok(v)) continue;
      const [w, sesgo] = t[m];
      num += w * (lluvia ? (v >= pesos.umbral_lluvia_mm ? 1 : 0) : v - sesgo); den += w; usados.push(m);
    }
    if (!den) { const vs = Object.values(valores).filter(ok); return [vs.length ? media(vs) : null, 'promedio']; }
    return [num / den, usados];
  }

  function diarios(pm) {
    const ms = Object.values(pm.modelos), fechas = [...new Set(ms.flatMap(m => Object.keys(m.diario)))].sort();
    const hoy = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10);
    const dias = []; let anterior = null;
    for (const f of fechas) {
      const vals = k => Object.fromEntries(Object.entries(pm.modelos).map(([m, x]) => [m, x.diario[f]?.[k]]).filter(([, v]) => ok(v)));
      const tx = vals('tmax'), tn = vals('tmin'), vi = vals('viento'), ll = vals('lluvia'), ca = vals('cape');
      if (!Object.keys(tx).length) continue;
      const cons = {tmax: mediana(Object.values(tx)), tmin: mediana(Object.values(tn)), viento: mediana(Object.values(vi)),
        frac_lluvia: Object.keys(ll).length ? Object.values(ll).filter(v => v >= 2).length / Object.keys(ll).length : null,
        cape: Object.keys(ca).length ? Math.max(...Object.values(ca)) : null};
      const s = situacion(f, cons, anterior); anterior = cons;
      const lead = Math.round((Date.parse(f) - Date.parse(hoy)) / 864e5);
      if (lead < 0) continue;
      const L = Math.min(Math.max(lead, 1), 5);
      const fila = {fecha: f, dias_de_anticipacion: lead, situacion: s, situacion_texto: SITUACIONES[s] || s};
      for (const [k, v] of [['tmax', tx], ['tmin', tn], ['viento', vi]]) {
        const [x, u] = pesar(v, k, L, s); fila[k] = x == null ? null : Math.round(x * 10) / 10; fila[`${k}_modelos`] = u;
      }
      const [p, u] = pesar(ll, 'lluvia', L, s, true);
      fila.prob_lluvia = p == null ? null : Math.round(100 * p);
      const umbral = ((pesos.pesos.lluvia || {})[String(L)] || {}).umbral_prob ?? 0.5;
      fila.va_a_llover = p == null ? null : p >= umbral;
      const mm = (Array.isArray(u) ? u : Object.keys(ll)).map(m => ll[m]).filter(ok);
      fila.lluvia_mm = mm.length ? Math.round(media(mm) * 10) / 10 : null;
      dias.push(fila);
    }
    return dias;
  }

  // por hora, como hourly_blend() de live.py: forma del día de los modelos, estirada a la máx y mín combinadas
  function horarios(pm, dias) {
    const tabla = v => ((pesos.pesos[v] || {})['1'] || {}).todas || {};
    const tt = tabla('tmax'), tv = tabla('viento'), tl = tabla('lluvia');
    const serie = (campo, t) => pm.tiempos.map((_, i) => {
      let num = 0, den = 0;
      for (const [m, x] of Object.entries(pm.modelos)) { const v = x[campo][i]; if (t[m] && ok(v)) { num += t[m][0] * v; den += t[m][0]; } }
      return den ? num / den : null;
    });
    const temp = serie('T', tt), viento = serie('W', tv);
    const prob = pm.tiempos.map((_, i) => {
      let num = 0, den = 0;
      for (const [m, x] of Object.entries(pm.modelos)) { const v = x.P[i]; if (tl[m] && ok(v)) { num += tl[m][0] * (v >= 0.2 ? 1 : 0); den += tl[m][0]; } }
      return den ? 100 * num / den : null;
    });
    const mm = pm.tiempos.map((_, i) => media(Object.values(pm.modelos).map(x => x.P[i]).filter(ok)));
    // estirar cada día local a la máxima y mínima combinadas
    const obj = Object.fromEntries(dias.filter(d => ok(d.tmin) && ok(d.tmax)).map(d => [d.fecha, [d.tmin, d.tmax]]));
    const porDia = {};
    pm.tiempos.forEach((t, i) => { (porDia[diaLocal(t)] ||= []).push(i); });
    const aj = [...temp];
    for (const [f, idx] of Object.entries(porDia)) {
      const xs = idx.map(i => temp[i]).filter(ok);
      if (!obj[f] || xs.length < 20) continue;
      const lo = Math.min(...xs), hi = Math.max(...xs); if (hi - lo < 0.5) continue;
      idx.forEach(i => { if (ok(temp[i])) aj[i] = obj[f][0] + (temp[i] - lo) / (hi - lo) * (obj[f][1] - obj[f][0]); });
    }
    const ahora = new Date(); ahora.setUTCMinutes(0, 0, 0);
    const desde = ahora.toISOString().slice(0, 13) + ':00';
    const out = [];
    pm.tiempos.forEach((t, i) => {
      if (t < desde || out.length >= 48) return;
      out.push({hora: new Date(Date.parse(t + 'Z') - 3 * 36e5).toISOString().slice(0, 13) + ':00',
        temp: ok(aj[i]) ? Math.round(aj[i] * 10) / 10 : null,
        viento: ok(viento[i]) ? Math.round(Math.max(viento[i], 0) * 10) / 10 : null,
        prob_lluvia: ok(prob[i]) ? Math.round(prob[i]) : null,
        lluvia_mm: ok(mm[i]) ? Math.round(mm[i] * 10) / 10 : null});
    });
    return out;
  }

  // guardo la respuesta de Open-Meteo media hora por lugar, para no pedirla de nuevo en cada recarga
  async function bajarGuardado(lat, lon) {
    const clave = `om:${lat.toFixed(2)},${lon.toFixed(2)}`;
    try { const g = JSON.parse(localStorage.getItem(clave) || 'null'); if (g && Date.now() - g.t < 30 * 6e4) return g.d; } catch {}
    const d = await bajar(lat, lon);
    if (d.error) throw new Error(d.reason || 'Open-Meteo');
    try {
      for (const k of Object.keys(localStorage)) if (k.startsWith('om:') && k !== clave) localStorage.removeItem(k);
      localStorage.setItem(clave, JSON.stringify({t: Date.now(), d}));
    } catch {}
    return d;
  }

  async function pronosticar(lat, lon, nombre) {
    await leerPesos();
    const pm = porModelo(await bajarGuardado(lat, lon));
    if (!Object.keys(pm.modelos).length) throw new Error('sin modelos');
    const dias = diarios(pm);
    const iso = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 16);
    return {lugar: nombre, generado: iso + '-03:00', dias, horas: horarios(pm, dias), calculado_en: 'navegador'};
  }

  // temperatura y estado de ahora estimados por Open-Meteo para el punto (no es una medición)
  async function ahora(lat, lon) {
    const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(3)}&longitude=${lon.toFixed(3)}` +
      '&current=temperature_2m,relative_humidity_2m,precipitation,weather_code&timezone=GMT');
    if (!r.ok) return null;
    return (await r.json()).current || null;
  }

  return {pronosticar, ahora};
})();
