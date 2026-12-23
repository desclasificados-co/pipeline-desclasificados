// Inventario de documentos sobre Colombia en el CIA FOIA Electronic Reading Room.
//   node scrapers/pw/cia_readingroom.js [--minutos 40] [--pausa 1000] [--salida data/inventory/cia_raw.csv]
//
// Recorre, en este orden (PASOS): búsquedas por título, búsquedas de texto específicas, las fichas de
// relevancia alta, las búsquedas de texto grandes y por último las fichas de relevancia media.
// Reanudable: el progreso vive en logs/cia_readingroom_estado.json (página siguiente de cada consulta y
// ficha ya leída de cada documento). Se corta solo a los --minutos; al volver a correrlo sigue donde iba.
// El CSV se reescribe en cada guardado. Sin argumentos de red: `--solo-csv` regenera el CSV del estado.
//
// El sitio pone un intersticial de Akamai que un navegador normal pasa solo; por eso se navega con
// page.goto (context.request recibe la portada en vez de los resultados). Si deja de pasar, el script
// para y lo dice: no se evade nada.
const fs = require('fs');
const path = require('path');
const { COLUMNAS, escribirCsv, abrir } = require('./comun');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const RAIZ = path.join(__dirname, '../..');
const SALIDA = path.resolve(arg('salida', path.join(RAIZ, 'data/inventory/cia_raw.csv')));
const ESTADO = path.join(RAIZ, 'logs/cia_readingroom_estado.json');
const limiteMs = Number(arg('minutos', 40)) * 60000, pausa = Number(arg('pausa', 1000));
const BASE = 'https://www.cia.gov/readingroom';

// 't:' = búsqueda por título (búsqueda avanzada, campo label); 'q:' = texto completo.
const PASOS = [
  ...['Colombia', 'Colombian', 'Bogota', 'FARC', 'M-19', 'Medellin', 'Cali cartel', 'Bogotazo', 'Betancur', 'Turbay',
    'Lleras', 'Rojas Pinilla', 'Gaitan', 'Lopez Michelsen', 'Barco', 'Gaviria', 'Escobar', 'ELN'].map(c => 't:' + c),
  ...['"La Violencia"', 'Bogotazo', 'Medellin cartel', 'Cali cartel', 'M-19', 'Gaviria', 'Gaitan', 'Lopez Michelsen',
    'Turbay', 'Rojas Pinilla', 'Barco', 'Betancur', 'Escobar', 'Lleras'].map(c => 'q:' + c),
  'fichas:alta',
  // "narcotics Colombia" no va: la búsqueda es AND, así que es un subconjunto de "Colombia".
  ...['Colombia', 'Bogota', 'Colombian', 'FARC', 'ELN'].map(c => 'q:' + c),
  'fichas:media',
];

// alta = el título nombra a Colombia/Bogotá o a un actor inequívocamente colombiano.
const ALTA = /colombia|bogot[aá]|\bfarc\b|\bm-19\b|medell[ií]n|cali cartel|betancur|turbay|lleras|rojas pinilla|gait[aá]n|l[oó]pez michelsen/i;
const relevancia = d => ALTA.test(d.titulo) ? 'alta' : 'media';

const CLASIF = { U: 'UNCLASSIFIED', C: 'CONFIDENTIAL', S: 'SECRET', T: 'TOP SECRET', TS: 'TOP SECRET', R: 'RESTRICTED' };
const TIPO = { MEMO: 'memorando', REPORT: 'informe', CABLE: 'cable', LETTER: 'carta', NIE: 'estimación de inteligencia',
  SNIE: 'estimación de inteligencia', IR: 'informe de inteligencia', IM: 'memorando de inteligencia', MF: 'memorando',
  NOTES: 'notas', SUMMARY: 'resumen', STUDY: 'estudio', MAP: 'mapa', BULL: 'boletín', NSPR: 'recorte de prensa' };

const idDe = slug => (slug.startsWith('cia-') ? '' : 'cia-') + slug;

function aFila(slug, d) {
  const f = d.ficha || {};
  // Sin ficha leída, el PDF de los CREST se deduce del número (docs/<NÚMERO>.pdf); el resto queda vacío.
  const pdf = f.pdf || (!d.ficha && /^cia-rdp/.test(slug) ? `${BASE}/docs/${slug.toUpperCase()}.pdf` : '');
  return {
    doc_id: idDe(slug), fuente: 'cia', coleccion: f.coleccion || '', fecha_doc: f.fecha || '', agencia: 'CIA',
    titulo_original: f.titulo || d.titulo, url_pdf_oficial: pdf, url_ficha: `${BASE}/document/${slug}`,
    clasificacion_original: CLASIF[f.clasif] || f.clasif || '', paginas: f.paginas || '',
    tipo_doc: TIPO[f.tipo] || (f.tipo || '').toLowerCase(), relevancia: relevancia(d),
  };
}

const estado = fs.existsSync(ESTADO) ? JSON.parse(fs.readFileSync(ESTADO, 'utf8')) : { listas: {}, docs: {} };
const ordenados = () => Object.entries(estado.docs)
  .sort(([, a], [, b]) => (relevancia(a) > relevancia(b)) - (relevancia(a) < relevancia(b)) || a.orden - b.orden);

function guardar() {
  fs.mkdirSync(path.dirname(ESTADO), { recursive: true });
  fs.writeFileSync(ESTADO + '.part', JSON.stringify(estado), { flush: true }); fs.renameSync(ESTADO + '.part', ESTADO);
  escribirCsv(SALIDA, ordenados().map(([s, d]) => aFila(s, d)), [...COLUMNAS, 'relevancia']);
}

class Bloqueo extends Error {}
const dormir = ms => new Promise(r => setTimeout(r, ms));

// Navega con reintentos. `listo` dice si el HTML es la página esperada (y no el intersticial o la portada).
async function ir(page, url, listo) {
  let ultimo = '';
  for (let intento = 0; intento < 4; intento++) {
    if (intento) await dormir(5000 * intento);
    try {
      const r = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      const st = r ? r.status() : 0;
      if (st === 404) return null;
      if (st === 403 || st === 429) throw new Bloqueo(`HTTP ${st} en ${url}`);
      for (let i = 0; i < 3; i++) {           // el intersticial recarga solo: se le da tiempo
        const html = await page.content().catch(() => '');
        if (listo(html)) return html;
        await dormir(2000);
      }
      ultimo = `HTTP ${st} sin el contenido esperado`;
    } catch (e) { if (e instanceof Bloqueo) throw e; ultimo = e.message.split('\n')[0]; }
  }
  throw new Bloqueo(`${ultimo} tras 4 intentos en ${url}`);
}

async function lista(page, paso, vencido) {
  const [tipo, consulta] = [paso[0], paso.slice(2)];
  const l = estado.listas[paso] ??= { pagina: 0, total: null, fin: false };
  while (!l.fin && !vencido()) {
    const url = tipo === 't'
      ? `${BASE}/advanced-search-view?label=${encodeURIComponent(consulta)}&page=${l.pagina}`
      : `${BASE}/search/site/${encodeURIComponent(consulta)}?page=${l.pagina}`;
    const html = await ir(page, url, h => /Search found \d+ items|views-exposed-form/.test(h));
    const total = (html.match(/Search found (\d+) items|Displaying \d+ - \d+ of (\d+)/) || []).slice(1).find(Boolean);
    if (total) l.total = Number(total);
    const enlaces = await page.$$eval('ol.search-results h3.title a, td.views-field-label a',
      as => as.map(a => [a.getAttribute('href'), a.textContent.trim()]));
    for (const [href, titulo] of enlaces) {
      const slug = (href.match(/\/document\/([^/?#]+)/) || [])[1];
      if (!slug) continue;
      const s = decodeURIComponent(slug).toLowerCase().replace(/\s+/g, '-');
      estado.docs[s] ??= { titulo, orden: Object.keys(estado.docs).length, consulta: paso };
    }
    if (!enlaces.length || !/pager-next/.test(html)) l.fin = true; else l.pagina++;
    console.log(`${paso} pág ${l.fin ? 'fin' : l.pagina} de ${Math.ceil((l.total || 0) / 20)} · docs ${Object.keys(estado.docs).length}`);
    guardar();
    await dormir(pausa);
  }
}

async function fichas(page, nivel, vencido) {
  const pendientes = ordenados().filter(([, d]) => !d.ficha && relevancia(d) === nivel);
  let n = 0;
  for (const [slug, d] of pendientes) {
    if (vencido()) break;
    const html = await ir(page, `${BASE}/document/${slug}`, h => /node-document|Page not found/i.test(h));
    d.ficha = !html || !/node-document/.test(html) ? { error: '404' } : await page.evaluate(() => {
      const c = k => (document.querySelector(`.field-name-field-${k} .field-item`)?.textContent || '').trim();
      return {
        titulo: document.querySelector('[property="dc:title"]')?.getAttribute('content') || '',
        numero: c('document-number'), coleccion: c('collection'), clasif: c('original-classification'),
        paginas: c('page-count'), tipo: c('content-type'),
        fecha: (document.querySelector('.field-name-field-pub-date [content]')?.getAttribute('content') || '').slice(0, 10),
        pdf: [...document.querySelectorAll('.field-name-field-file a')].map(a => a.href).find(h => /\.pdf$/i.test(h)) || '',
      };
    });
    if (++n % 25 === 0) { guardar(); console.log(`fichas ${nivel}: ${n}/${pendientes.length}`); }
    await dormir(pausa);
  }
  guardar();
  console.log(`fichas ${nivel}: ${n}/${pendientes.length}`);
}

(async () => {
  if (process.argv.includes('--solo-csv')) return guardar();
  const { browser, page } = await abrir();
  // Sin imágenes ni estilos: menos carga para el sitio. El JS sí corre (lo necesita el intersticial).
  await page.route('**/*', r => ['image', 'font', 'stylesheet', 'media'].includes(r.request().resourceType()) ? r.abort() : r.continue());
  const inicio = performance.now(), vencido = () => performance.now() - inicio > limiteMs;
  try {
    for (const paso of PASOS) {
      if (vencido()) break;
      if (paso.startsWith('fichas:')) await fichas(page, paso.slice(7), vencido); else await lista(page, paso, vencido);
    }
  } catch (e) {
    if (!(e instanceof Bloqueo)) throw e;
    console.log('BLOQUEO, se para aquí:', e.message);
    process.exitCode = 3;
  } finally { guardar(); await browser.close(); }

  // Resumen con números contados, para saber qué falta.
  const docs = Object.values(estado.docs);
  for (const p of PASOS.filter(p => !p.startsWith('fichas:'))) {
    const l = estado.listas[p];
    console.log(l ? `${p}: ${l.fin ? 'completa' : 'PENDIENTE desde pág ' + l.pagina} (total sitio ${l.total})` : `${p}: SIN EMPEZAR`);
  }
  for (const n of ['alta', 'media']) {
    const g = docs.filter(d => relevancia(d) === n);
    console.log(`${n}: ${g.length} docs, ${g.filter(d => d.ficha).length} con ficha leída`);
  }
})().catch(e => { console.error(e); process.exit(1); });
