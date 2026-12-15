// Inventario de los documentos desclasificados de EE. UU. en el Archivo de la Comisión de la Verdad
// (fondo 1000164-OEMB, "Proyecto de Documentación Colombia", donado por el National Security Archive).
//   node scrapers/pw/cev.js            -> data/inventory/cev_raw.csv (reanudable: vuelve a correrlo si se corta)
//
// La web es una SPA sobre una API JSON (api.archivo.comisiondelaverdad.co). POST /api/search devuelve
// siempre 10 resultados por página y no deja pasar de from=9990, así que se recorre por grupos de carpetas
// que quepan en esa ventana. El PDF público de cada recurso está en S3: web_files/documents/<idmongo>.pdf
// (los .doc/.docx también están convertidos a PDF ahí).
// Los únicos metadatos por documento son el nombre de archivo y la carpeta: fecha y agencia se deducen del
// nombre de archivo cuando lo permite (p. ej. 20081107-DOS-40453.PDF) y si no quedan vacías.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { abrir, leerCsv, escribirCsv } = require('./comun.js');

const WEB = 'https://archivo.comisiondelaverdad.co';
const API = 'https://api.archivo.comisiondelaverdad.co/api';
const S3 = 'https://nd-lucy-cdt-archive.s3.amazonaws.com/web_files/documents/';
const FONDO = '1000164-OEMB';
const VENTANA = 10000; // from + 10 no puede pasar de aquí
const SALIDA = path.join(__dirname, '../../data/inventory/cev_raw.csv');
const ESTADO = SALIDA.replace(/\.csv$/, '.estado.json'); // progreso; se borra al terminar bien

const pausa = ms => new Promise(r => setTimeout(r, ms));

// Fecha del documento a partir del nombre de archivo: AAAAMMDD al principio (00 = día o mes desconocido).
function fechaDe(nombre) {
  const m = /^((?:19|20)\d\d)(\d\d)(\d\d)(?!\d)/.exec(nombre);
  if (!m || +m[1] < 1940 || +m[1] > 2022 || +m[2] > 12 || +m[3] > 31) return '';
  if (m[2] === '00') return m[1];
  return m[3] === '00' ? `${m[1]}-${m[2]}` : `${m[1]}-${m[2]}-${m[3]}`;
}

// Agencia solo si el nombre de archivo trae su sigla en mayúsculas como palabra suelta.
const AGENCIAS = { DOS: 'Department of State', DIA: 'Defense Intelligence Agency', CIA: 'Central Intelligence Agency',
  DEA: 'Drug Enforcement Administration', FBI: 'Federal Bureau of Investigation', DOD: 'Department of Defense',
  NSC: 'National Security Council', USAID: 'USAID', DOJ: 'Department of Justice', SOUTHCOM: 'US Southern Command' };
function agenciaDe(nombre) {
  const m = new RegExp(`(?:^|[^A-Za-z])(${Object.keys(AGENCIAS).join('|')})(?![A-Za-z])`).exec(nombre);
  return m ? AGENCIAS[m[1]] : '';
}

assert.strictEqual(fechaDe('20081107-DOS-40453.PDF'), '2008-11-07');
assert.strictEqual(fechaDe('19970400a.pdf'), '1997-04');
assert.strictEqual(fechaDe('4_207148.tif'), '');
assert.strictEqual(fechaDe('199412201.pdf'), '');
assert.strictEqual(agenciaDe('20081107-DOS-40453.PDF'), 'Department of State');
assert.strictEqual(agenciaDe('DIAGNOSTICO.pdf'), '');

function aFila(hit) {
  const d = hit._source.document;
  const r = (d.records || [])[0];
  if (!r || !r.idmongo) return null;
  const nombre = path.posix.basename(r.filename || d.metadata.firstLevel.title);
  // carpeta dentro de la entrega del NSA: .../NationalSecurityArchive/<entrega>/<carpetas>/<archivo>
  const carpeta = (r.filename || '').split('/NationalSecurityArchive/')[1]?.split('/').slice(1, -1).join(' / ') || '';
  return {
    doc_id: 'cev-' + d.ident, fuente: 'cev',
    coleccion: 'NSA Proyecto de Documentación Colombia' + (carpeta ? ' / ' + carpeta : ''),
    fecha_doc: fechaDe(nombre), agencia: agenciaDe(nombre), titulo_original: nombre,
    url_pdf_oficial: S3 + r.idmongo + '.pdf', url_ficha: `${WEB}/explora/detalle/${d.ident}`,
    clasificacion_original: '', paginas: '', tipo_doc: '',
  };
}

(async () => {
  const { browser, page } = await abrir();
  // Las llamadas a la API salen de la propia página (mismo origen y CORS que la web real).
  await page.goto(WEB, { waitUntil: 'domcontentloaded', timeout: 60000 });

  // Una petición a la vez, 1 s de pausa, reintentos con espera creciente. Un 401/403/429 no se evade: se para.
  async function api(ruta, cuerpo) {
    for (let intento = 1; ; intento++) {
      await pausa(1000);
      const [status, texto] = await page.evaluate(async ([url, cuerpo]) => {
        try {
          const r = await fetch(url, cuerpo ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(cuerpo) } : {});
          return [r.status, await r.text()];
        } catch (e) { return [0, String(e)]; }
      }, [API + ruta, cuerpo]);
      if ([401, 403, 429].includes(status)) throw new Error(`BLOQUEO: la API respondió ${status} en ${ruta}`);
      if (status === 200) try { return JSON.parse(texto); } catch {}
      if (intento >= 5) throw new Error(`sin respuesta válida de ${ruta} (status ${status}): ${texto.slice(0, 200)}`);
      console.log(`  reintento ${intento} (${status})`);
      await pausa(5000 * intento);
    }
  }
  const buscar = (fondo, from) => api('/search', { user: 1, source: 'museo', q: '', from, size: 10, fondo, place: 'explora', tipo: 'Documento' });

  const hijos = await api(`/resource-groups/get-all-children?ident=${FONDO}`);
  const carpetas = [...new Set([FONDO, ...hijos.map(h => h.id)])];

  const filas = new Map(fs.existsSync(SALIDA) ? leerCsv(SALIDA).map(f => [f.doc_id, f]) : []);
  const estado = fs.existsSync(ESTADO) ? JSON.parse(fs.readFileSync(ESTADO, 'utf8')) : {}; // grupo -> siguiente from
  const guardar = () => { escribirCsv(SALIDA, [...filas.values()]); fs.writeFileSync(ESTADO, JSON.stringify(estado)); };
  let esperados = 0, sinPdf = 0;

  // Recorre un grupo de carpetas; si no cabe en la ventana de 10 000, lo parte en dos.
  async function recorrer(grupo) {
    const clave = `${grupo[0]}+${grupo.length}`;
    let from = estado[clave] || 0;
    let r = await buscar(grupo, Math.min(from, VENTANA - 10));
    const total = r.total.value;
    if (total > VENTANA) {
      if (grupo.length === 1) throw new Error(`la carpeta ${grupo[0]} tiene ${total} documentos: no cabe en la ventana`);
      await recorrer(grupo.slice(0, grupo.length >> 1));
      return recorrer(grupo.slice(grupo.length >> 1));
    }
    esperados += total;
    console.log(`grupo ${clave}: ${total} documentos, desde ${from}`);
    for (let pag = 0; from < total; pag++) {
      if (pag) r = await buscar(grupo, from);
      if (!r.hits || !r.hits.length) break;
      for (const h of r.hits) { const f = aFila(h); if (f) filas.set(f.doc_id, f); else sinPdf++; }
      estado[clave] = from += r.hits.length;
      if (pag % 20 === 19) { guardar(); console.log(`  ${from}/${total} (inventario: ${filas.size})`); }
    }
    guardar();
  }

  try {
    await recorrer(carpetas);
    fs.rmSync(ESTADO, { force: true });
    console.log(`listo: ${filas.size} filas en ${SALIDA}; la API anunciaba ${esperados}; ${sinPdf} sin archivo`);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e.message); process.exit(1); });
