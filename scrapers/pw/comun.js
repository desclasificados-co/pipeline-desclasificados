// Utilidades compartidas por los scrapers de Playwright: CSV y navegador.
//   node scrapers/pw/comun.js   -> autochequeo del CSV
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { chromium } = require('playwright-core');

// Columnas comunes de todo inventario (superconjunto de piloto_v1.csv).
const COLUMNAS = ['doc_id', 'fuente', 'coleccion', 'fecha_doc', 'agencia', 'titulo_original',
  'url_pdf_oficial', 'url_ficha', 'clasificacion_original', 'paginas', 'tipo_doc'];

function parseCsv(texto) {
  const filas = []; let fila = [], campo = '', comillas = false;
  for (let i = 0; i < texto.length; i++) {
    const c = texto[i];
    if (comillas) {
      if (c === '"' && texto[i + 1] === '"') { campo += '"'; i++; }
      else if (c === '"') comillas = false;
      else campo += c;
    } else if (c === '"') comillas = true;
    else if (c === ',') { fila.push(campo); campo = ''; }
    else if (c === '\n') { fila.push(campo); filas.push(fila); fila = []; campo = ''; }
    else if (c !== '\r') campo += c;
  }
  if (campo !== '' || fila.length) { fila.push(campo); filas.push(fila); }
  const [cab, ...resto] = filas;
  return resto.filter(f => f.some(x => x !== '')).map(f => Object.fromEntries(cab.map((k, i) => [k, f[i] ?? ''])));
}

const celda = v => /[",\n\r]/.test(v = String(v ?? '')) ? '"' + v.replace(/"/g, '""') + '"' : v;
const aCsv = (filas, columnas = COLUMNAS) =>
  [columnas, ...filas.map(f => columnas.map(k => f[k]))].map(f => f.map(celda).join(',')).join('\n') + '\n';

const leerCsv = ruta => parseCsv(fs.readFileSync(ruta, 'utf8').replace(/^﻿/, ''));
const escribirCsv = (ruta, filas, columnas) => fs.writeFileSync(ruta, aCsv(filas, columnas));

// Chromium propio por proceso (no el de :9333), para poder correr varias fuentes a la vez.
// HEADFUL=1 abre ventana, por si un sitio bloquea el modo headless.
// Reparto entre varias personas: cada doc_id cae siempre en la misma de n partes (1..n), sin coordinarse.
const parteDe = (docId, n) => crypto.createHash('md5').update(docId).digest().readUInt32BE(0) % n + 1;

async function abrir() {
  // Usa el Chromium más nuevo ya instalado en Linux; en otro sistema, el que instala `npx playwright-core install chromium`.
  const base = path.join(os.homedir(), '.cache/ms-playwright');
  const dir = fs.existsSync(base) && fs.readdirSync(base).filter(d => d.startsWith('chromium-')).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })).pop();
  const exe = dir && path.join(base, dir, 'chrome-linux64/chrome');
  const browser = await chromium.launch({
    ...(exe && fs.existsSync(exe) ? { executablePath: exe } : {}),
    headless: !process.env.HEADFUL,
  });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    acceptDownloads: true,
  });
  return { browser, context, page: await context.newPage() };
}

module.exports = { COLUMNAS, parseCsv, aCsv, leerCsv, escribirCsv, abrir, parteDe };

if (require.main === module) {
  const assert = require('assert');
  const filas = [{ doc_id: 'a-1', titulo_original: 'Cable, “X,” dijo "hola"\nsegunda línea', paginas: 3 }];
  const vuelta = parseCsv(aCsv(filas));
  assert.strictEqual(vuelta[0].titulo_original, filas[0].titulo_original);
  assert.strictEqual(vuelta[0].paginas, '3');
  assert.strictEqual(vuelta[0].agencia, '');
  const ids = Array.from({ length: 5000 }, (_, i) => 'doc-' + i), cuenta = [0, 0, 0, 0, 0];
  for (const id of ids) { const k = parteDe(id, 5); if (k !== parteDe(id, 5) || k < 1 || k > 5) throw new Error('parteDe'); cuenta[k - 1]++; }
  if (Math.min(...cuenta) < 800) throw new Error('reparto desbalanceado: ' + cuenta);
  console.log('csv ok');
}
