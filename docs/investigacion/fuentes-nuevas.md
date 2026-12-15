# Cómo ampliar las fuentes: qué traer después de NSA, CIA y CEV

Fecha: 14 de diciembre de 2026. Este informe resume el trabajo de siete exploradores, uno por familia de fuentes (NARA, Departamento de Estado, Defensa, bibliotecas presidenciales, resto, proyectos de América Latina y proyectos de infraestructura), y de dos verificadores independientes, uno sobre el acceso y otro sobre la procedencia.

Convenciones:
- **[V]** quiere decir que un verificador lo reprodujo. Si lo matizó, aquí va la versión matizada.
- **[E]** quiere decir que solo lo midió el explorador y nadie lo reprodujo.
- **[sin verificar]** quiere decir que viene de documentación o de terceros, o que nadie lo midió.
- **[corregido]** o **[falso]** quiere decir que un verificador cambió o tumbó lo que afirmó el explorador.
- **[local]** quiere decir que lo medí yo sobre los inventarios del proyecto, sin hacer peticiones externas.

Las cifras de volumen salen de buscar una cadena en el texto. Cuentan menciones, no documentos "sobre Colombia", salvo que se diga otra cosa.

---

## 1. Respuesta corta

| # | Qué | Por qué | Volumen | Esfuerzo |
|---|---|---|---|---|
| 1 | **Bajar la CIA desde el espejo de Internet Archive (`ciareadingroom`)** en vez de pelear con Akamai | No es una fuente nueva, pero es la que más días ahorra. IA guarda el PDF **original** de cia.gov (`source=original`). En 1 de 1 casos su sha256 coincidió con `cia_manifest.csv`, y 28 de 28 doc_id CIA-RDP tomados al azar de `cia_raw.csv` existen en IA [V]. | `cia_raw.csv` tiene 8.261 filas y 7.339 doc_id `cia-rdp…` [local]. `cia_manifest.csv` tiene 958 descargados [local]. | Horas |
| 2 | **Cables del Departamento de Estado 1973-1979 (NARA RG 59, CFPF)**: AAD para el inventario y el PDF, y el 7z de texto de archive.org como copia masiva | Es el mayor volumen nuevo y no está en las tres fuentes actuales. Texto nativo, sin OCR. Dominio público. | Con From=BOGOTA, 10.354 cables entre 1973 y 1979 [E; el año 1979 (1.812) lo reprodujo un verificador]. Con To=BOGOTA, 8.162 [E]. Con mención de COLOMBIA en el texto, 2.927 solo en 1979 [V]. La unión sin duplicados no se ha medido. | Días |
| 3 | **FRUS** (repositorio XML `HistoryAtState/frus`) | Ya viene transcrito y anotado. Es dominio público por declaración del README [V]. Su nota de fuente dice el archivo de origen, lo que sirve para cruzar con lo demás. | 426 documentos mencionan Colombia en 7 volúmenes. 53 la tienen en el título [E; el volumen 1964-68 v31 (75 de 548) lo reprodujo un verificador]. | Horas |
| 4 | **National Security Archive, Virtual Reading Room** (lo que está fuera de los briefing books) | Es el mismo custodio que las fuentes actuales y su HTML es simple. Términos claros: los documentos del gobierno se pueden republicar citando al NSA y enlazando su sitio [V]. | 463 coincidencias de texto completo con "colombia" [V]. Hay mucho ruido. Tras filtrar por fecha y quitar lo que ya está entre los 621, el número útil será bastante menor. | Horas |
| 5 | **DIA FOIA Electronic Reading Room** | Trae documentos directos sobre las FARC, el narcotráfico y el ejército colombiano. El mecanismo es el mismo que ya se usa con la CIA (fetch dentro de la página). | 27 por nombre de archivo, sobre 2.105 enlaces [E; el verificador no lo reprodujo porque curl da 403 y no quiso evadirlo]. | Horas |

Fuera de la lista quedan PlusD (WikiLeaks), el catálogo de NARA por su proxy, foia.state.gov y DNSA. Las razones están en la §2 y la §6.

---

## 2. Todas las fuentes, ordenadas por rendimiento

El rendimiento estimado es el número de documentos nuevos sobre Colombia por día de trabajo. Es un juicio de orden de magnitud hecho con el volumen medido y el esfuerzo que declaró cada explorador. No es una medición.

| Fuente | Vía de acceso | Volumen y cómo se contó | Formato | Permiso para republicar | Solapamiento con lo que ya hay | Verificación |
|---|---|---|---|---|---|---|
| **IA `ciareadingroom`** (espejo de cia.gov) | API documentada de archive.org, sin llave | `q=collection:ciareadingroom AND colombia` da numFound 2.928. La colección completa tiene 1.046.538. Para el proyecto lo que importa es la cobertura del inventario: 28 de 28 | PDF original y derivados con OCR (tesseract) | Dominio público. Lo sube un particular, dentro de una colección creada por personal de IA [V] | Total con la CIA: es la misma pieza | [V] 28/28 y 1/1 sha256. No está medido a escala, y los ~900 ids que no son RDP usan otra convención |
| **CFPF 1973-79, AAD** | Raspado HTTP con curl de las páginas .jsp. No hace falta navegador | Ver §1. Consulta exacta en §3.2. Conteos en `exp/investigacion/fuentes_tmp/nara/aad_counts.txt` | PDF generado al vuelo, con texto nativo | Dominio público | Bajo con NSA y CEV (algunos cables aparecen en ellas). Total con el 7z de IA y con PlusD | [V] para 1979. Un segundo verificador recibió 403 y lo dejó como **no_verificable** (ver §7) |
| **CFPF 1973-79, 7z en archive.org** | Descarga masiva | Siete ítems `U.s.DiplomaticCablesYear1973…1979`. 1979 declara 322.997 cables, igual que AAD [V]. El total por país no está medido | 7z con PDF y 7z con texto. El texto de los siete años suma unos 1,5 GB [V] | Marca de dominio público puesta por quien lo subió | Total con AAD | [V] que existen los siete años. El contenido de los 7z no se ha verificado. En la máquina no hay `7z` ni `py7zr` [local] |
| **FRUS** | Descarga de XML desde raw.githubusercontent | Partir cada volumen por `<div type="document">` y buscar la cadena "Colombia" | TEI XML con el texto transcrito. No es facsímil | Dominio público según el README [V] | Medio con NSA y CIA (FRUS reproduce documentos que ellos tienen en facsímil) | [V] para v31 y para los stubs |
| **NSA Virtual Reading Room** | HTML de Drupal por GET | `virtual-reading-room?search_api_fulltext=colombia` devuelve "463 document(s) found" | PDF y OCR del NSA | Documentos libres citando al NSA. Las descripciones y el OCR llevan (c) [V] | Parcial con los 621 PDF y con la CEV. No está medido | [V] la cifra |
| **DocumentCloud, fuente "CIA CREST Database"** | API documentada. En anónimo pagina de 25 en 25 por cursor | `q=+source:"CIA CREST Database" +colombia` da count 5.278 | PDF y texto por página. `data.file` apunta a cia.gov | Documento público. robots.txt incluye `ai-train=no` | Total con la CIA | [V]. El reto de Cloudflare fue intermitente. Sirve como oráculo de metadatos (`document_number`, `release_decision`), no como fuente nueva |
| **DIA Reading Room** | Navegador real y fetch dentro de la página | 27 por nombre de archivo. Regex sobre `a[href*=FileId]` | PDF | Dominio público, con tachaduras FOIA | Alto con la CIA y el NSA | [E] |
| **FBI Vault** | curl. Sitemap y `at_download/file` | Escobar tiene 8 partes y Noriega 5. El buscador da 250 resultados para "Colombia", que es un número real y no un tope [corregido] | PDF escaneado, alrededor de 10 MB por parte | Dominio público | Bajo | [V] con matiz |
| **OSD/JS Reading Room (esd.whs.mil)** | Navegador real | 3 o 4 por nombre en 3 de 25 categorías | PDF | Dominio público | Posible con el NSA | [E] |
| **CEV, fondo desclasificado** (ya se baja) | API interna, ya resuelta en `scrapers/pw/cev.js` | 14.827 con el filtro `fondo` = 195 carpetas hijas de `1000164-OEMB` [V, acceso]. El verificador de procedencia no lo pudo sacar sin esa lista [con matiz] | PDF/TIF en S3 | El campo license dice "Todos los derechos reservados" (ver §6) | Con el NSA: 28 sha256 idénticos entre 1.818 PDF de la CEV y 606 del NSA ya descargados [local] | — |
| **PlusD, Kissinger y Carter Cables** | Raspado HTML | 21.900 (Kissinger) y 19.183 (Carter) coincidencias | HTML | Sitio de terceros | Total con AAD | [V] con matiz: el conteo mezcla withdrawal cards e índices P-reel sin texto. **No aporta nada sobre AAD** |
| **Catálogo de NARA** (proxy `/proxy/records/search`) | API interna | q=Colombia da 92.485 y RG 59 da 7.183 [V]. Son registros de catálogo de cualquier nivel | JSON y objetos en S3 | Dominio público | Variable | [V] las cifras, pero `robots.txt: Disallow: /` [V]. **No se debe automatizar**. La alternativa es la API v2 con llave (§4) |
| **NARA Released Telegrams (CFPFreleased)** | Página HTML y S3 | 0 de 229 enlaces contienen "bogota" [V] | PDF de imagen | Dominio público | Con AAD | [V]. Valor casi nulo |
| **NARA RG 84, 330, 65, 306, 263 y JFK (RG 541)** | Proxy del catálogo | RG 84 tiene 105 en línea y RG 263 tiene 355, pero son mapas. RG 541 tiene 10 fileUnits | Mixto | Dominio público | No medido | [E]. Mucho ruido y vetado por robots |
| **foia.state.gov** (incluida la colección del Palacio de Justicia) | Ninguna automatizable | Las 108 de la colección del Palacio salen del texto de la página de colecciones. **Nadie las contó** | PDF | Dominio público | Probable con el NSA y la CEV | robots `Disallow: /` [V]. Va por trámite (§4) |
| **UK TNA Discovery** | API documentada | Colombia da 6.937 y FCO 7 da 549 expedientes [V] | Catálogo, casi nada digitalizado | Open Government Licence [sin verificar] | Ninguno | [V]. Va por trámite |
| **History Lab FOIArchive** | Volcado en HF con acceso manual | No medido. La API da 502 [V] | Solo texto | CC-BY-NC-4.0 [V] | Total con la CIA. Su corpus "briefing" es el PDB, **no** los briefing books del NSA [corregido] | Va por trámite. Sirve solo como oráculo |
| **DNSA (ProQuest)** | De pago | "Aprox. 2.000", según la guía de ProQuest [V]. La cifra de 2.343 no está verificada | PDF tras muro de pago | La licencia no permite republicar | Muy alto con el NSA y la CEV | — |
| SOUTHCOM, NSA (agencia), DEA, ODNI | Navegador o nada | 1, 0, 0 y 0 | — | — | — | [E] |
| Black Vault, GovernmentAttic, Mary Ferrell, Wilson Center, CNMH, AGN, plancondor.org, Army/NHHC | — | 0 o sin medir | — | — | — | Descartadas o inaccesibles |

---

## 3. Recetas para las fuentes recomendadas

Todas producen las columnas de `cia_raw.csv`/`cev_raw.csv`: `doc_id,fuente,coleccion,fecha_doc,agencia,titulo_original,url_pdf_oficial,url_ficha,clasificacion_original,paginas,tipo_doc`.

Reglas comunes: agente de usuario genérico, una petición a la vez y pausas. En archives.gov eso significa `Crawl-delay: 10`. En history.state.gov, 20, aunque no hace falta tocarlo.

### 3.1 CIA vía Internet Archive (sin inventario nuevo, solo descarga)

- **Entrada:** `cia_raw.csv` (ya existe).
- **Mapeo:** `identifier = "cia-readingroom-document-" + doc_id_sin_prefijo`. Un caso verificado: `cia-readingroom-document-cia-rdp82-00457r002600210010-3`. Hay que comprobar cuál es la convención exacta para los ids `cia-000…`, `cia-519…` y similares (son ~920 [local]). Para un id numérico se vio `cia-readingroom-document-0005497941`.
- **Existencia en lote:** `https://archive.org/advancedsearch.php?q=identifier:(id1 OR id2 …)&fl[]=identifier&rows=N&output=json`.
- **Archivo:** `https://archive.org/metadata/<identifier>` y, dentro de `files[]`, el `.pdf` con `source=original`. De ahí salen `sha1` y `md5`. La descarga es `https://archive.org/download/<identifier>/<archivo>.pdf`.
- **Trazabilidad:** `url_pdf_oficial` sigue siendo la de cia.gov. Se guarda aparte `url_espejo`. Hay que verificar el sha1 de IA contra lo descargado y, en una muestra, el sha256 contra lo ya bajado de cia.gov (`cia_manifest.csv`, 958 filas).
- **Primer paso:** consultar los 7.339 ids RDP en lotes de unos 50, contar cuántos existen y comparar sha256 sobre los 958 ya descargados. Eso convierte el 28/28 en una cifra real.

### 3.2 CFPF 1973-1979 (AAD)

- **Códigos de archivo `dt`:** 1973=2472, 1974=2474, 1975=2476, 1976=2082, 1977=2532, 1978=2694, 1979=2776 [E; 1979 lo usó también el verificador].
- **IDs de columna:** cambian por año. Se leen de `https://aad.archives.gov/aad/fielded-search.jsp?dt=<dt>&tf=X&cat=all`. Para 1979: From=29176, Message Text=29180 [V].
- **Búsqueda:** `GET https://aad.archives.gov/aad/display-partial-records.jsp?dt=<dt>&tf=X&cat=all&bc=sl,fd&sc=<lista de ids de columna>&nfo_<col>=V,0,1900&op_<col>=0&txt_<col>=BOGOTA`. El parámetro `sc` es obligatorio: sin él la respuesta es 0 [E]. `op` vale 0 para todas las palabras, 1 para cualquiera y 2 para frase exacta.
- **Sesión:** la primera respuesta es "Please Wait… Searching". Hay que repetir la petición con un cookie jar. El script de referencia está en `exp/investigacion/fuentes_tmp/nara/aad.py`.
- **Paginación:** 10 filas por página, con `mtch=<total>&pg=N`. En 1979 eso son 182 páginas, que terminan exactamente en 1.812 [V]. Por encima de 1.000 resultados no se ordenan, así que hay que comprobar que la última página cuadra con el total.
- **Consultas por año (tres):** From=BOGOTA, To=BOGOTA y Message Text=COLOMBIA. Se unen por MRN. La mención textual **no** contiene a las otras dos [corregido]. "COLUMBIA" da 884 resultados en 1979, mezcla erratas con D.C. y British Columbia, y hay que revisarla a mano antes de usarla.
- **Mapeo a columnas:**
  - `doc_id = "cfpf-" + MRN` (por ejemplo `1979BOGOTA09454`).
  - `fuente=nara-aad` y `coleccion="RG 59 CFPF Electronic Telegrams <año>"`.
  - `fecha_doc` sale de Draft Date.
  - `agencia="Department of State"`.
  - `titulo_original` sale de Subject.
  - `url_pdf_oficial = https://aad.archives.gov/aad/createpdf?rid=<rid>&dt=<dt>&dl=<dl>`.
  - `clasificacion_original` está en el texto del cable.
  - `paginas` es 2 en el caso visto.
  - `tipo_doc=cable`.
  - Hay que conservar también Film Number y TAGS.
- **Identificador estable:** el MRN. **El sha256 del PDF de AAD no es reproducible**, porque AAD regenera el PDF en cada petición: dos bajadas del mismo rid dieron hashes distintos [V]. Para esta fuente la procedencia es MRN + dt/rid + texto normalizado. El sha256 queda como huella de la copia propia, no como prueba de igualdad.
- **Coste:** unas 1.040 páginas de listado solo para From=BOGOTA, más una petición `createpdf` por cable. Con pausas de 6 a 10 s son días [V].
- **Alternativa masiva:** `https://archive.org/download/U.s.DiplomaticCablesYear<AAAA>/us-diplomatic-cables-txt-<AAAA>.7z`. El año 1979 pesa 206 MB [V]. Se filtra por MRN con `BOGOTA` y por texto, y luego solo se piden a AAD los PDF necesarios. Hace falta un descompresor de 7z, que no está instalado. La convención de nombres dentro del 7z no está verificada.

### 3.3 FRUS

- **Listado:** `GET https://api.github.com/repos/HistoryAtState/frus/contents/volumes` devuelve 744 entradas [V]. La rama es `master`.
- **Volúmenes medidos:** frus1952-54v04, frus1955-57v07, frus1958-60v05, frus1961-63v12, frus1964-68v31, frus1977-80v24 y frus1981-88v16. **Pendientes:** 1969-76 vE-10 y vE-11, 1950 v02, 1955-57 v06 y 1977-80 v15. Los volúmenes 1981-88 v12, v14, v15 y v17-v19 son stubs de unos 2,5 KB [V].
- **Descarga:** `https://raw.githubusercontent.com/HistoryAtState/frus/master/volumes/<VOL>.xml`.
- **Partición:** `<div type="document" xml:id="dNNN">`. De ahí salen la fecha (`frus:doc-dateTime-min`), el título (`<head>`) y la nota de fuente (`<note type="source">`).
- **Mapeo:**
  - `doc_id="frus-<VOL>-<dNNN>"`.
  - `fuente=frus` y `coleccion=<VOL>`.
  - `url_ficha=https://history.state.gov/historicaldocuments/<VOL>/<dNNN>` (patrón tomado del README; no se probó ningún documento concreto).
  - `url_pdf_oficial` queda vacío, porque es texto y no facsímil.
  - `tipo_doc` sale del `<head>`.
  - La nota de fuente se guarda entera.
- **Pertinencia:** unos 5 de cada 75 documentos solo mencionan Colombia en notas al pie [V]. Conviene priorizar el capítulo `<head>Colombia</head>`.

### 3.4 NSA Virtual Reading Room

- **Listado:** `GET https://nsarchive.gwu.edu/virtual-reading-room?search_api_fulltext=colombia&field_date[max]=<AAAA-MM-DD>&page=N`, con 20 resultados por página. Filtrar por fecha quita el ruido reciente, como la estrategia de ciberespacio de 2024 o el informe Ayotzinapa [V].
- **Ficha:** se extraen los enlaces `/document/<id>-<slug>`. En cada ficha están el `href` del PDF (`/sites/default/files/documents/…`) y el enlace al OCR. robots.txt no restringe `/virtual-reading-room` [E].
- **Mapeo:** `doc_id="nsavrr-<id>"`, `url_ficha` es la ficha, `url_pdf_oficial` es el PDF, y `fecha_doc` y `fuente` salen de la ficha.
- **Deduplicación:** antes de bajar nada, se cruza por sha256 contra `nsarchive_manifest.csv` y por nombre de archivo.

### 3.5 DIA Reading Room

- **Listado:** con Playwright (el que ya hay), `goto https://www.dia.mil/FOIA/FOIA-Electronic-Reading-Room/` y luego todos los `a[href*=FileId]`. Son 2.105 y vienen sin paginación [E].
- **Descarga:** `fetch('/FOIA/FOIA-Electronic-Reading-Room/FileId/<id>/')` dentro de la página. El `content-disposition` trae el nombre del archivo [E].
- **Mapeo:**
  - `doc_id="dia-<FileId>"`.
  - `titulo_original` es el nombre del archivo.
  - `fecha_doc` va vacía, porque el sitio no la da y habrá que sacarla del OCR.
  - `agencia=DIA`.
- Hay que reutilizar el patrón de `scrapers/pw/descargar_cia.js`.

---

## 4. Lo que no está en línea y hay que pedir

Ningún plazo está verificado. Lo que se dice de los plazos de FOIA y MDR (meses a años) es conocimiento general de los exploradores.

| Qué | Trámite concreto | Por qué |
|---|---|---|
| Cables CFPF de 1980 en adelante (embajada en Bogotá) | FOIA al Departamento de Estado, en foia.state.gov, sección "Request". Se piden por MRN o por tema y rango de fechas | La página de NARA dice que los registros de 1980 en adelante siguen en custodia de Estado y exigen FOIA [V] |
| Consultas automatizadas en foia.state.gov (incluida la colección del Palacio de Justicia, 108 documentos sin contar) | Escrito a la oficina FOIA de State pidiendo permiso para consultas acotadas. Si no responden, consulta manual por número de caso | robots `Disallow: /` [V] |
| Catálogo de NARA a escala | Pedir la llave de la API v2 a Catalog_API@nara.gov. El límite documentado es de 10.000 consultas al mes [sin verificar] | El proxy está vetado por robots [V] |
| Cables CFPF retirados (withdrawal cards), TOP SECRET y NODIS 1973-79 | MDR a NARA (registros electrónicos, cer@nara.gov, el correo que aparece en AAD). Antes se pueden contar sus fichas en AAD, en los dt de withdrawal cards (por ejemplo 2473 y 2475) | No se midieron |
| Archivos de datos completos de AAD | Pedido de "cost-recovery" a NARA. Los 4.116 USD son una cifra antigua de un tercero [sin verificar] | Probablemente no hace falta, porque el 7z de IA cubre lo mismo |
| Clinton Library, FOIA 2012-0854-F "Colombia and Counter-Narcotics" (338 folders) | Consultar con la biblioteca qué está digitalizado y pedir lo que no lo esté (FOIA bajo la Presidential Records Act) | El finding aid no enlaza PDF [E] |
| Otras bibliotecas presidenciales | FOIA o MDR por biblioteca. JFK Library devolvió 403 a curl [E] | No medido |
| SOUTHCOM, DEA, NSA (agencia), ODNI/NIC | FOIA o MDR a cada agencia. El correo de SOUTHCOM salió de una búsqueda [sin verificar] | No tienen casi nada en línea sobre Colombia |
| Licencia del fondo NSA en la CEV | Escribir a la CEV (o a su custodio actual) y al NSA (vía `/contact`) para aclarar el "Todos los derechos reservados" | Ver §6 |
| Inéditos del NSA sobre Colombia | Consulta concreta al NSA. Su guía dice que solo confirma la existencia de registros y no hace investigación por encargo [V, guía] | — |
| Volcado de History Lab | Pedir acceso en Hugging Face (gated manual, CC-BY-NC) | Solo como oráculo de metadatos |
| UK TNA (FCO 7, 549 expedientes) | Copias por el servicio de reprografía, o ir a Kew | Casi nada está digitalizado [V] |

---

## 5. Qué hacen los proyectos similares y qué copiar

**Lo que hacen.**

- **History Lab (FOIArchive):** usa como clave `(corpus, doc_id)`. En la CIA, `doc_id` es el CIA-RDP. Tiene una tabla `docs` común y tablas satélite por corpus. No guarda hash ni deduplica: un grep de `hash|sha|md5|dup` en el esquema da 0 coincidencias [V]. Para medir la calidad del OCR usa `langdetect` con umbral 0,98, validado contra el CER de 20 documentos transcritos a mano. Su API se retiró en 2025 [V].
- **memorious/Aleph:** nombra cada archivo `<content_hash>.<nombre>` y le pone al lado un `.json` de metadatos [V]. Usa el esquema `Document` de FollowTheMoney (contentHash, crawler, fechas).
- **DocumentCloud:** guarda `file_hash` (SHA1) indexado en Solr, aunque no se vio que rechace duplicados [V con matiz]. Guarda el texto y las posiciones por página y permite cambiar de motor de OCR. Tiene un complemento que detecta tachaduras mal hechas.
- **IA:** guarda md5 y sha1 por archivo en `/metadata` y separa el original de los derivados.
- **HRDAG verdata:** numera las versiones (v1, v2), publica una nota de por qué cambió cada una y ofrece una utilidad para verificar la integridad.
- **Plan Cóndor:** exporta un CSV por tabla, con licencia CC BY-SA explícita [V] y una página de metodología. Su error es que el CSV de recursos no trae URL ni identificador.
- **Lo que nadie resuelve:** cómo vincular dos liberaciones del mismo documento con tachaduras distintas.

**Recomendaciones para este proyecto.**

1. **Dos claves.** La clave de *obra* es el identificador del documento original: MRN en los cables, CIA-RDP o número CIA, `Doc No. C########` en State, y VOL/dNNN en FRUS. La clave de *ejemplar* es la combinación de fuente, número de caso FOIA/MDR (`M-2008-00531`, `F-…`) y sha256. Una obra tiene muchos ejemplares, y el sha256 solo prueba que dos ejemplares son iguales. Para los cables de AAD, el ejemplar se ancla en el MRN y el texto, no en el hash (§3.2).
2. **Columnas nuevas en el inventario:** `obra_id`, `caso_foia`, `doc_no`, `url_espejo`, `sha1_espejo` y `crawler`/`version_script` (al estilo de memorious). Además, `char_cnt`, `pg_cnt` y una señal barata de OCR malo (idioma y umbral, como History Lab).
3. **Deduplicación entre la CEV y el NSA, en cascada.**
   - (a) sha256 exacto. Ya da **28 coincidencias** entre 1.818 PDF de la CEV y 606 del NSA descargados [local]. Es un piso: muchos PDF de la CEV vienen de TIF reempaquetados, así que el hash no coincidirá aunque sea el mismo papel.
   - (b) Extraer `Case No.` y `Doc No.` del encabezado OCR (el OCR de la CEV ya viene en `records[].content`, por ejemplo `Case No. M-2008-00531 Doc No. C17627339` [V]) y del OCR propio de los PDF del NSA.
   - (c) Usar el nombre original del archivo, que la CEV conserva en `extra.originalPath` (por ejemplo `19970411-DOS-37116-ParasColombia-Complete.PDF`) y que suele empezar por la fecha AAAAMMDD, contra la fecha y el título de `nsarchive_raw.csv`.
   - (d) Como respaldo, similitud de texto normalizado (shingles o minhash) entre candidatos de la misma fecha. Esto es una propuesta y no está probado.
   - Cada coincidencia se marca con el método que la produjo. Nada se borra: se agrupa bajo `obra_id`.
4. **CIA:** se casa con IA y DocumentCloud por CIA-RDP normalizado (en minúsculas y sin el prefijo `Sanitized` [V]).
5. **Publicación:** un CSV por fuente con licencia explícita y nota de metodología, y versiones numeradas del inventario con un changelog. Copiar la pila completa de Aleph o DocumentCloud sería excesivo.
6. **Lo que no hay que copiar:** `verify=False` y los reintentos sin tope (History Lab), la huella TLS imitada y la rotación de VPN (raspadores de CREST en GitHub), y la corrección del OCR con un LLM sin dejar rastro (funes).

---

## 6. Decisiones que no son técnicas

| Decisión | Opciones y consecuencias |
|---|---|
| **Material filtrado (Cablegate, 9.902 coincidencias con "colombia" [E])** | (a) Excluirlo: el corpus queda limpio como "desclasificado oficial". (b) Incluirlo con una procedencia separada (`origen=filtrado`) y un filtro por defecto: el corpus es más rico, pero hay riesgo reputacional y legal, y aparecen nombres de informantes. (c) Enlazarlo sin alojarlo: es un término medio, pero depende de un sitio inestable (500 y 503 [E]). |
| **Licencia del fondo NSA en la CEV** | La CEV marca "Copy Rigth Todos los derechos reservados" con `rights=NSA` [V]. El NSA dice que los documentos del gobierno de EE. UU. son libres si se cita y se enlaza [V]. (a) Publicar los PDF apoyándose en los términos del NSA y citarlo: es rápido, con un riesgo bajo pero no nulo de reclamo de la CEV. (b) Pedir aclaración antes: es más lento y más seguro. En cualquiera de los dos casos, ni el OCR de la CEV ni las descripciones del NSA deben republicarse como si fueran de dominio público, porque son obra de ellos. |
| **Datos personales de terceros** (informantes, víctimas, funcionarios en cables y expedientes) | (a) Publicar tal cual lo liberó EE. UU.: es fiel al original, pero puede exponer a personas vivas en Colombia. (b) Hacer una revisión o un aviso previo para ciertas categorías (informantes, menores, víctimas): cuesta trabajo manual y abre la pregunta de quién decide. (c) Publicar el PDF y restringir el índice de nombres: es un compromiso parcial. |
| **Fuentes de pago (DNSA)** | (a) Ignorarlas: casi todo es redundante con el NSA y la CEV. (b) Usarlas solo para cotejar metadatos con una suscripción institucional, sin redistribuir. La licencia no permite republicar [V]. |
| **Espejos de terceros (IA, el 7z de cables)** | (a) Usarlos como vía de descarga y citar siempre el original oficial: ahorra días, pero la integridad depende de verificar los hashes. (b) Exigir la descarga oficial: es más lento y, en la CIA, choca con Akamai. |
| **Sitios con robots prohibitivos (foia.state.gov, catalog.archives.gov)** | (a) Respetarlos y pedir permiso o llave (es lo recomendado por las reglas del proyecto). (b) Hacer consultas manuales puntuales: es lento, pero legítimo. |
| **Licencia NC de History Lab** | Usarlo solo como oráculo interno. Si el proyecto quiere permitir uso comercial, no puede redistribuir nada derivado de ese volcado. |

---

## 7. Lo que quedó sin verificar o resultó falso

**Falso o corregido por un verificador**

- "Falta 1977 en archive.org" es **falso**. Están los siete años [V, dos verificadores].
- "El sha1 de IA no coincidirá con cia.gov" es **falso**. IA guarda el original, y el sha256 coincidió [V].
- "No se puede reproducir el 14.827 de la CEV ni la URL del binario" es **falso**. Ya estaba resuelto en `scrapers/pw/cev.js` [V, acceso]. Sin la lista de carpetas hijas no sale de la API [con matiz, procedencia].
- "El corpus `briefing` de History Lab son los briefing books del NSA" es **falso**. Son los PDB de la CIA [V].
- "El tope de 250 en el FBI Vault" es **falso**. Es el número real de coincidencias.
- "La mención de COLOMBIA es la medida más amplia en AAD" es **falso**. Hay que unir From, To y la mención.
- "El sha256 sirve para trazar los PDF de AAD" se **corrigió**. No es reproducible.
- "AAD se raspa en horas" se **corrigió**. Son días.
- Los 21.900 de PlusD incluyen fichas sin texto. No son documentos desclasificados.
- La cifra de 2.343 del DNSA se sustituye por "aprox. 2.000".
- La cita de History Lab a `.../main/schema/tables.sql` da 404. La rama es `master`.

**No verificable o sin verificar**

- **El acceso a AAD es inestable.** Un verificador reprodujo 1.812 y descargó PDF con un UA descriptivo. Otro recibió 403 con un UA corto y lo dejó como **no_verificable**. Antes de invertir días, hay que comprobarlo desde la red donde correrá el script, y sin cambiar de UA para esquivar un bloqueo.
- Los conteos From y To de 1973-1978 solo los midió el explorador.
- No se midió la mención de COLOMBIA en 1973-1978, ni la unión por MRN, ni los withdrawal cards de Bogotá.
- No se verificó el contenido ni la convención de nombres de los 7z de IA. Tampoco hay descompresor instalado.
- La cobertura de IA sobre los ~920 ids CIA que no son RDP no está medida. El 28/28 es una muestra.
- Nadie reprodujo los conteos de DIA (27) y esd (3-4).
- Nadie contó las 108 de la colección del Palacio de Justicia.
- No se revisaron los volúmenes FRUS 1969-76 vE-10/E-11, 1950 v02, 1955-57 v06 ni 1977-80 v15.
- No se ha medido el solapamiento del Virtual Reading Room (463) con los 621 del NSA.
- No se probaron la API v2 de NARA con llave, su límite ni su precio. Tampoco los plazos de FOIA y MDR.
- No se probaron los catálogos internos de las bibliotecas presidenciales, ni Army/NHHC, ni Wilson Center (el host no resolvió), ni el AGN (sin respuesta).
- El 28 de la §5 es una cota inferior. Solo compara hashes exactos sobre lo ya descargado de la CEV (1.818 de 14.827).

**Incidentes reportados por los exploradores (ninguno se repitió)**

- Una petición a la API de Omeka del CNMH antes de leer su robots, que la prohíbe.
- Una búsqueda `?s=` en Black Vault, cuyo robots tiene `Disallow: /*?`.
- Un GET a `Results.aspx` de foia.state.gov lanzado a la vez que su robots.txt.
- Reportaron bloqueos, sin intentar evadirlos, en: MuckRock (Cloudflare), JFK Library (403), intel.gov (Akamai), AHPN (Anubis), dia.mil y esd.whs.mil (403 a curl, y en dia.mil sí pasó un navegador sin cabeceras especiales).

