# Scrapers e inventario

Scripts sin dependencias externas (solo Python 3.10+ estándar).

## Flujo: buscar → elegir → descargar

El trabajo está separado en tres pasos. Cada uno lee la salida del anterior, y ninguno hace dos cosas a la vez:

```text
1. BUSCAR      nsarchive_colombia.py   web del NSA          →  nsarchive_colombia_raw.csv   (catálogo: 547 docs)
2. ELEGIR      build_piloto.py         catálogo             →  piloto_v1.csv                (lista de compras: 112 docs)
3. DESCARGAR   download_pdfs.py        lista de compras     →  raw_pdfs/*.pdf + piloto_v1_manifest.csv (recibo)
```

### Paso 1 — Buscar en el NSA: `nsarchive_colombia.py`

Recorre la web del [Colombia Documentation Project](https://nsarchive.gwu.edu/project/292/postings/all) del National Security Archive (34 publicaciones) y anota cada documento: título, fecha, fuente y URL directa del PDF.

- **Lee:** la web del NSA.
- **Produce:** `data/inventory/nsarchive_colombia_raw.csv`, el **catálogo** completo.
- **No descarga PDFs**: solo anota los enlaces.
- Tarda ~5 min (1 s de pausa entre peticiones). Solo hace falta volver a correrlo si el NSA publica algo nuevo.

```bash
python3 scrapers/nsarchive_colombia.py --out data/inventory/nsarchive_colombia_raw.csv
```

### Paso 2 — Armar la lista de compras: `build_piloto.py`

Elige del catálogo los documentos del lote piloto, les asigna un `doc_id` y deduce del título la agencia, la clasificación y el número de páginas. También marca los 10 documentos de la muestra de OCR.

- **Lee:** `nsarchive_colombia_raw.csv`.
- **Produce:** `data/inventory/piloto_v1.csv`, la **lista de compras**.
- **No usa internet**: solo filtra y enriquece el catálogo.

```bash
python3 scrapers/build_piloto.py --raw data/inventory/nsarchive_colombia_raw.csv --out data/inventory/piloto_v1.csv
```

### Paso 3 — Descargar: `download_pdfs.py`

Descarga cada PDF de la lista a `raw_pdfs/<doc_id>.pdf` (carpeta ignorada por git), calcula su SHA-256 y lo anota en el manifiesto. Reintenta los errores temporales, hace pausas entre descargas, registra todo en un log y se puede interrumpir y reanudar.

- **Lee:** `piloto_v1.csv` (columnas `doc_id` y `url_pdf_oficial`).
- **Produce:**
  - `raw_pdfs/*.pdf`: los PDFs, que **nunca** van a GitHub;
  - `data/inventory/piloto_v1_manifest.csv`: el **recibo**, con el hash y la fecha de cada descarga; este sí va al repo;
  - `logs/download_pdfs.log`.

```bash
python3 scrapers/download_pdfs.py --inventory data/inventory/piloto_v1.csv --sample   # solo los 10 de muestra
python3 scrapers/download_pdfs.py --inventory data/inventory/piloto_v1.csv            # lote completo
```

Dónde se alojan los PDFs y cómo sincronizarlos: [`docs/almacenamiento.md`](../docs/almacenamiento.md).

## Cómo agrandar el lote

| Situación | Qué hacer |
|---|---|
| Los documentos **ya están en el catálogo** (cualquier publicación del NSA sobre Colombia) | Añadir la publicación al diccionario `POSTINGS` de `build_piloto.py` y repetir los pasos 2 y 3. |
| El NSA **publicó un dossier nuevo** | Repetir el paso 1 para actualizar el catálogo, y luego seguir como en el caso anterior. |
| Los documentos son de **otra fuente** (CIA Reading Room, Comisión de la Verdad…) | Escribir un nuevo script de búsqueda (p. ej. `cia_readingroom.py`) que genere un CSV con las mismas columnas. Los pasos 2 y 3 funcionan igual. |

Ejemplo: añadir el dossier del Palacio de Justicia al lote.

```python
POSTINGS = {
    "2025-09-03/spy-vs-spy": "spyvsspy",
    "2024-04-15/jimmy-carters-colombia-blacklist": "carterblacklist",
    "2026-11-10/naming-names": "namingnames",
    "2023-09-19/after-black-november": "palaciojusticia",   # nueva publicación
}
```

## Lote piloto v1 — "Guerra Fría y años 70" (1963–1978, 112 documentos)

- *Spy vs. Spy: Scenes from the Cold War in Colombia, 1963-72* (20 docs)
- *Jimmy Carter's Colombia Blacklist Revealed* (42 docs)
- *"Naming Names at the Highest Level"* (50 docs)

### Columnas de `piloto_v1.csv`

`doc_id`, `coleccion`, `fecha_doc`, `agencia`, `titulo_original`, `url_pdf_oficial` (las pedidas en el issue #1) más `url_ficha`, `clasificacion_original`, `paginas`, `fuente_archivo`, `muestra_ocr` (`limpio` / `dificil`) y `nota_muestra`.

`doc_id` = `nsarchive-<AAAAMMDD>-<publicación>-<nº de documento en la publicación>`.

`agencia` y `clasificacion_original` se infieren del título con reglas simples: **revisar a mano** antes de darlas por buenas.

### Submuestra OCR (issue #3)

10 documentos (122 págs.), elegidos revisando capa de texto, resolución y estado visual:

- **Limpios (5):** un cable NARA con texto digital nativo (control) y cuatro memos mecanografiados con escaneo nítido.
- **Difíciles (5):** fotocopia de 1963, cable CIA con manuscritos y sellos, memo CIA de 25 págs. con tachaduras, escaneo desvaído a 100 dpi y carta con anotaciones manuscritas.

Del lote completo: 19 PDFs no tienen capa de texto (escaneo puro), ~20 son texto digital nativo (cables de NARA AAD) y el resto son escaneos con un OCR previo de calidad variable.

## Fuentes grandes con Playwright (`scrapers/pw/`)

Para las fuentes que no se dejan recorrer con peticiones simples (aplicaciones de una sola página, sitios con protección antibots) hay un segundo juego de scripts en Node con Playwright. Siguen el mismo flujo de arriba: primero se inventaría, después se descarga.

| Script | Qué hace | Produce |
|---|---|---|
| `comun.js` | Utilidades compartidas: leer y escribir CSV, abrir el navegador, reparto por partes. `node scrapers/pw/comun.js` corre su autochequeo. | — |
| `nsarchive.js` | Inventario del National Security Archive: proyecto Colombia, Chiquita Papers y publicaciones de la región que mencionan Colombia. | `nsarchive_raw.csv`, `nsarchive_extra.csv` |
| `cev.js` | Inventario del fondo de desclasificados del Archivo de la Comisión de la Verdad. | `cev_raw.csv` |
| `cia_readingroom.js` | Inventario de la sala de lectura de la CIA por términos de búsqueda sobre Colombia. Marca `relevancia` alta si el título nombra a Colombia y media si solo aparece en el texto (esas filas aún no tienen título ni fecha: falta leer su ficha). | `cia_raw.csv` |
| `descargar.js` | Descarga los PDF de cualquier inventario. Reanudable, con recibo (sha256). | `../pdfs/…` y `<inventario>_manifest.csv` |
| `descargar_cia.js` | Igual, pero pide cada PDF desde dentro de una página del sitio, que es lo único que la sala de lectura de la CIA acepta. | lo mismo |

Todos los inventarios quedan en `data/inventory/` con las mismas columnas:

```text
doc_id, fuente, coleccion, fecha_doc, agencia, titulo_original, url_pdf_oficial, url_ficha, clasificacion_original, paginas, tipo_doc
```

### Fuentes que salen de Internet Archive (sin navegador)

Dos fuentes tienen copia masiva en Internet Archive, y bajarlas de ahí es más rápido y le carga menos al sitio oficial. La URL oficial que queda registrada sigue siendo la del sitio de origen; Internet Archive es solo el transporte.

| Script | Qué hace | Produce |
|---|---|---|
| `descargar_cia_ia.py` | Baja los PDF del inventario de la CIA desde la colección `ciareadingroom`, que guarda el archivo original de cia.gov (comprobado en una muestra: 40 de 40 con sha256 idéntico). Cubre cerca del 91 % del inventario; el resto se baja con `pw/descargar_cia.js`. | `../pdfs/…` y `cia_manifest.csv` |
| `cables_cfpf.py` | Cables del Departamento de Estado de 1973 a 1979 (NARA, RG 59). Baja cada año completo, se queda con los de, hacia o sobre Colombia y borra el resto. Vienen con texto: no necesitan OCR. | `../cables/<año>/colombia/*.txt`, `cfpf_raw.csv`, `cfpf_extra.csv` |

```bash
python3 scrapers/descargar_cia_ia.py --inventario data/inventory/cia_raw.csv --salida ../pdfs
python3 scrapers/cables_cfpf.py --salida ../cables        # necesita 7z o uv (usa `uvx py7zr`)
```

`cfpf_raw.csv` trae 34.788 cables: 10.341 enviados desde la embajada en Bogotá y el resto dirigidos a ella o con "Colombia" en el texto. `cfpf_extra.csv` dice por cuál de los tres criterios entró cada uno; muchos de los que solo tienen a Bogotá como destinataria son circulares a todas las embajadas, así que conviene filtrar por esas columnas según el uso.

### Agregar una fuente nueva

1. Escribir `scrapers/pw/<fuente>.js` que produzca `data/inventory/<fuente>_raw.csv` con esas columnas. Solo anota: no descarga. `doc_id` debe ser estable y empezar por el nombre de la fuente (`<fuente>-<identificador del sitio>`); `url_pdf_oficial` y `url_ficha` son la trazabilidad y no pueden faltar.
2. Usar `leerCsv`, `escribirCsv` y `abrir` de `comun.js`, guardar el progreso para que sea reanudable y pedir una página a la vez, con pausa.
3. Descargar con `descargar.js`. Solo si el sitio rechaza la descarga directa hace falta un descargador propio, como el de la CIA.

## Descargar entre varias personas (`scrapers/pw/`)

Los inventarios grandes se reparten con `--parte i/n`: cada documento cae siempre en la misma parte según su `doc_id`, así que nadie baja lo mismo y no hay que repartir listas a mano. Es reanudable: si se corta, se vuelve a correr el mismo comando.

Requisitos: Node 21 o más nuevo y, una sola vez:

```bash
cd scrapers/pw && npm install && npx playwright-core install chromium && cd ../..
```

Descargar (ejemplo: soy la persona 2 de 5 y bajo el fondo de la Comisión de la Verdad):

```bash
node scrapers/pw/descargar.js --inventario data/inventory/cev_raw.csv --salida ../pdfs --parte 2/5 --minutos 600
```

- Los PDF quedan en `../pdfs/<año|sin-fecha>/<fuente>/<doc_id>.pdf`, fuera del repo. **No se suben a GitHub.**
- El recibo con el sha256 de cada archivo queda en `data/inventory/cev_manifest_p2de5.csv`.
- Va una petición a la vez con un segundo de pausa. No bajen `--pausa` ni corran dos partes desde la misma máquina: el límite es la cortesía con el sitio, no el computador.
- Si el sitio empieza a responder 403, 429 o captcha, se detienen y avisan. No se evade.
- La sala de lectura de la CIA no se reparte (está detrás de un sistema antibots): la baja una sola persona con `descargar_cia.js`.

## Después de descargar: ordenar, preparar la subida y agrupar copias

```bash
python3 scrapers/clasificar.py                                            # catálogo; mueve cada PDF a la carpeta de su año
python3 scrapers/clasificar.py --check
python3 scrapers/preparar_hf.py --pdfs ../pdfs --salida ../hf-subida      # rutas estables, solo local
python3 scrapers/duplicados.py --manifest ../hf-subida/manifest.csv --salida data/inventory/duplicados.csv
```

- `duplicados.csv` agrupa los PDF idénticos byte a byte y señala uno canónico por grupo. No borra nada: el OCR corre solo sobre los canónicos (`doc_id` igual a `canonico`).
- Dos escaneos del mismo documento, o dos liberaciones con censuras distintas, **no** salen ahí. Se dejan separados a propósito.
