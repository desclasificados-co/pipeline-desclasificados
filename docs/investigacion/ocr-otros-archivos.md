# Qué hicieron otros archivos con OCR, censuras y verificación (y qué copiar)

Fecha: 14 de diciembre de 2026. Complementa a `ocr-tecnicas.md` y no repite lo que este ya cubre: la tabla de modelos, Berrutti, los marcadores TEI, los niveles N0-N3, Z1.4/NARA, FRUS, diff-jfk ni el diseño de la interfaz por entidad. Sale de cinco líneas de búsqueda (censuras, calidad, incertidumbre, pipelines y personas) y de una verificación independiente de 23 afirmaciones contra su fuente primaria.

Convenciones:
- **[V]**: verificado contra la fuente primaria.
- **[V, corregido]**: el verificador corrigió la cifra o su alcance. Se usa la versión corregida.
- **[sin verificar]**: tiene una sola lectura, o viene solo en un resumen de buscador o en prensa. No se presenta como hecho.
- **[propio]**: cálculo o diseño nuestro. Ninguna fuente lo prescribe.

**Dos correcciones a `ocr-tecnicas.md`:**
1. En §3(b) dice que "en páginas limpias el más robusto es Mask2Former". Eso **solo vale si se entrena con páginas limpias** (2 frente a 52 falsos positivos). Si las páginas limpias se añaden solo a la prueba, los dos modelos dan entre 84 y 97 falsos positivos en 155 páginas [V, corregido].
2. En §4 dice que la licencia de Churro 3B está "sin indicar". La licencia es `qwen-research`, que no es abierta y restringe el uso comercial [V].

---

## 1. Respuesta corta: qué haría distinto un archivo con experiencia

Ordenado por impacto.

1. **Separar desarrollo y prueba por colección, no por página, y reportar el resultado por colección.** Ningún archivo serio ajusta y mide sobre la misma colección:
   - Impresso NZZ reserva años enteros para la prueba ([repo](https://github.com/impresso/NZZ-black-letter-ground-truth)) [sin verificar la licencia].
   - Europeana estratifica por institución, idioma y época ([ICDAR 2015](https://www.primaresearch.org/www/assets/papers/ICDAR2015_Clausner_ENPDataset.pdf)).
   - RVL-CDIP muestra lo que pasa si se parte por página: el 35,2 % de su prueba tenía un duplicado o casi duplicado en el entrenamiento ([arXiv 2610.32126](https://arxiv.org/pdf/2610.32126)) [V].

   El 97 % en desarrollo frente al 20 % en documentos nuevos es ese mismo error.
2. **Dejar de ajustar reglas de OpenCV para las censuras y pasar a un detector aprendido.** Arrancar con los pesos públicos del único estudio medido y afinarlos con unas 200 páginas propias. En ese estudio, las reglas caen a recall 0,44 justo en las censuras con borde, el tipo que nuestro OpenCV no generaliza ([PMC12662892](https://pmc.ncbi.nlm.nih.gov/articles/PMC12662892/)) [V].
3. **Sustituir la probabilidad de token por el desacuerdo con un segundo lector de otra familia, usado para ordenar la cola y no para certificar.** La confianza solo estima bien la calidad agregada, y depende del motor: con Tesseract r = −0,94, con Kraken r = −0,385 ([Berlín, ACH 2025](https://anthology.ach.org/volumes/vol0003/how-scalable-is-quality-assessment-of-text-of/10.63744@GR59c1iXu6Wj.pdf)) [V, corregido]. Nadie publica que funcione para marcar palabras sueltas.
4. **Personas: doble lectura independiente con árbitro para el patrón de oro, y una muestra aleatoria permanente de lo que ninguna señal marcó.** Así lo hacen todos los proyectos que publican números: Zooniverse, FromThePage y Bentham.
5. **No cambiar de motor.** No existe ninguna medición publicada sobre cables o fotocopias mecanografiadas de EE. UU. de los años 50-70 con ningún motor. Los grandes repositorios de este material no publican ni su motor ni su tasa de error: CREST, History Lab, las liberaciones JFK y Epstein (§5).

---

## 2. Censuras

### Enfoque recomendado

Usar un detector de segmentación de instancias **Mask R-CNN (Detectron2)**, arrancando con los pesos de van Heusden et al. y afinándolo con páginas propias. Las marcas de exención (25X1, B1, B6, 1.4(D)) se detectan con regex sobre la salida del OCR y no con el detector.

**Qué dice la evidencia** ([PMC12662892](https://pmc.ncbi.nlm.nih.gov/articles/PMC12662892/), IJDAR 2025) [V]:
- **Corpus.** 1.464 páginas FOIA neerlandesas (WOO), de las que 516 no tienen censura. Unas 11.350 censuras. El conjunto de prueba tiene 439 páginas: 284 con censura y 155 sin ella.
- **En páginas con censura:**
  - Mask R-CNN: P 0,96 / R 0,94 / F1 0,95.
  - Mask2Former: 0,95 / 0,90 / 0,93.
  - Línea base de OCR + morfología: F1 0,78.
- **Por tipo, con Mask R-CNN (P/R):** negra 0,97/0,98; con borde 0,97/0,88. Las reglas, en las censuras con borde, dan R 0,44 y F1 0,57.
- **En páginas limpias:**
  - Entrenando con páginas limpias: Mask R-CNN F1 0,91 con 52 falsos positivos; Mask2Former F1 0,89 con 2 falsos positivos.
  - **Sin páginas limpias en el entrenamiento: entre 84 y 97 falsos positivos** [V, corregido].
- **Datos necesarios.** Con el 20 % de los datos de entrenamiento ambos quedan cerca del resultado final. Eso son **unas 200 páginas o ~1.600 censuras**. El artículo dice "12.200 anotaciones", pero esa cifra no cuadra con su propio conjunto [V, corregido].
- **Costo de entrenar.** Unas 1,5 h **para los dos modelos juntos** en una Tesla P40 de 24 GB [V, corregido]. Que quepa en 16 GB **no está medido**.

**Qué se puede reutilizar:**
- **Pesos y ~1.000 páginas anotadas en COCO.** Están en [Zenodo 10805206](https://zenodo.org/records/10805206), con licencia CC BY 4.0, en un `resources.zip` de 3,6 GB [V]. Se pueden usar con atribución, sin pedir permiso.
- **Código de entrenamiento.** Está en [RubenvanHeusden/NeuralRedactedTextDetection](https://github.com/RubenvanHeusden/NeuralRedactedTextDetection), carpeta `training_scripts/`, pero **no tiene LICENSE** [V]. Conviene rehacer el entrenamiento directamente sobre [Detectron2](https://github.com/facebookresearch/detectron2), que es Apache-2.0 [V]. Son pocas líneas de configuración de Mask R-CNN.

**Por qué Mask R-CNN y no Mask2Former.** Mask2Former tiene menos falsos positivos (2 frente a 52), pero exige compilar la operación CUDA MSDeformAttn [sin verificar el detalle de compilación]. Empezar con Mask R-CNN, ajustar su umbral de confianza en desarrollo y pasar a Mask2Former solo si los falsos positivos en páginas limpias superan el criterio de abajo. YOLO no aporta nada aquí: ningún modelo de layout tiene una clase de censura, y la librería Ultralytics es AGPL-3.0 [V].

**Cuántas páginas etiquetar** [propio, apoyado en el 20 % ≈ 200 páginas del estudio]:
- **Entrenamiento:** unas 200 páginas de **al menos 6 colecciones**, con un 25-30 % de páginas **sin** censura **dentro del entrenamiento**. Esto último es lo que hace bajar los falsos positivos.
- **Clases:** `negra`, `blanca_con_borde` y `a_mano`. Siguen la taxonomía de [Strick 2021](https://alexstrick.com/posts/2021-12-15-redaction-taxonomy.html), que señala las cajas blancas sobre fondo blanco como las más difíciles; esa taxonomía no trae métricas.
- **Prueba:** unas 100 páginas de **al menos 3 colecciones que no aparezcan en el entrenamiento**, con unas 30 páginas limpias que incluyan tablas, sellos y bordes negros de fotocopia.
- **Herramienta y tiempo:** VGG Image Annotator o CVAT. El estudio usó VIA con 3 anotadores. El tiempo de anotación por página no está publicado.

**Cómo medirlo:**
- Precisión, recall y F1 por censura con IoU ≥ 0,5, **por colección** (mínimo, mediana y máximo).
- Falsos positivos por cada 100 páginas limpias.

**Criterio de aceptación** [propio]: en las colecciones retenidas, recall ≥ 0,85 en todas las colecciones y ≤ 5 falsos positivos por cada 100 páginas limpias.

**Paso 0, antes de etiquetar nada.** Correr el modelo de Zenodo sin afinar sobre unas 40 páginas propias: 20 con censura y 20 sin ella. Esa cifra dice cuánto cuesta la transferencia del dominio neerlandés moderno a las fotocopias de los años 50-70. Nadie la ha medido.

### Alternativa si falla

Si tras afinar el recall en las colecciones retenidas queda por debajo de 0,85 o los falsos positivos superan 5 por cada 100 páginas:
- Bajar la tarea a un **clasificador por página** ("tiene censura" o "no tiene"). Para eso sirve la misma red, usando la detección de mayor confianza.
- Mandar a revisión humana las páginas positivas para que una persona dibuje las cajas.
- La salida conserva el marcador `[CENSURADO]` solo donde una persona confirmó la caja, y en el resto de la página marcada pone `posible censura: no localizada`.

No volver a OpenCV: la línea base de reglas del estudio da F1 0,66 con 1.127 falsos positivos al añadir páginas limpias [V]. La heurística Edact-Ray da F1 0,16-0,30 en escaneos [V].

**Lo que no hay:**
- Ningún conjunto etiquetado de desclasificados de EE. UU. con cajas de censura.
- Ningún método de detección sobre la imagen publicado por History Lab, que trabaja con metadatos y con versiones comparadas [sin verificar: su página dio 403].
- Ninguna evaluación de un VLM localizando censuras.

---

## 3. Patrón de oro y medición

Diseño [propio], apoyado en los patrones de NZZ, Europeana y RVL-CDIP. Ninguna fuente lo prescribe tal cual.

**Unidad de muestreo.** El documento, o la familia de documentos con el mismo número de registro, más las versiones de otras liberaciones y las plantillas de formulario. De cada documento se toman **como máximo 5 páginas al azar**.

Motivo: las páginas de un mismo documento se parecen. Suponiendo una correlación intra-documento de 0,3 (supuesto propio), 600 páginas tomadas de a 10 por documento equivalen a unas 162 independientes, y tomadas de a 5 equivalen a unas 273. Esa correlación hay que **medirla primero** con las 130 páginas ya cotejadas.

**Estratos.** Todos se cruzan con **la colección o serie de origen**, que es lo que hoy falta:
- Tipo: cable en mayúsculas, informe mecanografiado, memorando, formulario, manuscrito o mixto, recorte de prensa, página con censura pesada.
- Época: 1948-59, 60-69, 70-79 y 80-2012.
- Idioma: inglés o español.

Cada celda no vacía de tipo × época lleva al menos 30 páginas. Las celdas raras se sobremuestrean 2 a 3 veces y luego se ponderan para dar cifras del banco entero.

**Tamaño, por niveles y en oleadas de 200 páginas:**

| Nivel | Páginas | Qué se etiqueta | Para qué |
|---|---|---|---|
| Estructura | 1.200 (unos 240 documentos) | Tipo de página; cajas de censura, sello, encabezado y manuscrito | Fallos de periferia y censura. Es barato |
| Entidades | 400 de esas | IDs, nombres, fechas y cifras verificados contra la imagen; doble revisión del 20 % | Criterio principal: recall de errores graves |
| Transcripción completa | 100 | Texto corregido | Solo calibrar CER/WER, no decidir ajustes |

Para orientarse, intervalos de Wilson al 95 % [propio]:
- Un recall de 0,90 medido con 22 eventos va de 0,72 a 0,98; con 100 eventos, de 0,83 a 0,95; con 200, de 0,85 a 0,93.
- Se dejan de añadir oleadas cuando el intervalo del criterio principal en cada estrato baja de ±5 puntos, ya con el efecto de diseño incluido.

Las 1.200 páginas no caben en dos semanas. La primera oleada (§7) son 300.

**Separación, para dejar de sobreajustar:**
1. **Tres bolsas por colección:**
   - Desarrollo, ~50 %: se mira y se ajusta libremente.
   - Validación, ~25 %: se usa para elegir entre alternativas.
   - **Retenida, ~25 %:** al menos 3 colecciones enteras que nadie mira.
2. **Sin fugas entre bolsas.** Ninguna familia de duplicados puede quedar repartida entre dos bolsas. Es el aviso de RVL-CDIP: el 35,2 % de su prueba se filtró [V].
3. **Congelar el código y los umbrales antes de abrir la bolsa retenida.** Cada apertura se anota en un registro. Si hay que corregir algo después, se reserva una colección nueva.
4. **Reportar siempre mínimo, mediana y máximo por colección**, no el promedio. Con menos de unas 10 colecciones no se puede estimar la varianza entre colecciones, así que conviene **más colecciones antes que más páginas por colección**.
5. **Canario.** Cada colección nueva que entra al pipeline aporta 20-30 páginas etiquetadas antes de fiarse de cualquier regla sobre ella.

**Lo que no hay que copiar.** La Biblioteca Británica eligió a mano las zonas más nítidas y su 78 % de exactitud de palabra es un techo, no un promedio ([D-Lib 2009](https://dlib.org/dlib/july09/munoz/07munoz.html)) [V]. Europeana midió la exactitud sobre la página serializada y le salió 20-23 %, porque domina el error de orden de lectura [sin verificar en la verificación independiente]. Hay que medir por entidad y por línea.

---

## 4. Señal de error

**Qué probar.** El **desacuerdo, alineado por palabra y por entidad, entre GLM-OCR y un lector de otra familia**, más filtros baratos de formato y de lista cerrada. DocTR es el candidato que ya propone `ocr-tecnicas.md`. La señal se usa para ordenar la cola de revisión, no para certificar.

**Por qué esta y no otra:**
- **La probabilidad de token es la señal más débil en todo lo medido.**
  - Exactitud de abstención (A-Acc): 0,669 con probabilidad de token, frente a 0,722 con un juez y 0,750 con sondas ([arXiv 2511.19806](https://arxiv.org/html/2511.19806)). Es exactitud, no precisión, y está medida en texto de escena y vídeo [V, corregido].
  - Con **GLM-OCR concretamente**, el consenso entre 5 vistas de la misma imagen supera a la log-probabilidad con la misma cobertura. Errores graves (MD@2): 0,9 frente a 5,8 por mil en ICDAR13 y 0,7 frente a 2,2 en IIIT5K. La ganancia en CER es pequeña (0,4-0,9 puntos), y todo es sobre **recortes de palabra de escena** ([arXiv 2603.19790](https://arxiv.org/html/2603.19790); código en [phare111/GRC](https://github.com/phare111/GRC), sin licencia declarada) [V, corregido].
- **El desacuerdo entre varios VLM detecta errores de forma modesta.** F1 de 48-51, frente a 36-40 de un juez VLM, sobre 1.000 páginas PDF modernas ([CE-OCR, arXiv 2504.11101](https://arxiv.org/html/2504.11101v3)) [V]. El 7,3 % de páginas enviadas a la ruta cara no se puede usar como estimación de costo, porque depende del umbral [V, corregido].
- **La confianza calibrada solo sirve para lotes, y depende del motor.** En Berlín, la correlación entre la confianza de palabra y el WER va bien con Tesseract (r de −0,84 a −0,95) y se derrumba con Kraken (r = −0,385, R² 0,10) y con Eynollah (R² 0,19) [V, corregido]. La de GLM-OCR no se puede suponer.
- **El léxico no atrapa las sustituciones por palabras válidas.** Entre el 77,5 % y el 82 % de los errores tienen distancia de edición 1-2, y "many errors cannot be detected using lexical filtering… alone" ([arXiv 2602.14524](https://arxiv.org/html/2602.14524), impreso del siglo XVIII) [V]. CALI → CALL se detecta con una **lista cerrada** de topónimos y siglas. Un año cambiado solo se detecta con el **rango** 1948-2012, con la fecha del propio cable o con otra lectura.
- **El desacuerdo no ve los errores compartidos.**
  - DAISY vio el mismo error en 5 de 5 corridas [V en `ocr-tecnicas.md`].
  - En el blog de tres modelos, el desacuerdo dejó revisar el 4 % del texto y atrapó el 76 % de los errores. De los 33 errores compartidos que quedaron, solo 3 eran fechas o cifras; el resto eran normalizaciones ortográficas y zonas dañadas ([generativehistory](https://generativehistory.substack.com/p/when-models-disagree-transcription)) [V, corregido].
  - El 34 de 35 de OpenRouter es **el mejor par elegido después de ver los resultados**, sobre 8 páginas sintéticas ([openrouter](https://openrouter.ai/blog/insights/best-ocr-model/)) [V, corregido]. Es una cota optimista.

**Cómo medirlo:**
1. **Métrica única de decisión: errores graves recuperados por cada 100 palabras revisadas.** Los errores graves son ID, nombre, fecha y cifra. Comparar cada señal **con el mismo presupuesto de revisión** (por ejemplo, el 5 % y el 10 % de las palabras con más sospecha). Las señales a comparar:
   - (a) probabilidad de token, como línea base ya medida;
   - (b) desacuerdo con DocTR;
   - (c) lista cerrada + formato + rango;
   - (d) la unión de (b) y (c);
   - (e) el consenso entre 2-3 vistas de GLM-OCR (resolución o recorte distintos), que es barato y es lo único medido con este modelo.
2. **Dónde medir.** En la bolsa de validación y luego en la retenida, por colección, con el intervalo de confianza. Contar aparte **los errores que comparten los dos lectores**. Ese número es el techo de cualquier señal de desacuerdo.
3. **Banco sintético sin etiquetado manual.** Renderizar texto de cables con nombres y años alterados y con degradación de fotocopia, siguiendo el protocolo de perturbación de [arXiv 2605.27750](https://arxiv.org/html/2605.27750). Mide cuánto "repara" GLM-OCR hacia palabras reales y si el segundo lector lo delata. GLM-OCR **no** estaba entre los modelos de ese artículo y no hay código publicado [V, corregido].
4. **La probabilidad de token queda solo como estimador de calidad por página o por lote**, calibrada como en Berlín, y únicamente si en nuestra validación correlaciona con el error por página. Hay código de referencia en [qurator-spk/sbb_ocr_conf_eval](https://github.com/qurator-spk/sbb_ocr_conf_eval), sin LICENSE. El clasificador por bloque de Luxemburgo es GPL-3.0 ([natliblux/nautilusocr](https://github.com/natliblux/nautilusocr)); su umbral θ = 0,95 salió de un primer experimento, no es de producción [V, corregido].

---

## 5. Motor

**Recomendación: mantener GLM-OCR.** No hay evidencia para cambiarlo en este material. Solo se complementa con un segundo lector, como en §4.

- **No existe una medición pública sobre cables o fotocopias mecanografiadas de EE. UU. de 1950-70 con ningún motor.** Los repositorios grandes de este material no publican motor ni tasa de error:
  - CREST (CIA): unos 930.000 documentos y 12 M de páginas [sin verificar].
  - History Lab: más de 18 M de páginas. Advierte de "texto basura" en las colecciones de la CIA [sin verificar, página 403].
  - Las liberaciones JFK de ABBYY, publicadas en [abbyy/JFK-OCR](https://github.com/abbyy/JFK-OCR) con CC BY 4.0 y sin tasa de error [V].
  - Epstein ([Nieman Lab](https://www.niemanlab.org/2026/03/ai-powered-search-is-fueling-a-wave-of-epstein-files-transparency-projects/)) [sin verificar].

  Todos mitigan enlazando cada dato a la imagen y con búsqueda tolerante a errores. Esto ya está en N0.
- **"Reading the Archive by Machine" (2026)** ([web](https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/)) [V, corregido]:
  - Impreso de 1612-1807: GLM-OCR tiene CER 10,03 %, frente a 2,58 % de Chandra 2, 2,59 % de Infinity Parser 2 y 2,15 % de Gemini (96 páginas).
  - Periódico limpio: empatan (0,67 frente a 0,58).
  - Multicolumna: GLM-OCR da F1 44,7 frente a 90,2, pero **sobre solo 8 páginas**.
  - **No hay mecanografiado.** En el mecanografiado de Berrutti, GLM-OCR tiene una mediana de 4,43 % (`ocr-tecnicas.md`).
- **Churro 3B** supera a Gemini 2.5 Pro en impreso histórico (82,3 frente a 80,9). Pero su corpus excluye a propósito el material posterior a mediados del siglo XX, y sus pesos tienen licencia `qwen-research`, no comercial ([arXiv 2509.19768](https://arxiv.org/html/2509.19768v1)) [V, corregido]. Descartado.
- **Corregir solo el texto (sin imagen) sí mejora un OCR malo de origen.** En Project Blue Book, GPT-4o bajó el CER del OCR de NARA de 0,276 a 0,179 en 100 páginas transcritas a mano ([sitio](https://sites.google.com/view/project-blue-book-ai-restored/restoration-process)) [V, corregido]. Eso no es comparable con GLM-OCR, que ya lee desde la imagen. Sigue valiendo "proponer, no sustituir".
- **Un único resultado sobre mecanografiado de mediados del siglo XX con modelos recientes.** Folclore esloveno, con Nanonets OCR-3 a CER 0,038 ([IJDAR 2026](https://link.springer.com/article/10.1007/s10032-026-00612-7)) [sin verificar: solo se vio un extracto].

**Cuándo reconsiderarlo.** Correr Chandra 2 sobre las 100 páginas del nivel "entidades" de la bolsa de validación. Cambiar de motor principal solo si mejora en **10 puntos o más** la cobertura exacta de entidades (Cov@0) **en todas** las colecciones retenidas, sin empeorar los periféricos [propio]. Si no, Chandra 2 queda como segundo lector para las páginas enrutadas.

---

## 6. Personas: protocolo mínimo

Complementa a `ocr-tecnicas.md` §5.2, que ya cubre la verificación por entidad, los errores plantados, la doble revisión de IDs y el anclaje. Aquí va solo lo que aportan otros archivos.

1. **Patrón de oro con doble lectura ciega.** Dos voluntarios transcriben las entidades de cada página sin ver el OCR, y un tercero arbitra las diferencias. Lo que nadie puede leer se marca ilegible. Es el modelo de doble tecleo con reconciliación de FromThePage ([blog 2012](https://content.fromthepage.com/quality-control-for-crowdsourced-transcription/)) [V, es un blog].
   - El acuerdo entre lectores separa bien lo fácil de lo difícil. En Southern Weather Discovery, el consenso de 20 voluntarios con umbral del 60 % dio 98,99 %, y 99,84 % con remuestreo. Con 8 réplicas se llega a cerca del 99,5 % ([PMC9214331](https://pmc.ncbi.nlm.nih.gov/articles/PMC9214331)) [V, corregido; son tablas numéricas manuscritas].
   - Con 5 a 10 voluntarios no hay presupuesto para 8 réplicas. Se usan **2 lecturas más un árbitro**, solo para entidades.
2. **Regla de Wikisource: quien corrige no valida** ([Help:Page Status](https://en.wikisource.org/wiki/Help:Page_Status)) [sin verificar en la verificación independiente]. Cada página guarda estado, usuario, fecha y versión. Basta con una tabla.
3. **La cola mezcla tres fuentes:**
   - páginas con desacuerdo entre lectores;
   - entidades que caen fuera de la lista cerrada o del formato;
   - **una muestra aleatoria fija del 5 % de lo que nadie marcó** [propio].

   Sin esa muestra aleatoria no se sabe cuánto se escapa por los errores que comparten los lectores. En RVL-CDIP, además, la muestra subestimó el error frente a la revisión exhaustiva: 8,1 % frente a 8,97 % [V].
4. **Medir antes de escalar.** En las primeras 50 páginas, cronometrar los minutos por página y el porcentaje de entidades alteradas. No hay ninguna cifra publicada fiable de páginas por hora en prosa mecanografiada degradada. La de Bentham (141 s por transcripción, en `ocr-tecnicas.md`) no se pudo releer en esta pasada [sin verificar aquí].
5. **Expulsión por calidad.** Si un voluntario deja pasar más de un tercio de los errores plantados, sus validaciones no cuentan para N2 [propio, umbral a revisar con el piloto].

Lo que no hay que copiar:
- NARA Citizen Archivist no tiene revisión formal ([FAQ](https://www.archives.gov/citizen-archivist/faqs)) [sin verificar en la verificación independiente].
- Trove solo tiene corregido el 6,38 % de sus artículos [sin verificar].

Ninguno de los dos publica una tasa de error de lo ya corregido.

---

## 7. Plan de dos semanas

Cada paso tiene un criterio medible. "Bolsa" se refiere a la separación de §3.

| # | Paso | Días | Criterio de éxito |
|---|---|---|---|
| 1 | Inventariar las colecciones del banco y asignar cada colección a una bolsa (desarrollo / validación / retenida, con ≥ 3 colecciones retenidas). Agrupar las familias de duplicados por número de registro | 1 | Lista cerrada con ≥ 10 colecciones; ninguna familia repartida entre bolsas, comprobado con un script sobre los números de registro |
| 2 | Con las 130 páginas ya cotejadas, estimar la correlación intra-documento del número de errores por página | 0,5 | Valor numérico de la correlación, que fija las páginas por documento (5 si ≥ 0,2; si no, hasta 10) |
| 3 | Censuras, paso 0: correr el modelo de Zenodo (Mask R-CNN y, si instala sin compilar a mano, Mask2Former) sobre 40 páginas propias (20 con censura y 20 sin ella), sin entrenar | 1 | P/R por tipo y falsos positivos en las 20 limpias. Este número decide cuánto afinar, no si se afina |
| 4 | Primera oleada del patrón de oro: 300 páginas (unos 60 documentos × 5) de ≥ 8 colecciones, estratificadas por tipo y época, con etiquetas de estructura (incluidas las cajas de censura en 3 clases); 25-30 % sin censura | 4-5 (en paralelo con 5-6) | 300 páginas etiquetadas, ≥ 30 por estrato de tipo, doble anotación en el 10 % con IoU medio ≥ 0,7 entre anotadores |
| 5 | Regex de marcas de exención (25X1, 25X1A, B1-B9, 1.4(a-h), (b)(1)-(b)(9)) sobre la salida actual | 0,5 | Recall ≥ 0,8 y precisión ≥ 0,9 en las marcas de la bolsa de desarrollo |
| 6 | Segundo lector (DocTR) sobre la bolsa de desarrollo y alineación por entidad con GLM-OCR; añadir lista cerrada y formato/rango | 2 | El script produce el desacuerdo por entidad; se cuenta qué fracción de los errores conocidos comparten ambos lectores |
| 7 | Comparar las señales (a)-(e) de §4 con un presupuesto igual del 5 % y del 10 % de palabras, en la bolsa de validación | 1 | La señal elegida recupera ≥ 2 veces más errores graves por cada 100 palabras revisadas que la probabilidad de token, en todas las colecciones de validación. Si ninguna lo logra, se informa y no se despliega |
| 8 | Afinar Mask R-CNN con unas 200 páginas de desarrollo + validación (incluidas las limpias en el entrenamiento); ajustar el umbral en validación; medir la memoria en 16 GB | 1-2 | Entrena en 16 GB con lote ≤ 2. En validación: recall ≥ 0,85 y ≤ 5 falsos positivos por cada 100 páginas limpias |
| 9 | Congelar todo y abrir **una vez** la bolsa retenida para censuras y señal de error. Registrar la apertura | 0,5 | Censuras: recall ≥ 0,85 en **cada** colección retenida y ≤ 5 falsos positivos por cada 100 limpias. Señal: se mantiene ≥ 2 veces la de la probabilidad de token. Si falla, se activa la alternativa de §2 y no se reajusta sobre la retenida |
| 10 | Piloto con voluntarios: 50 páginas con doble lectura ciega de entidades, árbitro, 5-10 % de errores plantados y cronómetro | En paralelo, días 6-10 | Minutos por página medidos; acuerdo entre lectores por tipo de entidad; detección de errores plantados ≥ 70 % por voluntario |

Fuera de las dos semanas: completar el patrón de oro hasta 1.200 / 400 / 100 páginas, comparar con Chandra 2 (§5) e integrar los niveles N0-N3.

---

## 8. Lo que no se pudo verificar o resultó falso

**Corregido por el verificador** (en este informe se usa la versión corregida):
- "El 20 % de los datos son ~12.200 anotaciones" (van Heusden) es **falso** según el propio conjunto. Son unas 1.600 censuras, o unas 200 páginas.
- "1,5 h por modelo" es **falso**: son 1,5 h para los dos modelos juntos.
- "Mask2Former da 2 falsos positivos en páginas limpias" solo vale **si se entrena con páginas limpias**. Si no, los dos dan entre 84 y 97. Esto también corrige a `ocr-tecnicas.md` §3(b).
- "El repositorio de van Heusden no tiene licencia, hay que pedir permiso": vale para el código, pero **los pesos y los datos sí son CC BY 4.0** en Zenodo.
- "Luxemburgo usa θ = 0,95 en producción y no tiene código": θ = 0,95 fue un primer experimento, y el código existe (nautilusocr, GPL-3.0).
- "Project Blue Book no midió nada": **falso**. Midió el CER en 100 páginas (de 0,276 a 0,179). La frase "imposible saber" se refiere solo a la colección MLK.
- "Southern Weather: el 56 % de las entradas tuvo cero errores" es **falso**: el artículo dice "bajo riesgo". Sin remuestreo, el consenso de 20 da 98,99 %, no 99,84 %.
- RVL-CDIP abarca de los años 50 a 2006, no de los 50 a los 90. Que sea "mecanografiado" es una inferencia, no algo que diga el artículo.
- arXiv 2511.19806 mide exactitud de abstención, no precisión.
- arXiv 2605.27750 no incluye a GLM-OCR.
- El 7,3 % de enrutamiento de CE-OCR no se puede trasladar a otro caso. CE pierde en la banda alta solo con GPT-4o y Qwen2-VL-72B.
- OpenRouter 34/35: es el mejor par elegido a posteriori, sobre 8 páginas sintéticas.
- Errores compartidos en el blog de tres modelos: casi todos eran normalizaciones ortográficas y zonas dañadas; solo 3 eran fechas o cifras.
- Licencias:
  - yolo11-document-layout es MIT, pero la librería Ultralytics es AGPL-3.0.
  - Heron es Apache-2.0.
  - Churro es `qwen-research`, no comercial.
  - NDNP-Open-OCR es CC0.
- DocumentCloud 2023 no saca ninguna conclusión sobre censuras ni sellos. Esa conclusión era una inferencia.

**Sin verificar** (no se usa como dato):
- History Lab y el Declassification Engine: no hay método de detección de censuras ni motor de OCR publicado (página 403).
- CREST: no hay ningún reproceso de terceros conocido.
- La guía de MuckRock.
- KB Lab (2.000 páginas, página 403), ENP de Europeana (licencia y URL), Impresso NZZ (licencia).
- Booth (LREC 2022), Kettunen (Finlandia), Springmann y eMOP, Alex Strick.
- Transcribe Bentham (141 s por transcripción), Anti-Slavery Manuscripts (A/B), crowd.loc.gov.
- Wikisource, Trove, NARA Citizen Archivist.
- El artículo esloveno de IJDAR 2026, la tesis de Virginia Tech, TPDL 2023 (TPDLTextRedaction).
- Las cifras de detección léxica de Dannélls y Virk y de Khirbat.

**No medido por nadie:**
- Cómo transfiere el detector neerlandés a las fotocopias de los años 50-70 (paso 3).
- La memoria de entrenamiento en 16 GB.
- La tasa de detección y de falsas alarmas del desacuerdo entre dos motores en fotocopias degradadas.
- La correlación intra-documento de la calidad del OCR.
- Las páginas por hora de revisión en este material.
- Si la confianza de GLM-OCR estima la calidad por página.
