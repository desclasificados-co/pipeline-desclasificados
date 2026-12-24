// Descarga los PDF del CIA Reading Room. Mismo contrato que descargar.js (destino, manifest, reanudable),
// pero cada PDF se pide con fetch() DENTRO de una página del sitio ya abierta: context.request recibe la
// portada HTML en vez del PDF (Akamai), y el fetch de la página sí lleva la sesión del navegador.
//
//   node scrapers/pw/descargar_cia.js --inventario data/inventory/cia_raw.csv --salida ../pdfs
//        [--minutos 9] [--pausa 1000] [--relevancia alta] [--con-fecha] [--max N]
//   --con-fecha: solo filas con fecha_doc (ficha ya leída), para no dejar en sin-fecha/ lo que luego tendrá año.
//
// Si aparece 403/429 o varios "no_es_pdf" seguidos, para y lo dice (código 3): no se evade nada.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { leerCsv, abrir } = require('./comun');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const inventario = arg('inventario'), salida = arg('salida');
const limiteMs = Number(arg('minutos', 9)) * 60000, pausa = Number(arg('pausa', 1000));
const nivel = arg('relevancia'), max = Number(arg('max', Infinity)), conFecha = process.argv.includes('--con-fecha');
if (!inventario || !salida) { console.error('uso: descargar_cia.js --inventario <csv> --salida <dir>'); process.exit(2); }

const INICIO = 'https://www.cia.gov/readingroom/';
const TROZO = 3 * 1024 * 1024;   // múltiplo de 3: el base64 de cada trozo no lleva relleno intermedio
const manifest = inventario.replace(/(_raw)?\.csv$/, '') + '_manifest.csv';
const COLS = ['doc_id', 'ruta', 'sha256', 'bytes', 'estado', 'url_pdf_oficial'];
const anotar = f => {
  if (!fs.existsSync(manifest)) fs.writeFileSync(manifest, COLS.join(',') + '\n');
  fs.appendFileSync(manifest, COLS.map(k => /[",\n]/.test(String(f[k] ?? '')) ? '"' + String(f[k]).replace(/"/g, '""') + '"' : (f[k] ?? '')).join(',') + '\n');
};
// Idéntica a la de descargar.js.
const destino = d => path.join(salida, /^\d{4}/.test(d.fecha_doc) ? d.fecha_doc.slice(0, 4) : 'sin-fecha',
  d.fuente || 'otra', d.doc_id.replace(/[^\w.-]+/g, '_') + '.pdf');

const dormir = ms => new Promise(r => setTimeout(r, ms));
class Bloqueo extends Error {}

// Abre la portada de la sala de lectura; el intersticial de Akamai lo pasa solo el navegador.
async function entrar(page) {
  const r = await page.goto(INICIO, { waitUntil: 'domcontentloaded', timeout: 60000 });
  if (r && [403, 429].includes(r.status())) throw new Bloqueo('HTTP ' + r.status() + ' en la portada');
  for (let i = 0; i < 10; i++) {
    if (/readingroom/.test(page.url()) && /Reading Room/i.test(await page.title().catch(() => ''))) return;
    await dormir(2000);
  }
  throw new Bloqueo('la portada no cargó (¿intersticial o captcha?): ' + page.url());
}

// fetch en la página; el cuerpo se queda en window.__pdf y se trae a Node por trozos en base64.
async function bajar(page, url) {
  const r = await page.evaluate(async u => {
    const resp = await fetch(u, { credentials: 'include' });
    window.__pdf = await resp.blob();
    const cab = new TextDecoder('latin1').decode(await window.__pdf.slice(0, 5).arrayBuffer());
    return { status: resp.status, bytes: window.__pdf.size, cab };
  }, url);
  if (r.status !== 200 || r.cab !== '%PDF-') return r;
  const partes = [];
  for (let i = 0; i < r.bytes; i += TROZO) {
    const b64 = await page.evaluate(([a, b]) => new Promise((ok, mal) => {
      const fr = new FileReader();
      fr.onload = () => ok(fr.result.slice(fr.result.indexOf(',') + 1)); fr.onerror = () => mal(fr.error);
      fr.readAsDataURL(window.__pdf.slice(a, b));
    }), [i, i + TROZO]);
    partes.push(Buffer.from(b64, 'base64'));
  }
  r.cuerpo = Buffer.concat(partes);
  if (r.cuerpo.length !== r.bytes) throw new Error(`incompleto: ${r.cuerpo.length} de ${r.bytes} bytes`);
  return r;
}

(async () => {
  const docs = leerCsv(inventario).filter(d => d.doc_id && d.url_pdf_oficial && (!nivel || d.relevancia === nivel) && (!conFecha || d.fecha_doc));
  // Ya bajado = está en su destino, o el manifest lo da por ok en otra carpeta (la fecha se llenó después).
  const yaOk = new Set(!fs.existsSync(manifest) ? [] : leerCsv(manifest)
    .filter(m => m.estado === 'ok' && fs.existsSync(path.join(salida, m.ruta))).map(m => m.doc_id));
  const pendientes = docs.filter(d => !fs.existsSync(destino(d)) && !yaOk.has(d.doc_id));
  console.log(`inventario ${docs.length}, ya bajados ${docs.length - pendientes.length}, pendientes ${pendientes.length}`);
  if (!pendientes.length) return;
  const { browser, page } = await abrir();
  const inicio = performance.now();
  let ok = 0, fallos = 0, vistos = 0, rachaHtml = 0, bytes = 0;
  try {
    await entrar(page);
    for (const d of pendientes) {
      if (performance.now() - inicio > limiteMs || vistos >= max) break;
      vistos++;
      const ruta = destino(d);
      let estado = '';
      for (let intento = 0; intento < 3; intento++) {
        if (intento) await dormir(5000 * intento);
        try {
          const r = await bajar(page, d.url_pdf_oficial);
          if (r.status === 404) { estado = 'http_404'; break; }
          if (r.status === 403 || r.status === 429) {
            if (intento === 2) throw new Bloqueo(`HTTP ${r.status} sostenido en ${d.url_pdf_oficial}`);
            estado = 'http_' + r.status; await dormir(30000); await entrar(page); continue;
          }
          if (r.status !== 200) { estado = 'http_' + r.status; continue; }
          if (!r.bytes) { estado = 'vacio_en_origen'; break; }   // 200 application/pdf con 0 bytes: el archivo está vacío en el sitio
          if (!r.cuerpo) { estado = 'no_es_pdf'; await entrar(page); continue; }   // volvió el intersticial o la portada
          fs.mkdirSync(path.dirname(ruta), { recursive: true });
          fs.writeFileSync(ruta + '.part', r.cuerpo, { flush: true });   // flush: sin esto un apagón deja el PDF en 0 bytes
          fs.renameSync(ruta + '.part', ruta);
          anotar({ doc_id: d.doc_id, ruta: path.relative(salida, ruta), sha256: crypto.createHash('sha256').update(r.cuerpo).digest('hex'), bytes: r.bytes, estado: 'ok', url_pdf_oficial: d.url_pdf_oficial });
          bytes += r.bytes; estado = 'ok'; break;
        } catch (e) {
          if (e instanceof Bloqueo) throw e;
          estado = 'error: ' + e.message.split('\n')[0].slice(0, 120);
          await entrar(page).catch(x => { if (x instanceof Bloqueo) throw x; });   // la sesión se cayó: se re-navega
        }
      }
      if (estado === 'ok') { ok++; rachaHtml = 0; }
      else {
        fallos++; anotar({ doc_id: d.doc_id, estado, url_pdf_oficial: d.url_pdf_oficial }); console.log('FALLO', d.doc_id, estado);
        if (estado === 'no_es_pdf' && ++rachaHtml >= 5) throw new Bloqueo('5 documentos seguidos devolvieron HTML en vez de PDF');
      }
      if (vistos % 25 === 0) console.log(`${vistos}/${pendientes.length} · ok ${ok} · ${(bytes / 1e6).toFixed(1)} MB`);
      await dormir(pausa);
    }
  } catch (e) {
    if (!(e instanceof Bloqueo)) throw e;
    console.log('BLOQUEO, se para aquí:', e.message);
    process.exitCode = 3;
  } finally { await browser.close(); }
  console.log(`ok ${ok} (${(bytes / 1e6).toFixed(1)} MB), fallos ${fallos}, SIN_INTENTAR ${pendientes.length - vistos}`);
})().catch(e => { console.error(e); process.exit(1); });
