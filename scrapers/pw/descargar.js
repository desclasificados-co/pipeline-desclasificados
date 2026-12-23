// Descarga los PDF de un inventario con Playwright, ya clasificados por año y fuente:
//   <salida>/<año|sin-fecha>/<fuente>/<doc_id>.pdf
// Reanudable (salta lo ya bajado) y con recibo: <inventario>_manifest.csv (sha256, bytes, estado).
//
//   node scrapers/pw/descargar.js --inventario data/inventory/cia_raw.csv --salida ../pdfs [--minutos 9] [--pausa 1000] [--parte 2/5]
//   --parte i/n: baja solo la parte i de n (reparto fijo por doc_id) y anota en <inventario>_manifest_p<i>de<n>.csv
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { leerCsv, abrir, parteDe } = require('./comun');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const inventario = arg('inventario'), salida = arg('salida');
const limiteMs = Number(arg('minutos', 9)) * 60000, pausa = Number(arg('pausa', 1000));
if (!inventario || !salida) { console.error('uso: descargar.js --inventario <csv> --salida <dir>'); process.exit(2); }

const [pi, pn] = (arg('parte') || '1/1').split('/').map(Number);
if (!(pi >= 1 && pi <= pn)) { console.error('--parte i/n con 1 <= i <= n'); process.exit(2); }
const manifest = inventario.replace(/(_raw)?\.csv$/, '') + (pn > 1 ? `_manifest_p${pi}de${pn}.csv` : '_manifest.csv');
const COLS = ['doc_id', 'ruta', 'sha256', 'bytes', 'estado', 'url_pdf_oficial'];
const anotar = f => {
  if (!fs.existsSync(manifest)) fs.writeFileSync(manifest, COLS.join(',') + '\n');
  fs.appendFileSync(manifest, COLS.map(k => /[",\n]/.test(String(f[k] ?? '')) ? '"' + String(f[k]).replace(/"/g, '""') + '"' : (f[k] ?? '')).join(',') + '\n');
};
const destino = d => path.join(salida, /^\d{4}/.test(d.fecha_doc) ? d.fecha_doc.slice(0, 4) : 'sin-fecha',
  d.fuente || 'otra', d.doc_id.replace(/[^\w.-]+/g, '_') + '.pdf');

(async () => {
  const docs = leerCsv(inventario).filter(d => d.doc_id && d.url_pdf_oficial && parteDe(d.doc_id, pn) === pi);
  const pendientes = docs.filter(d => !fs.existsSync(destino(d)));
  console.log(`inventario ${docs.length}, ya bajados ${docs.length - pendientes.length}, pendientes ${pendientes.length}`);
  if (!pendientes.length) return;
  const { browser, context } = await abrir();
  const inicio = performance.now();
  let ok = 0, fallos = 0, vistos = 0;
  for (const d of pendientes) {
    if (performance.now() - inicio > limiteMs) break;
    vistos++;
    const ruta = destino(d);
    let estado = '';
    for (let intento = 0; intento < 3; intento++) {
      try {
        const r = await context.request.get(d.url_pdf_oficial, { timeout: 180000 });
        const b = await r.body();
        if (!r.ok()) { estado = 'http_' + r.status(); if (r.status() === 404) break; }
        else if (b.subarray(0, 5).toString() !== '%PDF-') { estado = 'no_es_pdf'; break; }
        else {
          fs.mkdirSync(path.dirname(ruta), { recursive: true });
          fs.writeFileSync(ruta + '.part', b, { flush: true }); fs.renameSync(ruta + '.part', ruta);
          anotar({ doc_id: d.doc_id, ruta: path.relative(salida, ruta), sha256: crypto.createHash('sha256').update(b).digest('hex'), bytes: b.length, estado: 'ok', url_pdf_oficial: d.url_pdf_oficial });
          estado = 'ok'; break;
        }
      } catch (e) { estado = 'error: ' + e.message.split('\n')[0].slice(0, 120); }
      await new Promise(r => setTimeout(r, 3000 * (intento + 1)));
    }
    if (estado === 'ok') ok++;
    else { fallos++; anotar({ doc_id: d.doc_id, estado, url_pdf_oficial: d.url_pdf_oficial }); console.log('FALLO', d.doc_id, estado); }
    await new Promise(r => setTimeout(r, pausa));
  }
  await browser.close();
  console.log(`ok ${ok}, fallos ${fallos}, SIN_INTENTAR ${pendientes.length - vistos}`);
})().catch(e => { console.error(e); process.exit(1); });
