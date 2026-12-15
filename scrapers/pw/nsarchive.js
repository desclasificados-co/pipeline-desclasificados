// Inventario del National Security Archive – Colombia Documentation Project, con Playwright.
// Recorre el listado del proyecto Colombia (292), el de Chiquita Papers (313) y el listado general
// filtrado por región "South America" (lo que mencione Colombia/Chiquita), y de cada publicación
// saca sus documentos: ficha /document/... en el sitio nuevo, enlaces directos a PDF en el viejo.
//
//   node scrapers/pw/nsarchive.js             -> data/inventory/nsarchive_raw.csv (+ nsarchive_extra.csv)
//   node scrapers/pw/nsarchive.js --crudo f.json   reutiliza/guarda lo scrapeado (para ajustar reglas sin volver a pedir)
//   node scrapers/pw/nsarchive.js --validar   -> revisa el CSV y prueba 5 PDF al azar
//   node scrapers/pw/nsarchive.js --prueba    -> autochequeo de las reglas (sin red)
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { COLUMNAS, leerCsv, escribirCsv, abrir } = require('./comun');

const INV = path.join(__dirname, '../../data/inventory');
const SALIDA = path.join(INV, 'nsarchive_raw.csv');
const BASE = 'https://nsarchive.gwu.edu';
const LISTADOS = [
  [BASE + '/project/292/postings/all?', null],                                   // proyecto Colombia
  [BASE + '/project/313/postings/all?', null],                                   // Chiquita Papers
  [BASE + '/postings/all?field_regions_target_id=369&', /colombia|chiquita/i],   // todo South America, filtrado
];
// Slugs ya usados en piloto_v1.csv (mismos que build_piloto.py); el resto se deriva de la URL.
const SLUGS = { 'spy-vs-spy': 'spyvsspy', 'jimmy-carters-colombia-blacklist': 'carterblacklist', 'naming-names': 'namingnames' };

// ---------- reglas (mismas de build_piloto.py, con unas agencias más) ----------
const AGENCIAS = [
  [/^FBI\b/, 'FBI'], [/^DEA\b/, 'DEA'],
  [/\bCIA\b|Central Intelligence|Western Hemisphere Division/, 'CIA'],
  [/Embassy Bogot|Embassy Colombia/, 'U.S. Embassy Bogotá'],
  [/Embassy Caracas/, 'U.S. Embassy Caracas'],
  [/U\.S\. Embassy cable/, 'U.S. Embassy (sin ciudad)'],
  [/White House|the President|President Carter|President Gerald Ford|National Security Council|Brzezinski|Office of Drug Abuse Policy/, 'White House / NSC'],
  [/State Department|Department of State|Secretary of State|Senior Adviser/, 'U.S. Department of State'],
  [/\bArmy\b/, 'U.S. Army'],
  // añadidas para el resto del catálogo
  [/Defense Intelligence Agency|\bDIA\b/, 'DIA'],
  [/Southern Command|Southcom/i, 'U.S. Southern Command'],
  [/Department of Defense|Defense Department|\bDOD\b|Joint Chiefs/, 'U.S. Department of Defense'],
  [/Drug Enforcement Administration|\bDEA\b/, 'DEA'],
  [/Federal Bureau of Investigation|\bFBI\b/, 'FBI'],
  [/Securities and Exchange Commission|\bSEC\b/, 'SEC'],
  [/Department of Justice|Justice Department/, 'U.S. Department of Justice'],
  [/Chiquita/, 'Chiquita Brands'],
  [/Embassy/, 'U.S. Embassy (sin ciudad)'],
];
// Emisor = la primera entidad mencionada antes del título entre comillas.
const agencia = t => {
  const cab = t.split(/[“"]/)[0];
  const h = AGENCIAS.map(([re, n], i) => [cab.search(re), i, n]).filter(x => x[0] >= 0).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  return h.length ? h[0][2] : '';
};
const CLASIF = ['Top Secret', 'Secret', 'Confidential', 'Limited Official Use', 'Unclassified', 'classification unknown'];
const clasificacion = t => {
  const c = CLASIF.find(c => new RegExp('\\b' + c + '\\b', 'i').test(t));
  return !c ? '' : c === 'classification unknown' ? 'DESCONOCIDA' : c.toUpperCase();
};
const paginas = t => (t.match(/(\d+)\s*pp?\./) || [])[1] || '';
const TIPOS = [
  [/National Intelligence Estimate|\bS?NIE\b|Intelligence Estimate/i, 'estimación de inteligencia'],
  [/\bcable\b|telegram|\bairgram\b/i, 'cable'],
  [/memorandum of conversation|memcon/i, 'memorando de conversación'],
  [/\bmemo(randum)?\b/i, 'memorando'],
  [/\bletter\b/i, 'carta'],
  [/\be-?mail\b/i, 'correo'],
  [/\breport\b|\bassessment\b|\bstudy\b|\bbrief\b/i, 'informe'],
  [/testimony|deposition|affidavit|complaint|indictment|\bcourt\b/i, 'documento judicial'],
];
// ponytail: primer patrón que aparezca en el título; tipo_doc es orientativo, revisar a mano.
const tipoDoc = t => {
  const h = TIPOS.map(([re, n], i) => [t.search(re), i, n]).filter(x => x[0] >= 0).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  return h.length ? h[0][2] : '';
};

const MESES = 'jan feb mar apr may jun jul aug sep oct nov dec'.split(' ');
const M = '(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\\.?';
const p2 = n => String(n).padStart(2, '0');
const iso = (a, m, d) => a + (m >= 1 && m <= 12 ? '-' + p2(m) + (d >= 1 && d <= 31 ? '-' + p2(d) : '') : '');
// Fecha desde el nombre del PDF (AAAAMMDD, con 00 = no se sabe) o, si no, desde el texto.
function fecha(nombrePdf, texto) {
  let m = nombrePdf.match(/(?:^|\D)((?:19|20)\d{2})(\d{2})(\d{2})(?!\d)/);
  if (m) return iso(m[1], +m[2], +m[3]);
  const mes = s => MESES.indexOf(s.slice(0, 3).toLowerCase()) + 1;
  if ((m = texto.match(new RegExp(M + '\\s+(\\d{1,2}),?\\s+((?:19|20)\\d{2})')))) return iso(m[3], mes(m[1]), +m[2]);
  if ((m = texto.match(new RegExp('(\\d{1,2})\\s+' + M + ',?\\s+((?:19|20)\\d{2})')))) return iso(m[3], mes(m[2]), +m[1]);
  if ((m = texto.match(new RegExp(M + ',?\\s+((?:19|20)\\d{2})')))) return iso(m[2], mes(m[1]));
  return '';
}

function slug(url) {
  const fijo = Object.keys(SLUGS).find(k => url.includes('/' + k));
  if (fijo) return SLUGS[fijo];
  let m = url.match(/NSAEBB(\d+)/);
  if (m) return 'ebb' + m[1];
  if ((m = url.match(/nsarchive2[^/]*\/news\/(\d+)/))) return 'news' + m[1];
  return url.replace(/\/$/, '').split('/').pop().replace(/\.html?$/, '').split('-').slice(0, 3).join('').toLowerCase().replace(/[^a-z0-9]/g, '');
}
const docId = (f, sl, n) => `nsarchive-${f.replace(/-/g, '').padEnd(8, '0')}-${sl}-${p2(n)}`;

// Numera los documentos de una publicación: respeta "Document N"; a los que no lo traen
// (o lo repiten) les da los números siguientes al mayor.
function numerar(docs) {
  const usados = new Set();
  for (const d of docs) if (d.n && !usados.has(+d.n)) { d.num = +d.n; usados.add(d.num); }
  let libre = Math.max(0, ...usados);
  for (const d of docs) if (!d.num) d.num = ++libre;
}

// ---------- scraping ----------
const dormir = ms => new Promise(r => setTimeout(r, ms));
const limpio = s => (s || '').replace(/\s+/g, ' ').trim();

// Pide solo el primer KB y mira la firma %PDF-.
async function esPdf(context, url) {
  for (let i = 0; i < 3; i++) {
    try {
      const r = await context.request.get(url, { headers: { Range: 'bytes=0-1023' }, timeout: 120000 });
      if (r.status() !== 429 && r.status() < 500) return (await r.body()).subarray(0, 5).toString() === '%PDF-';
    } catch (e) { /* reintenta */ }
    await dormir(5000 * (i + 1));
  }
  return false;
}

async function scrapear() {
  const { browser, page } = await abrir();
  const fallos = [], externos = [];
  // Una petición a la vez, 1 s de pausa, reintento con espera solo ante 429/5xx o error de red.
  async function ir(url) {
    for (let i = 0; ; i++) {
      let st = 0;
      try { st = (await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 })).status(); } catch (e) { st = 0; }
      await dormir(1000);
      if (st && st < 400) return true;
      if ((st && st !== 429 && st < 500) || i >= 2) { fallos.push(`${st || 'error'} ${url}`); console.log('FALLO', st, url); return false; }
      await dormir(5000 * (i + 1));
    }
  }

  // 1) publicaciones
  const pubs = new Map(), blogs = [];
  for (const [base, filtro] of LISTADOS) {
    for (let p = 0; p < 100; p++) {
      if (!await ir(base + 'page=' + p)) break;
      const filas = await page.$$eval('.views-row a.full-item-rollover', as => as.map(a => ({
        url: a.href, titulo: a.querySelector('.views-field-title')?.textContent || '',
        fecha: (a.querySelector('time')?.getAttribute('datetime') || '').slice(0, 10) })));
      if (!filas.length) break;
      for (const f of filas) {
        f.titulo = limpio(f.titulo);
        if (filtro && !filtro.test(f.url + f.titulo)) continue;
        // Los blog-post redirigen a WordPress, que responde con un chequeo de navegador (403): no se recorren.
        if (f.url.includes('/blog-post/')) { if (!blogs.includes(f.url)) blogs.push(f.url); continue; }
        const k = f.fecha + '|' + f.titulo.toLowerCase().replace(/[^a-z0-9]/g, '');
        if (![...pubs.values()].some(x => x.url === f.url) && !pubs.has(k)) pubs.set(k, f);
      }
    }
  }
  const lista = [...pubs.values()].sort((a, b) => a.fecha.localeCompare(b.fecha));   // de la más vieja a la más nueva
  console.log(`${lista.length} publicaciones, ${blogs.length} blog-post sin recorrer`);

  // 2) documentos; un documento pertenece a la publicación más antigua que lo lista
  const vistas = new Set(), fichas = new Set(), docs = [];
  for (const pub of lista) {
    if (!await ir(pub.url)) continue;
    pub.url = page.url();                       // los /legacy-posting/ redirigen a nsarchive2
    if (vistas.has(pub.url)) { pub.dup = true; continue; }
    vistas.add(pub.url);
    const antes = docs.length;
    const enlacesPdf = async () => (await page.$$eval('a[href]', as => as.filter(a => /\.pdf($|[?#])/i.test(a.href)).map(a => {
      const txt = e => e.innerText.replace(/\s+/g, ' ').trim();
      let b = a.closest('p,li,td,dd,blockquote') || a.parentElement; const at = txt(a);
      // celda que solo contiene el enlace (tablas de los EBB viejos): la descripción está en la fila
      if (txt(b).length <= at.length + 3 && a.closest('tr')) b = a.closest('tr');
      let t = txt(b);
      // bloque gigante (tabla de maquetación): quedarse con el enlace y lo que le sigue
      if (t.length > 1500) t = t.slice(Math.max(0, t.indexOf(at)), t.indexOf(at) + 300);
      return { pdf: a.href.split('#')[0], titulo: t, ancla: at };
    }))).filter(x => {
      // PDF de otros sitios (cia.gov, gao.gov, sentencias...) son referencias, no documentos publicados por el NSA
      const propio = /(^|\.)gwu\.edu$/.test(new URL(x.pdf).hostname);
      if (!propio && !externos.includes(x.pdf)) externos.push(x.pdf);
      return propio;
    });
    const pdfs = [];                            // enlaces directos a PDF (sitio viejo, o sueltos en el nuevo)
    if (pub.url.startsWith(BASE + '/')) {
      const refs = await page.$$eval(`a[href^="${BASE}/document/"], a[href^="/document/"]`, as => as.map(a => ({
        url: a.href.split(/[?#]/)[0],
        n: (a.closest('article.media--type-document')?.querySelector('.field--name-field-section')?.textContent.match(/\d+/) || [])[0] })));
      pdfs.push(...(await enlacesPdf()).map(x => ({ ...x, ficha: pub.url })));
      for (const r of refs) {
        if (fichas.has(r.url)) { const d = docs.find(d => d.ficha === r.url); if (d && !d.n && r.n && d.pub === pub) d.n = r.n; continue; }
        fichas.add(r.url);
        if (!await ir(r.url)) continue;
        const d = await page.evaluate(() => ({
          titulo: document.querySelector('h1.page-title')?.textContent || '',
          pdf: document.querySelector('.view-pdf a')?.href || document.querySelector('iframe.pdf')?.dataset.src || '',
          fecha: (document.querySelector('.document-metadata .field--name-field-date time')?.getAttribute('datetime') || '').slice(0, 10),
          fuente: document.querySelector('.document-metadata .field--name-field-source .field__item')?.textContent || '' }));
        if (d.pdf && docs.some(x => x.pdf === d.pdf)) continue;   // mismo PDF con otra ficha en una publicación anterior
        docs.push({ ...d, titulo: limpio(d.titulo), fuente: limpio(d.fuente), ficha: r.url, n: r.n, pub });
      }
    } else {
      pdfs.push(...(await enlacesPdf()).map(x => ({ ...x, ficha: pub.url })));
      // EBB viejos partidos en varias páginas (p. ej. NSAEBB69: part1.html, part2.html...): un nivel
      const dir = pub.url.replace(/[^/]*$/, '');
      const subs = await page.$$eval('a[href]', (as, dir) => [...new Set(as.map(a => a.href.split('#')[0]))]
        .filter(h => h.startsWith(dir) && /\.html?$/i.test(h) && !h.slice(dir.length).includes('/')), dir);
      for (const s of subs) {
        if (vistas.has(s)) continue;
        vistas.add(s);
        if (await ir(s)) pdfs.push(...(await enlacesPdf()).map(x => ({ ...x, ficha: page.url() })));
      }
    }
    // Un PDF suele estar enlazado varias veces (en el relato y en la lista de documentos):
    // ponytail: se usa el bloque que empieza por "Document N"; si no hay, la última aparición con texto.
    const porPdf = new Map();
    for (const x of pdfs) porPdf.set(x.pdf, [...(porPdf.get(x.pdf) || []), x]);
    for (const [pdf, oc] of porPdf) {
      if (docs.some(d => d.pdf === pdf)) continue;
      const largas = oc.filter(x => x.titulo.length > 30);
      const x = largas.find(x => /^Docume?nto?s?\s*\d/i.test(x.titulo)) || largas.at(-1) || oc.at(-1);
      const n = oc.map(x => (x.titulo.match(/^Docume?nto?\s*(\d{1,3})\b/i) || x.ancla.match(/^(?:Docume?nto?\s*)?(\d{1,3})$/i) || [])[1]).find(Boolean);
      const titulo = (x.titulo.length > 30 ? x.titulo : `${pub.titulo} — ${x.titulo}`).slice(0, 300);
      docs.push({ titulo, pdf, fecha: fecha(decodeURIComponent(pdf.split('/').pop()), x.titulo), fuente: '', ficha: x.ficha, pub, n });
    }
    console.log(String(docs.length - antes).padStart(4), pub.fecha, pub.url);
  }
  // 3) cada PDF debe ser un PDF de verdad: los EBB viejos tienen enlaces rotos que responden 200 con HTML
  for (const d of docs.filter(d => d.pdf)) {
    d.pdfOk = await esPdf(page.context(), d.pdf);
    if (!d.pdfOk) console.log('NO ES PDF', d.pdf);
    await dormir(1000);
  }
  await browser.close();
  return { lista, docs: docs.map(d => ({ ...d, pub: lista.indexOf(d.pub) })), blogs, fallos, externos };
}

// ---------- filas del inventario ----------
function construir({ lista, docs }) {
  const piloto = Object.fromEntries(leerCsv(path.join(INV, 'piloto_v1.csv')).map(r => [r.url_ficha, r.doc_id]));
  const slugs = lista.map(p => slug(p.url));
  const filas = [], extra = [];
  lista.forEach((pub, i) => {
    const suyos = docs.filter(d => d.pub === i && d.pdfOk !== false);   // fuera los enlaces rotos
    numerar(suyos);
    for (const d of suyos) {
      // sitio nuevo: si la ficha no trae fecha, se intenta con el título
      const f = d.fecha || fecha('', d.titulo);
      const id = piloto[d.ficha] || docId(f, slugs[i], d.num);
      filas.push({ doc_id: id, fuente: 'nsarchive', coleccion: 'National Security Archive — ' + pub.titulo, fecha_doc: f,
        agencia: agencia(d.titulo), titulo_original: d.titulo, url_pdf_oficial: d.pdf, url_ficha: d.ficha,
        clasificacion_original: clasificacion(d.titulo), paginas: paginas(d.titulo), tipo_doc: tipoDoc(d.titulo) });
      extra.push({ doc_id: id, fuente_archivo: d.fuente, url_publicacion: pub.url, fecha_publicacion: pub.fecha, n_doc: d.num });
    }
  });
  return { filas, extra };
}

function validar(filas) {
  const ids = filas.map(f => f.doc_id);
  const rep = ids.filter((x, i) => ids.indexOf(x) !== i);
  assert(!rep.length, 'doc_id duplicados: ' + rep.slice(0, 5));
  for (const f of filas) {
    assert(/^[\w.-]+$/.test(f.doc_id), 'doc_id raro: ' + f.doc_id);
    assert(/^$|^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$/.test(f.fecha_doc), `fecha inválida ${f.doc_id}: ${f.fecha_doc}`);
  }
}

(async () => {
  const arg = k => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] || true : null; };

  if (arg('prueba')) {
    assert.strictEqual(agencia('U.S. Embassy Bogota cable to DEA, “ZE-75-0012,” Secret, February 26, 1975, 4 pp.'), 'U.S. Embassy Bogotá');
    assert.strictEqual(clasificacion('CIA Memorandum, “X,” Top Secret, 45 pp.'), 'TOP SECRET');
    assert.strictEqual(paginas('“X,” Secret/Noforn, 1 p.'), '1');
    assert.strictEqual(tipoDoc('U.S. Embassy Caracas cable, “Office Space”'), 'cable');
    assert.strictEqual(fecha('19930300-cia.pdf', ''), '1993-03');
    assert.strictEqual(fecha('19930000.pdf', ''), '1993');
    assert.strictEqual(fecha('doc1.pdf', 'Document 1: U.S. Embassy Bogotá, Procedures, February 7, 1994, CONFIDENTIAL, 7 pp.'), '1994-02-07');
    assert.strictEqual(fecha('doc1.pdf', 'sin fecha'), '');
    assert.strictEqual(slug('https://nsarchive.gwu.edu/briefing-book/colombia/2025-09-03/spy-vs-spy-scenes-cold-war-colombia-1963-72'), 'spyvsspy');
    assert.strictEqual(slug('https://nsarchive2.gwu.edu/NSAEBB/NSAEBB408/'), 'ebb408');
    assert.strictEqual(docId('1975-01-29', 'namingnames', 1), 'nsarchive-19750129-namingnames-01');
    assert.strictEqual(docId('1993-03', 'ebb243', 10), 'nsarchive-19930300-ebb243-10');
    const d = [{ n: '2' }, {}, { n: '2' }, { n: '1' }]; numerar(d);
    assert.deepStrictEqual(d.map(x => x.num), [2, 3, 4, 1]);
    return console.log('reglas ok');
  }

  if (arg('validar')) {
    const txt = fs.readFileSync(SALIDA, 'utf8');
    assert.strictEqual(txt.split('\n')[0], COLUMNAS.join(','), 'columnas fuera de orden');
    const filas = leerCsv(SALIDA);
    validar(filas);
    const conPdf = filas.filter(f => f.url_pdf_oficial).sort(() => Math.random() - 0.5).slice(0, 5);
    const { browser, context } = await abrir();
    let ok = 0;
    for (const f of conPdf) {
      const bien = await esPdf(context, f.url_pdf_oficial);
      console.log(bien ? 'PDF ok ' : 'NO PDF ', f.doc_id, f.url_pdf_oficial);
      if (bien) ok++;
      await dormir(1000);
    }
    await browser.close();
    return console.log(`filas ${filas.length}, doc_id únicos ${new Set(filas.map(f => f.doc_id)).size}, con_pdf ${filas.filter(f => f.url_pdf_oficial).length}, con_fecha ${filas.filter(f => f.fecha_doc).length}, PDF probados ${ok}/${conPdf.length}`);
  }

  const crudo = arg('crudo');
  const datos = crudo && fs.existsSync(crudo) ? JSON.parse(fs.readFileSync(crudo, 'utf8')) : await scrapear();
  if (crudo && !fs.existsSync(crudo)) fs.writeFileSync(crudo, JSON.stringify(datos));
  const { filas, extra } = construir(datos);
  validar(filas);
  escribirCsv(SALIDA, filas);
  // Lo que no cabe en las columnas comunes: fuente de archivo y publicación de origen.
  escribirCsv(path.join(INV, 'nsarchive_extra.csv'), extra, Object.keys(extra[0]));
  console.log(`${filas.length} documentos -> ${SALIDA}`);
  console.log(`sin PDF ${filas.filter(f => !f.url_pdf_oficial).length}, sin fecha ${filas.filter(f => !f.fecha_doc).length}, fallos ${datos.fallos.length}, ` +
    `blog-post sin recorrer ${datos.blogs.length}, PDF externos omitidos ${datos.externos.length}, enlaces rotos omitidos ${datos.docs.filter(d => d.pdfOk === false).length}`);
  datos.fallos.forEach(f => console.log('  FALLO', f));
})().catch(e => { console.error(e); process.exit(1); });
