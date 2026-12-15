# Del OCR a un archivo citable: qué hacer con GLM-OCR en los desclasificados sobre Colombia

Fecha: 14 de diciembre de 2026. Sale de siete líneas de investigación (cada una con verificación independiente) y de la crítica que las cotejó. Convenciones:
- **[V]**: confirmado por el verificador, a veces con matiz, y en ese caso se usa la versión matizada.
- **[sin verificar]**: la fuente no se pudo abrir o nadie la verificó de forma independiente.
- Lo que el verificador marcó como *no respaldado por la fuente* o *refutado* no aparece como dato. Solo se menciona en §7 y §9 para que nadie lo vuelva a citar.

Una comprobación propia, hecha al escribir esto en nuestro código y no en la literatura. El cliente que usamos (`exp/juez/comun.py`) solo envía `max_tokens: 8192` y `temperature: 0`. El `generation_config.json` del modelo descargado (snapshot `2e85a628…`) no trae `repetition_penalty`. **La corrida base de 152 páginas fue, por tanto, decodificación voraz pura, sin penalización de repetición.** Esto zanja la contradicción 1 de la crítica: ver §3(e).

---

## 1. Conclusiones en una página

1. **El problema principal no es elegir el motor: es que los errores no avisan.** En el único estudio independiente sobre material parecido (informes mecanografiados de la dictadura uruguaya en microfilm, en español), GLM-OCR tiene un CER mediano de 4,43 % [V]. Pero solo recupera exactas el 66 % de las entidades y el 28 % de los identificadores [V] ([arXiv 2610.33004](https://arxiv.org/abs/2610.33004)). El modelo que más acierta, Qwen 3.6, también sustituye nombres por otros verosímiles ([arXiv 2607.24077](https://arxiv.org/html/2607.24077v3)). Cambiar de modelo reduce el error, pero no lo vuelve visible. **Para un archivo citable vale más marcar la duda que bajar el error unos puntos.** La hoja de ruta empieza por ahí.
2. **Gran parte del valor está en reglas baratas alrededor del modelo actual.** Esas reglas son: detectores de bucle y de longitud, validación de entidades contra un léxico y contra formatos fijos (números 201-, CITE, fechas de cable), marcadores explícitos de censura y de "no leído", y niveles de publicación. Nada de esto exige descargar modelos y todo se puede medir esta semana en el patrón de oro de 22 páginas.
3. **La penalización de repetición no explica los cambios de nombres y cifras**, porque nunca se aplicó. Debe quedarse fuera por defecto. Solo se usa en un reintento de las páginas que entraron en bucle, y midiendo si ese reintento inventa texto. La evidencia es una anécdota sobre una tabla ([issue #240](https://github.com/zai-org/GLM-OCR/issues/240)) [V].
4. **Un segundo lector solo sirve si sus errores no coinciden con los nuestros, y eso hay que medirlo.** Tesseract no sirve: su CER mediano es de 11,9 % en el mismo corpus [V]. Qwen 3.6 tampoco: tiene 35B parámetros y tarda 53,9 s por página [V]. Los candidatos realistas son DocTR, que recupera el 70 % de los identificadores frente al 28 % de GLM-OCR [V], y Chandra-OCR 2, con 73 % de entidades exactas [V]. El supuesto de que los lectores fallan en sitios distintos no está medido en fotocopias, y una fuente lo declara "irreducible" justo cuando la imagen es ambigua ([arXiv 2605.25781](https://arxiv.org/pdf/2605.25781)) [V].
5. **El modo oficial por regiones (SDK con PP-DocLayoutV3) no es la cura del fallo (a).** Por diseño descarta encabezados, pies y números de página ([config.yaml](https://github.com/zai-org/GLM-OCR/blob/main/glmocr/config.yaml)) [V]. Además, los propios mantenedores documentan que pierde regiones que la página entera conserva y que en los recortes reescribe decimales y fechas (issues #209, #210 [V], #241, #268, #269, #270). Debe usarse como pasada complementaria para la periferia y como detector de cajas, nunca como sustituto de la página entera.
6. **La corrección con LLM debe proponer, no sustituir.** Cuatro fuentes muestran que degrada texto que ya estaba bien (HIPE-OCRepair, [arXiv 2608.24976](https://arxiv.org/abs/2608.24976), [2605.27750](https://arxiv.org/abs/2605.27750), [2510.06743](https://arxiv.org/abs/2510.06743)) [V]. El argumento de que "hace falta un modelo de 70B o más" no se sostiene: en inglés, Gemma-2-9B mejora el CER un 28 % ([arXiv 2502.01205](https://arxiv.org/abs/2502.01205)) [V]. Un LLM de pago solo debe transcribir desde la imagen las páginas enrutadas, y su salida queda como candidata.
7. **Hay recursos gratuitos que nadie del proyecto está usando:**
   - Muchos de nuestros PDF llevan números de registro de la colección JFK (104-10218-10007, 198-10005-10018, 124-90139-10002, 177-10001-10305). NARA publicó esos registros en varias tandas, y ya existe un método para emparejar versiones ([diff-jfk](https://github.com/ivanov/diff-jfk)) [V].
   - FRUS está en TEI XML de dominio público ([HistoryAtState/frus](https://github.com/HistoryAtState/frus)) [V] y trae listas de criptónimos por volumen.
   
   Ambas cosas dan un segundo testigo textual y patrón de oro sin transcribir a mano.

**Una advertencia sobre toda la evidencia.** Lo que se presenta como "medido en material parecido" viene de **un solo corpus**: Berrutti, 175 imágenes, dos preprints del mismo grupo, sin intervalos de confianza. Eso cuenta como un estudio, no como seis. Nadie ha medido nada en fotocopias de cables estadounidenses en inglés. Nuestro patrón de oro es la única evidencia directa que tendremos.

---

## 2. Hoja de ruta

Orden: valor esperado para el objetivo (errores avisados y cada dato rastreable a su página), dividido por costo. "Descarta si" es el resultado en el banco de 22 páginas (13 dev + 9 test) que haría abandonar la acción.

| # | Acción | Fallo | Tramo | Evidencia | Descarta si… |
|---|---|---|---|---|---|
| 1 | Guardas deterministas: detector de bucle (zlib/n-gramas, `finish_reason=length`), tope de `max_tokens` proporcional a la tinta, razón longitud/tinta, filtro de página casi vacía | (e), (d) | Esta semana | Media | No marca la página en bucle, o marca más del 5 % de las páginas buenas |
| 2 | Política de decodificación: sin penalización por defecto; reintento solo de páginas marcadas, con `repetition_penalty` 1.05 o `no_repeat_ngram` y con la zona de puntos guía enmascarada; comprobar si el servidor vLLM usa MTP/especulativa | (e), sin empeorar (c)/(d) | Esta semana | Débil | El reintento no termina la página en bucle, o introduce cualquier texto inventado o sustitución de entidad en las 22 |
| 3 | Validación de entidades: léxico de criptónimos y nombres (corpus + listas FRUS), regex de formatos (201-nnnnnn, CITE, DTG de cable, fechas), distancia de edición ≤2 → marca `[?]` | (c) | Esta semana | Media (lógica); sin medición previa | Captura menos del 30 % de los errores de entidad conocidos, o marca más del 20 % de las entidades correctas |
| 4 | Marcadores explícitos en la salida y esquema de página (JSON): `gap reason=redacted`, `unclear`, `no-leído: encabezado/manuscrito/figura`, caja y tipo de región; cortar el texto cosido en cada censura | (b), (a), (f) y trazabilidad | Esta semana | Media (estándares TEI) | El recall de censuras marcadas no supera al actual, o la censura insertada parte frases que eran continuas (FP en páginas sin censura > 2) |
| 5 | Métricas por entidad en el banco (Entity CER, Cov@0/Cov@2 por tipo: ID, persona, fecha, cifra) como criterio de decisión de todo lo demás | (c), objetivo | Esta semana | Fuerte (es la métrica del único estudio parecido) | No aplica: es el instrumento. Si el orden de las configuraciones no cambia frente a CER, dejar de reportar CER |
| 6 | Segundo testigo de copia: emparejar por número de registro JFK/CREST y comparar con otras liberaciones del mismo documento (método diff-jfk); FRUS como testigo textual | (c), (b) | Esta semana a 2 semanas | Media (método) / débil (efecto) | Menos de 3 de los 23 documentos tienen otra versión localizable, o las versiones son el mismo escaneo |
| 7 | Segundo lector con desacuerdo alineado por entidad: DocTR (identificadores y cifras) y Chandra-OCR 2 (VLM distinto) | (c), (d), parte de (a) | Exige bajar modelos | Media (en otro material) | Recall de errores de entidad bajo 50 %, o más del 15 % de tokens marcados, o más de un tercio de los errores conocidos compartidos por ambos lectores |
| 8 | Logprobs como señal adicional (ya en el experimento propio): AUROC por entidad y unión con 3 y 7 | (c), (d) | Esta semana (ya corre) | Débil | AUROC por entidad < 0,70, o los errores tipo 1963→1965 tienen logprob alta |
| 9 | Pasada complementaria por regiones (SDK v0.1.5, `header/footer/number/footnote/aside_text` remapeados a `text`), solo para añadir periferia y cajas; el cuerpo sigue saliendo de la página entera | (a), (f), cajas para trazabilidad | Exige bajar modelo de layout | Débil (solo autores) y en contra (issues) | Recall de periféricos < +20 puntos, o regiones perdidas, o cualquier fecha/cifra reescrita en el texto de región que se usaría |
| 10 | Enrutamiento: estado por página (aceptable, dudoso, a humano, a LLM de pago) según 1, 3, 7 y 8; LLM de pago (Gemini) transcribe desde la imagen y su salida queda como candidata | Objetivo, costo | 1-2 semanas | Media (patrón) / débil (efecto) | Para capturar el 80 % de los errores de entidad hay que enrutar más del 25 % de las páginas |
| 11 | Interfaz de verificación por entidad (recorte + correcto/corregir/ilegible), errores plantados, doble revisión de IDs y criptónimos, niveles de publicación N0-N3 | Objetivo | Varias semanas | Media (proyectos de crowdsourcing) | Piloto: los voluntarios detectan menos del 70 % de los errores plantados, o aceptan el OCR erróneo más que con el OCR oculto (anclaje) |
| 12 | Muestreo de aceptación por lote y estrato (plan tipo Z1.4, unidad no conforme = página con ≥1 entidad errónea) | Objetivo | Varias semanas | Media (práctica institucional, otro objeto) | La simulación con las 152 páginas no consigue ±5 puntos con n ≤ 125 por estrato |
| 13 | LoRA de GLM-OCR con páginas corregidas por voluntarios, con marcadores de censura/ilegible en la salida | (a), (b), (c) | Varias semanas, después de 11 | Débil-media (otro material) | Cov@0 no mejora en el test, aumentan las sustituciones hacia nombres vistos en entrenamiento, o empeoran las páginas limpias |

**Lectura de la tabla.** Los puntos 1 a 5 son una semana de trabajo con lo instalado. Cubren (e), hacen visible (b) y (a), y dan la primera señal de duda sobre (c). Los puntos 6 y 7 son la apuesta para (c). El 9 es una prueba con riesgo, no una mejora segura. El 13 va al final a propósito: sin datos de revisión y sin el banco por entidad no hay forma de saber si ayuda.

---

## 3. Cada fallo: qué dice la evidencia y qué hacer

### (a) Encabezados, pies, sellos, números de página, notas manuscritas y encabezados de cable

**Qué dice la evidencia.** Nadie resuelve esto por defecto:
- El SDK oficial de GLM-OCR **descarta** `header, footer, number, footnote, aside_text, reference, header_image, footer_image`. Los sellos (`seal`) sí van a `text`, así que no hay que remapearlos ([config.yaml](https://github.com/zai-org/GLM-OCR/blob/main/glmocr/config.yaml)) [V].
- Las cifras de GLM-OCR en olmOCR-bench (75,2) se reportan *excluyendo* la categoría Headers & Footers ([model card](https://huggingface.co/zai-org/GLM-OCR)) [V].
- olmOCR también elimina encabezados y pies por diseño [sin verificar en la fuente].

Por eso, proponer olmOCR o el SDK "para recuperar encabezados" contradice lo que hacen por defecto (contradicción 9). La mejor pista es indirecta. Transcribe Bentham muestra que también a los voluntarios se les escapan sobre todo las omisiones, como notas marginales y secciones saltadas ([Causer et al.](https://melissaterras.org/wp-content/uploads/2018/08/fqx064.pdf)) [V].

**Qué hacer:**
- Medir el recall de periféricos como métrica separada (ya está en el banco).
- Probar la pasada por regiones con el remapeo (acción 9) **solo como añadido**: el texto de región que no aparece en la salida de página entera se añade como bloque etiquetado `[ENCABEZADO]`/`[SELLO]` con su caja.
- Lo que no se lea queda marcado `no-leído: encabezado|manuscrito` (acción 4), para que el voluntario sepa que falta.
- El experimento propio de bandas puede ser la alternativa más barata. Esta investigación no lo repite.

Sobre los encabezados de cable: no hay evidencia de que PP-DocLayoutV3, entrenado en documentos modernos, los etiquete como `header`. Eso hay que mirarlo superponiendo sus cajas en las páginas de cable del oro.

### (b) Censuras que desaparecen y texto cosido

**Qué dice la evidencia.** El único estudio medido es sobre documentos FOIA neerlandeses escaneados, modernos ([PMC12662892](https://pmc.ncbi.nlm.nih.gov/articles/PMC12662892/)) [V]:

| Método | Precisión | Recall | F1 | Falsos positivos en páginas sin censura |
|---|---|---|---|---|
| Mask R-CNN | 0,96 | 0,94 | 0,95 | 52 |
| Mask2Former | 0,95 | 0,90 | 0,93 | 2 (recall 0,83 en ese escenario) |
| OCR + morfología | 0,85 | 0,72 | 0,78 | 1.127 |

En páginas limpias **el más robusto es Mask2Former, no Mask R-CNN** (contradicción 8). El "OCR + morfología" de ese estudio no equivale a detectar recuadros con OpenCV, así que no permite juzgar nuestro detector. Añadir un filtro de texto con Tesseract empeoró el F1 (de 0,91 a 0,89). **Para las marcas 25X1 en fotocopias no hay ninguna evidencia.** TEI no tiene elemento de censura: se modela con `<gap reason="...">` y un valor propio ([TEI gap](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-gap.html)) [V].

**Qué hacer:**
- Seguir con el detector OpenCV del experimento propio.
- Medir los falsos positivos en páginas sin censura: tablas, pies, sellos y bordes negros de fotocopia.
- Convertir cada detección en un marcador `[CENSURADO]` que **corta** el flujo de texto (acción 4).
- Las 25X1 se tratan como texto que el OCR sí lee a veces. Con una regex sobre la salida y un marcador.
- Solo si el detector OpenCV da F1 < 0,8 en el oro: anotar unas 60 páginas y afinar Mask2Former.

### (c) Nombres, fechas, cifras y criptónimos cambiados sin aviso

**Qué dice la evidencia.**
- Es un fallo general de los VLM de OCR, no de nuestra configuración. Sustituyen entidades por otras del mismo tipo, a menudo en regiones legibles, con impacto mínimo en el CER ([arXiv 2607.24077](https://arxiv.org/html/2607.24077v3)) [V].
- En Berrutti, la cobertura exacta de GLM-OCR es 66,3 % en total, 27,8 % en identificadores y 56,6 % en personas. Su Entity CER (32,5 %) duplica el CER global (14,5 %) [V]. Esa brecha no es una regla general: Chandra pasa de 14,6 a 20,9 y Tesseract de 20,3 a 24,4 [V].
- Pedir `[ilegible]` en el prompt no funciona, al menos en los modelos que aceptan prompt libre [V]. A GLM-OCR no se le probó, porque solo admite tres prompts.
- Los logprobs no tienen validación cuantitativa en OCR con VLM. La probabilidad de token (0,669) quedó por debajo de un juez VLM (0,722) y de sondas sobre estados ocultos (0,750), pero medido en texto de escena y vídeo ([arXiv 2511.19806](https://arxiv.org/html/2511.19806)) [V].
- Repetir la misma lectura no detecta errores sistemáticos: un error de Mistral OCR apareció en las cinco corridas ([DAISY](https://daisy.org/activities/projects/ai-special-interest-group/can-a-vision-llm-faithfully-transcribe-two-million-words/)) [V].
- La penalización de repetición **no es la causa**: no se aplicó (ver la nota inicial).

**Qué hacer, en orden de costo:**
1. Acción 3: léxico y formatos. Es lo que mejor ataca las sustituciones de entidades del mismo tipo cuando el sustituto no existe (PORUMEN, Karamansina, un 201- con formato válido pero no visto).
2. Acción 6: otra copia del mismo documento.
3. Acción 7: un segundo lector de otra familia.
4. Acción 8: logprobs como tercera señal.

Ninguna corrige el texto: todas lo marcan.

### (d) Texto inventado a partir de sellos y en recortes de prensa a columnas estrechas

**Qué dice la evidencia.** Las zonas sin información recuperable son "un disparador especialmente fuerte" de adiciones espurias [V]. Modelos distintos inventan palabras distintas para la misma región [V]. Esta es la única parte del problema donde el desacuerdo entre lectores tiene base razonable. Un informe técnico de producción detecta páginas en blanco o desvaídas sobre la imagen, con 98,2 % de precisión y 96,5 % de recall, porque "el modelo a veces genera texto aunque la página esté vacía" ([arXiv 2611.26358](https://arxiv.org/pdf/2611.26358)) [V]. Es su propio corpus de PDF, sin evaluación independiente. La afirmación de que el layout por regiones mitiga la alucinación es solo de los autores ([arXiv 2603.10910](https://arxiv.org/html/2603.10910v2)) [V].

**Qué hacer:**
- Acción 1: razón entre longitud de salida y tinta, por región. Si sale texto de una zona con poca tinta, se marca.
- Acción 7: desacuerdo con otro lector.
- Para los recortes de prensa a columnas estrechas, probar la pasada por regiones (acción 9) solo en esa clase de página.

### (e) Bucle de repetición en el índice con puntos guía

**Qué dice la evidencia.**
- Es un fallo conocido: el modelo "colapsa en bucles", sobre todo con "largas secuencias de puntos o puntuación repetitiva" ([arXiv 2607.24077](https://arxiv.org/html/2607.24077v3), §5.1) [V].
- El issue #220 de GLM-OCR es de Ollama/GGUF: el token de fin está mal configurado. No aplica a vLLM [V].
- Hay un detector de bucles por compresibilidad y n-gramas con 89,5 % de precisión, 92,0 % de recall y 0,06 % de falsas alarmas, en PDF modernos ([arXiv 2611.26358](https://arxiv.org/pdf/2611.26358)) [V].
- En otro VLM (Qwen2.5-VL-7B, manuscrito árabe), la decodificación voraz produjo bucles en ~28 % de las páginas de un conjunto ([arXiv 2608.22366](https://arxiv.org/html/2608.22366)) [V]. Es otro modelo y otro material.

**La contradicción 1, resuelta con nuestros datos.** La corrida base ya era voraz sin penalización, y dio **1 bucle en 152 páginas**, no el 28 %. El único dato en contra de la penalización es una fila inventada en una tabla alemana con `Table Recognition:` (#240): un caso, sin respuesta de los mantenedores [V]. Por tanto:
- Sin penalización por defecto.
- Con penalización o `no_repeat_ngram` solo en el reintento de las páginas que marque el detector. Medir en el reintento si aparece texto inventado o una entidad cambiada (el script `exp/decodificacion/sonda.py` ya barre 1.0/1.05/1.1/1.2).
- Una alternativa sin ese riesgo: enmascarar la zona de puntos guía antes de releer.

**Sospechoso pendiente.** La receta oficial de vLLM para GLM-OCR usa predicción de varios tokens (MTP) con decodificación especulativa [V, mencionado por el verificador del ángulo desclasificados]. Además, los issues #109 y #119 muestran fugas de pesos MTP al fusionar modelos afinados [sin verificar en esta pasada]. No encontré el comando con el que se lanza nuestro `vllm serve`. Hay que comprobar si lleva `--speculative-config` y, si es así, correr el banco con y sin MTP. Es una prueba de minutos.

### (f) Organigramas, mapas y tablas aplanados; fotos sin describir

**Qué dice la evidencia.**
- GLM-OCR no tiene un prompt para describir figuras. Los prompts libres están fuera de distribución ([model card](https://huggingface.co/zai-org/GLM-OCR)) [V].
- El SDK salta `chart` e `image` [V].
- Chandra-OCR 2 dice entregar descripciones de figuras y reconstruir formularios, pero es autoinformado y los issues #138 y #139 de Chandra reportan bugs en esas descripciones [V, según el verificador].
- No hay evidencia medida sobre organigramas en fotocopia.

**Qué hacer:**
- Que las regiones `image/chart` queden marcadas como `no-leído: figura`, con su caja (acciones 4 y 9).
- Para tablas y formularios, probar `Table Recognition:` sobre el recorte de región. Es un prompt soportado.
- Describir fotos es tarea para un humano o, en una fracción pequeña, para el LLM de pago. No merece un modelo nuevo ahora.

---

## 4. Modelos alternativos o complementarios

Lectura de la tabla:
- "Berrutti" = 175 imágenes de microfilm bitonal, en español ([CER: 2607.24077](https://arxiv.org/html/2607.24077v3); [entidades: 2610.33004](https://arxiv.org/abs/2610.33004)).
- Cov@0 = porcentaje de entidades recuperadas exactas.
- Las cifras de los propios fabricantes se marcan "autoinformado".

| Modelo | Berrutti CER media / mediana | Cov@0 (ID) | Otra evidencia | ¿Cabe en 12-16 GB? | Licencia | Papel recomendado |
|---|---|---|---|---|---|---|
| **GLM-OCR 0.9B** (actual) | 10,68 / 4,43 [V] | 66,3 (27,8) [V] | OmniDocBench v1.5 94,62, autoinformado [V] | Sí | MIT [V] | Motor principal |
| Qwen 3.6 35B-A3B sin razonamiento | 9,19 / 2,01 [V] | 85,4 (79,2) [V] | 53,9 s/página, 94 veces más lento que DocTR [V] | No sin cuantizar a ~4 bits y descargar a CPU | Apache-2.0 [sin verificar] | Solo, quizá, para páginas enrutadas. No como lector rutinario |
| Qwen 3.6 con razonamiento | 11,17 / 1,72 [V] | 68,0 (57,9) [V] | El razonamiento baja la mediana y empeora la cola | No | — | No |
| **Chandra-OCR 2 (5B)** | 13,19 / 4,38 [V] | 73,1 [V] | olmOCR-bench 85,8 y Old Scans 51,1, autoinformado [V] | ~10 GB de pesos en BF16; justo en 12 GB | OpenRAIL-M modificada; gratis para investigación y proyectos pequeños [V], confirmar | Segundo lector VLM |
| **DocTR** | — | 59,0 (70,1) [V] | 0,57 s/página [V] | Sí, sobra | Apache-2.0 [sin verificar] | Testigo de identificadores y cifras |
| PP-OCRv5 | — | 48,3 (63,1) [V] | — | Sí | Apache-2.0 | Alternativa a DocTR |
| Surya | 8,87 / 4,00 [V] | — | Resuelve lo ambiguo hacia palabras inglesas [V] | Sí | Restricciones comerciales [sin verificar] | Con cautela: en inglés su sesgo tapa errores |
| Gemma 4 | — / 3,27 [V, dato del verificador] | — | — | Según el tamaño [sin verificar] | — | Candidato no estudiado |
| PaddleOCR-VL 1.5 / 1.8 (0.9B) | 12,06 / 5,97 [sin verificar] | — | olmOCR-bench Old Scans 37,8 [V]; v1.8 97,44 en OmniDocBench v1.6, autoinformado [V] | Sí | Apache-2.0 [V] | No mejora a GLM-OCR en material viejo |
| dots.ocr | 19,82 / 5,54 [V] | — | — | Sí | — | No |
| DeepSeek-OCR2 | 22,45 / 6,20 [V] | — | METATR: CER > 100 % en manuscrito [V] | Sí | — | Descartado |
| olmOCR 2 (7B) | — | — | Old Scans 47,7 [V]; ≥12 GB [V] | Sí | Apache-2.0 [V] | No: descarta encabezados y pies |
| Qwen3-VL-8B | — | — | METATR, impreso: CER 31,6 % [V] (otro benchmark, no comparable con Qwen 3.6) | Sí, a 8 bits | Apache-2.0 [sin verificar] | Posible segundo VLM si Chandra no convence |
| Churro 3B | — | — | Su propio benchmark histórico: 82,3 impreso / 70,1 manuscrito, por encima de Gemini 2.5 Pro [V]; sin mecanografía del siglo XX | Sí | Sin indicar [V] | Pista, no prioridad |
| Tesseract / EasyOCR | 20,92 / 11,86 y 25,41 / 20,70 [V] | ID 35,4 / 33,5 [V] | — | Sí | Apache | Descartados como testigos |
| Gemini 3 Pro / 3.8 Flash (de pago) | — | — | METATR: el mejor, 17,6 % impreso [V]; precios en [aistudio](https://aistudio.google.com/docs/pricing) [V] | API | De pago | Techo para las páginas enrutadas, transcribiendo desde la imagen |
| Mistral OCR | — | — | Old Scans 29,3; METATR 56,1 % [V] | API | De pago | Descartado como techo |

**Conclusión de la tabla.** Ningún modelo abierto que quepa en la GPU supera con claridad a GLM-OCR en este tipo de material, salvo Qwen 3.6, que no cabe y es lento. El valor de un segundo modelo está en que **falle distinto**, no en que acierte más. DocTR destaca en identificadores, que es justo donde GLM-OCR es peor. Eso lo hace el testigo más barato para la clase de error más dañina (201-132139 → 201-152150).

---

## 5. Diseño propuesto: marcado de duda y control de calidad con voluntarios

### 5.1 Lo que sale de la máquina, por página (JSON)

- `regiones[]`: tipo (cuerpo, encabezado, pie, sello, manuscrito, figura, tabla, censura), caja en coordenadas de página, texto, origen (página entera / región / segundo lector).
- Marcadores en línea, tomados de TEI y Transkribus ([unclear](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-unclear.html), [gap](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-gap.html) [V], [Transkribus tags](https://help.transkribus.org/textual-tags) [V]):
  - `[CENSURADO]`, que equivale a `gap reason=redacted`;
  - `[?lectura|alternativa]`, que equivale a `unclear`, con una lectura sugerida como atributo;
  - `[NO LEÍDO: encabezado|manuscrito|figura]`.
- `entidades[]`: texto, tipo, caja (la de su región), señales (fuera del léxico, formato inválido, desacuerdo con el segundo lector o con otra copia, logprob mínima de la ventana) y estado.
- `estado_pagina`: aceptable / dudosa / a humano / a LLM, según las guardas de la acción 1 y el número de entidades marcadas.

La caja de región basta para rastrear un dato hasta su lugar en la página. GLM-OCR no da cajas de palabra y los mantenedores dicen que no está en su plan ([#151](https://github.com/zai-org/GLM-OCR/issues/151)) [V].

### 5.2 Lo que hacen los voluntarios

1. **Verificar entidades, no transcribir páginas.** El voluntario ve el recorte de imagen junto a la lectura y elige "correcto", "corregir" o "ilegible". "Ilegible" es una respuesta válida, no un fracaso. En Transcribe Bentham revisar costó 141 s por transcript, frente a mucho más por transcribir ([Causer et al.](https://melissaterras.org/wp-content/uploads/2018/08/fqx064.pdf)) [V].
2. **Prioridad:** identificadores y criptónimos, luego personas, luego cifras y fechas, luego lugares y organizaciones. Es el orden del error en [2610.33004](https://arxiv.org/abs/2610.33004) [V].
3. **Errores plantados** en el 5-10 % de los ítems, para medir cuántos detecta cada revisor ([FromThePage, blog 2012](https://content.fromthepage.com/quality-control-for-crowdsourced-transcription/)) [V, pero como pista: es un blog].
4. **Doble revisión independiente** solo para IDs, criptónimos y cifras, con un árbitro si hay discrepancia. En Old Weather, tres llaves resultaron indistinguibles de diez [V, blog].
5. **Anclaje.** Ninguna fuente mide si el voluntario acepta un OCR verosímil pero equivocado. El piloto debe comparar "OCR visible" frente a "OCR oculto" en la mitad de los ítems. En Zooniverse, ver lo anterior mejoró la calidad, aunque por poco y con n=19 ([JDMDH](https://jdmdh.episciences.org/5759/pdf)) [V].

### 5.3 Niveles de publicación

| Nivel | Qué significa | Cómo se puede citar |
|---|---|---|
| N0 | Solo máquina | Consultable y buscable con tolerancia a errores (como hace la comunidad JFK: [Black Vault](https://www.theblackvault.com/documentarchive/the-black-vaults-2025-jfk-files-search-tool/) [V]). No se cita como texto literal |
| N1 | Lote aceptado por muestreo | Tasa de error por entidad con intervalo de confianza, por estrato |
| N2 | Página con todas sus entidades de riesgo verificadas por un voluntario | — |
| N3 | Entidad con doble verificación o revisada por un experto | — |

Un documento solo es "verificado" si todas sus páginas están en N2 o más y no tiene entidades en disputa. Ninguna fuente respalda umbrales concretos para estos niveles. Hay que fijarlos con la tasa de error medida, simulando con las 152 páginas cuántas entidades erróneas acaban en N1 o más.

### 5.4 Muestreo por lote

Una plantilla real (ANSI/ASQ Z1.4, AQL 1 %): para lotes de 1.201 a 3.200 páginas se revisan 125, se acepta el lote con 3 fallos o menos y se rechaza con 4 o más. Un rechazo obliga a revisar el lote entero ([DOE/PMA](https://www.energy.gov/documents/seb-portsiss-doclib-image-quality-statistical-sampling-plan)) [V].

NARA exige revisar como mínimo 10 archivos o el 10 % del lote, y corregir si falla el 1 % ([guía 2023](https://Archives.gov/files/records-mgmt/policy/digitization-quality-mgmt-guide.pdf)) [V]. Ambas reglas son para calidad de imagen y metadatos, no para exactitud del texto. Hay que adaptar la definición: aquí la unidad no conforme es una página con al menos una entidad errónea.

Un cálculo propio de orientación: con cero fallos en una muestra, n=59 acota la tasa de error por debajo del 5 % al 95 % de confianza. Con nuestras 22 páginas, el límite superior es de ~13 %. El patrón de oro sirve para comparar configuraciones, no para certificar la tasa de error de un lote.

---

## 6. Recursos reutilizables

**Textos y patrones de oro gratis:**
- **FRUS en TEI XML**, dominio público/CC0, unos 14 GB; conviene un checkout parcial de los volúmenes de América Latina de 1955 a 1986 ([HistoryAtState/frus](https://github.com/HistoryAtState/frus)) [V]. FRUS tiene secciones sobre Colombia, por ejemplo en los volúmenes E-10 y E-11 [sin verificar].
- **Listas de criptónimos y abreviaturas de FRUS por volumen** ([ejemplo 1952-54 Guatemala](https://history.state.gov/historicaldocuments/frus1952-54Guat/terms)) [V]. La lista verificada está fuera de nuestro rango de fechas: hay que juntar las de los volúmenes 1955-1986.
- **Colección JFK de NARA.** Tiene hojas que mapean número de registro a archivo, una dirección para descarga masiva (bulkdownload@nara.gov) y documentos publicados en varias tandas con censura distinta ([release 2023](https://www.archives.gov/research/jfk/release-2023?page=5)) [V]. **Varios de nuestros 23 documentos llevan números de registro JFK.** Ya existe un método y código para emparejar versiones: [diff-jfk](https://github.com/ivanov/diff-jfk) [V] y [el post del autor](https://pirsquared.org/blog/diff-jfk.html) [V]. El autor advierte de reescaneos, rotaciones y páginas insertadas.
- **API del Catálogo de NARA**, con texto OCR y el conjunto completo en AWS Open Data ([API](https://www.archives.gov/research/catalog/help/api)) [V]. La calidad de ese OCR no está documentada: sirve como testigo débil.
- **Dataset Berrutti**: 175 imágenes con transcripciones, sin licencia declarada ([GitHub](https://github.com/camilomarino/ocr_berrutti_dataset)) [V]. Sirve como banco externo, pero hay que pedir permiso para redistribuirlo.

**Léxicos (por verificar):**
- La base de criptónimos de la Mary Ferrell Foundation ([cryptdb](https://maryferrell.org/php/cryptdb.php?id=PBRUMEN)) [sin verificar] y el "lexicon" de NARA RG 263 [sin verificar]. Hay que abrirlos y revisar su licencia antes de contar con ellos.

**Datos para entrenar marcadores de duda (para la acción 13):**
- KIE-HVQA ([arXiv 2506.20168](https://arxiv.org/abs/2506.20168)): la página del resumen dice 22 % de mejora absoluta sobre GPT-4o [V]. El 28 % que aparece en otras versiones no está verificado. Dataset en [HF](https://huggingface.co/datasets/bytedance-research/KIE-HVQA) [sin verificar].
- Blur-OCR (ICLR 2026, F1 de etiquetas de incertidumbre 0,685 [V], [póster](https://iclr.cc/virtual/2026/poster/10006400)), con [código](https://github.com/NikoGuan/Uncertainty_OCR) y [datos](https://huggingface.co/datasets/ShuhaoGuan/Blur-OCR) [sin verificar].
- Escriba-OCR ([arXiv 2611.29874](https://arxiv.org/html/2611.29874)) [V]: enseñó marcadores de ilegible con 647 páginas, con 77 % de recall y 68 % de precisión. Advierte de pesos que se cargan mal en silencio y recomienda una prueba de ida y vuelta por vLLM.
- Afinado de GLM-OCR con LoRA en lakota ([arXiv 2610.25440](https://arxiv.org/html/2610.25440)) [V]: el CER bajó de 17,09 a 4,39 en recortes de línea y de 20,06 a 11,97 en página completa. La cifra "9 páginas = 98,9 %" es de su post-corrección multimodal, no del afinado directo.

**Proyectos con los que conviene hablar:**
- Los autores de Berrutti (Gardella, Mariño y otros): material gemelo y métrica por entidad.
- National Security Archive y la Comisión de la Verdad. La Comisión publicó en 2022 más de 15.000 documentos desclasificados de EE. UU. sobre Colombia ([Radio Nacional](https://radionacional.co/actualidad/paz/comision-de-la-verdad-hace-publicos-archivos-desclasificados-de-eeuu)) [V]. Es posible que se solapen con nuestro corpus.
- Mary Ferrell Foundation: criptónimos y comparación por número de registro [sin verificar].
- El autor de diff-jfk.

---

## 7. Lo que se descarta y por qué

- **Pedir `[ilegible]` en el prompt** para que el modelo marque la duda: los VLM inventan igual [V]. Además, GLM-OCR solo admite tres prompts.
- **Un corrector LLM que sustituya el texto**: degrada texto bueno (HIPE-OCRepair [V], [2608.24976](https://arxiv.org/abs/2608.24976) [V], [2605.27750](https://arxiv.org/abs/2605.27750) [V]). Se mantiene "proponer, no sustituir". Se descarta el argumento de que hacen falta 70B o más (Gemma-2-9B mejora un 28 % en inglés [V]). La salvaguarda de longitud 0,35-2,8× es del equipo Zakaria-ENSIAS, no del ganador [V].
- **Tesseract o EasyOCR como testigos**: su error es tan alto que el desacuerdo inundaría la cola [V].
- **Qwen 3.6 35B como lector rutinario**: no cabe en la GPU y tarda 53,9 s por página [V]. Su 85,4 % de entidades exactas es sin razonamiento; su mediana de 1,72 % es con razonamiento. No hay que mezclar las dos cifras, ni mezclar Qwen 3.6 con Qwen3-VL-8B.
- **Cambiar de motor principal**: ningún modelo abierto que quepa en la GPU lo supera con claridad en material viejo (§4). DeepSeek-OCR, LightOnOCR, dots.ocr y PaddleOCR-VL rinden peor en escaneos antiguos [V].
- **El SDK por regiones como sustituto de la página entera**: descarta encabezados por diseño y los mantenedores documentan pérdidas de regiones y reescritura de cifras y fechas (#209 y #210 [V]; #241, #268, #269, #270 vistos por los verificadores).
- **Binarizar o quitar ruido por defecto**: en el único estudio medido con un VLM moderno empeoraron el CER, y solo la nitidez ayudó (manuscrito árabe, [2608.22366](https://arxiv.org/html/2608.22366)) [V]. Esto lo está midiendo el experimento propio.
- **La consistencia entre corridas o aumentos de imagen como única señal de duda**: los errores sistemáticos se repiten [V].
- **Votación ROVER para reescribir el texto**: rinde muy mal en tareas abiertas con VLM [V]. El desacuerdo debe usarse solo para marcar.
- **Entrenar solo con páginas sintéticas**: en Qwen2.5-VL de 3B y 7B la exactitud cayó de 84-87 % en sintético a 24-43 % en real ([2507.06761](https://arxiv.org/html/2507.06761v1)) [V].
- **Mistral OCR como techo de calidad**: rinde mal en material viejo [V].
- **Cifras que no deben volver a citarse**:
  - "70-80 % como umbral crítico de OCR" atribuido a van Strien: la cifra es de otro estudio que ellos citan [no respaldada por la fuente].
  - "5 min por página" y "32.000 páginas" atribuidos a la Biblioteca del Congreso: no están en la URL citada; es una anécdota de otro post [no respaldada].
  - Métodos del Declassification Engine e History Lab: sin fuente abierta [no respaldada].
  - F1 0,685 atribuido a arXiv 2511.19806: es de Blur-OCR.
  - "37,6 en old scans" de GLM-OCR: blog sin fuente primaria.
  - Resúmenes de Docsumo: inaccesibles.

---

## 8. Lo que no se pudo responder

1. Si los logprobs de GLM-OCR predicen las sustituciones de entidades. No hay ningún estudio; lo está midiendo el experimento propio.
2. Si los errores de dos lectores son independientes en fotocopias degradadas. Consensus Entropy se midió en OCRBench y PDF modernos ([2504.11101](https://arxiv.org/abs/2504.11101)) [V]. Double Triangle declara irreducible el caso de imagen ambigua [V]. Solo nuestro banco lo dirá: hay que contar los errores compartidos.
3. Cómo detectar las marcas 25X1 en fotocopias. No hay ninguna evidencia.
4. Si el modo por regiones mejora o empeora en fotocopias, y si PP-DocLayoutV3 reconoce los encabezados de cable.
5. Si nuestro servidor vLLM usa MTP o decodificación especulativa, y cómo afecta eso a los bucles y a la fidelidad.
6. Qué fracción de nuestras páginas tiene otra copia pública, y si es un escaneo distinto o el mismo.
7. Cuánto anclaje sufren los voluntarios ante un OCR verosímil pero equivocado.
8. Cuántas páginas corregidas hacen falta para que un LoRA ayude en mecanografía degradada sin aprender a sustituir hacia nombres ya vistos (memorización).
9. Toda la evidencia "parecida" es un solo corpus en español, de microfilm bitonal y sin intervalos. Las fechas de esos preprints difieren entre ángulos porque hay varias versiones de arXiv. Aquí se citan por identificador.
10. El formato estándar de los cables de la CIA y del Departamento de Estado entre 1955 y 1986 (sus campos fijos), para construir las regex. No se encontró una fuente de la época.

---

## 9. Fuentes

Estado: V = verificada (con o sin matiz); SV = sin verificar (inaccesible o sin verificación independiente); NR = no respaldada por la fuente citada (no se usa como dato).

| Fuente | URL | Estado |
|---|---|---|
| Gardella et al., When Low CER is Not Enough (Berrutti) | https://arxiv.org/html/2607.24077v3 | V |
| Entity-Aware Evaluation of OCR (Berrutti) | https://arxiv.org/abs/2610.33004 | V |
| Dataset Berrutti | https://github.com/camilomarino/ocr_berrutti_dataset | V |
| Informe técnico GLM-OCR | https://arxiv.org/html/2603.10910v2 | V |
| Repositorio GLM-OCR | https://github.com/zai-org/GLM-OCR | V |
| config.yaml del SDK | https://github.com/zai-org/GLM-OCR/blob/main/glmocr/config.yaml | V |
| Model card GLM-OCR | https://huggingface.co/zai-org/GLM-OCR | V |
| Issue #240 (repetition_penalty) | https://github.com/zai-org/GLM-OCR/issues/240 | V (una anécdota) |
| Issue #151 (cajas de palabra) | https://github.com/zai-org/GLM-OCR/issues/151 | V |
| Issues #209 / #210 (layout pierde regiones) | https://github.com/zai-org/GLM-OCR/issues/209 | V |
| Issues #241, #268, #269, #270, #228 | https://github.com/zai-org/GLM-OCR/issues | V (vistos por verificadores con gh) |
| Issue #106 (caché de codificador en vLLM) | https://github.com/zai-org/GLM-OCR/issues/106 | V |
| Issue #220 (bucle en Ollama) | https://github.com/zai-org/GLM-OCR/issues/220 | V |
| Issue #123 (LoRA en tablas) | https://github.com/zai-org/GLM-OCR/issues/123 | V (causa no establecida) |
| README de afinado | https://github.com/zai-org/GLM-OCR/blob/main/examples/finetune/README.md | SV (cifras de VRAM) |
| PP-DocLayoutV3 | https://huggingface.co/PaddlePaddle/PP-DocLayoutV3 | SV |
| PaddleOCR (VL 1.8) | https://github.com/PaddlePaddle/PaddleOCR | V (autoinformado) |
| Chandra-OCR 2 | https://huggingface.co/datalab-to/chandra-ocr-2 | V (autoinformado) |
| olmOCR / olmOCR-bench | https://github.com/allenai/olmocr | V |
| METATR | https://arxiv.org/html/2605.26712v1 | V |
| TrOCR frente a VLM, siglo XVIII | https://arxiv.org/abs/2602.14524 | V |
| Precios de Gemini | https://aistudio.google.com/docs/pricing | V |
| Mistral OCR 3 | https://docs.mistral.ai/models/ocr-3-25-12 | V parcial (2 USD/1.000 páginas) |
| Qwen3-VL issue #1611 (bucles) | https://github.com/QwenLM/Qwen3-VL/issues/1611 | V |
| Docsumo, blog | https://www.docsumo.com/blog/best-ocr-models | SV, descartada |
| HIPE-OCRepair 2026 | https://arxiv.org/html/2607.08143 | V |
| Comparación de 13 pipelines | https://arxiv.org/abs/2608.24976 | V |
| Griego antiguo / árabe con VLM | https://arxiv.org/abs/2605.27750 | V |
| Ruso del siglo XVIII, post-corrección | https://arxiv.org/abs/2510.06743 | V (solo el resumen) |
| Kanerva et al., post-corrección | https://arxiv.org/abs/2502.01205 | V |
| Greif et al., corrección multimodal | https://arxiv.org/abs/2504.00414 | V |
| KIE-HVQA | https://arxiv.org/abs/2506.20168 | V (22 %); 28 % SV |
| Blur-OCR (ICLR 2026) | https://iclr.cc/virtual/2026/poster/10006400 | V |
| Blur-OCR, resumen secundario | https://en.papernotes.org/ICLR2026/multimodal_vlm/teaching_vlms_to_admit_uncertainty_in_ocr_from_lossy_visual_inputs/ | V (fuente secundaria) |
| Consensus Entropy | https://arxiv.org/html/2504.11101v3 | V (material moderno) |
| Sondas latentes / calibración de VLM | https://arxiv.org/html/2511.19806 | V (sin la cifra 0,685) |
| Entropía por ventanas de logprobs | https://arxiv.org/html/2505.00746v2 | V (12 páginas) |
| ConfBERT | https://arxiv.org/pdf/2409.04117 | V |
| Amazon, Do VLMs read or rewrite? | https://cdn.amazon.science/22/c4/5f90abc14ef6b4518ad3e1025112/scipub-approval152129-46367935-do-vlms-read-or-rewrite.pdf | V (texto sintético; versión distinta de arXiv 2607.21617) |
| Preprocesado frente a VLM, árabe | https://arxiv.org/html/2608.22366 | V |
| Ensamble de Tesseract, maltés | https://arxiv.org/abs/2607.00250 | V (conjunto dev) |
| Informe técnico con detector de bucles | https://arxiv.org/pdf/2611.26358 | V (corpus propio) |
| Ströbel et al., HTR sin referencia | https://aclanthology.org/2022.lrec-1.467 | V |
| Springmann et al., calidad sin referencia | https://arxiv.org/pdf/1606.05157 | V |
| DAISY, fidelidad de VLM | https://daisy.org/activities/projects/ai-special-interest-group/can-a-vision-llm-faithfully-transcribe-two-million-words/ | V |
| Double Triangle Annotation | https://arxiv.org/pdf/2605.25781 | V |
| Detección de censuras (FOIA neerlandés) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12662892/ | V |
| TEI gap / unclear | https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-gap.html | V (gap); unclear SV |
| Transkribus, etiquetas | https://help.transkribus.org/textual-tags | V |
| Transkribus, modelo Typewriter | https://www.transkribus.org/en/model/typewritten-english-german-dutch-finnish | V (1,2 % de CER en validación) |
| ALTO 4 XSD | https://www.loc.gov/standards/alto/v4/alto-4-4.xsd | SV |
| SignaTR6K | https://arxiv.org/abs/2307.07887 | V |
| Churro | https://arxiv.org/html/2509.19768v1 | V |
| GutenOCR (olvido) | https://arxiv.org/html/2601.14490 | V |
| Manchú, transferencia sintético→real | https://arxiv.org/html/2507.06761v1 | V |
| Escriba-OCR | https://arxiv.org/html/2611.29874 | V |
| GLM-OCR LoRA, lakota | https://arxiv.org/html/2610.25440 | V |
| PAR (ACL 2026), recitar en vez de leer | https://aclanthology.org/2026.acl-long.1065.pdf | SV |
| FRUS TEI | https://github.com/HistoryAtState/frus | V |
| FRUS, términos (Guatemala) | https://history.state.gov/historicaldocuments/frus1952-54Guat/terms | V |
| Mary Ferrell cryptdb | https://maryferrell.org/php/cryptdb.php?id=PBRUMEN | SV |
| Black Vault, buscador JFK | https://www.theblackvault.com/documentarchive/the-black-vaults-2025-jfk-files-search-tool/ | V (una cita era falsa; se usan las otras) |
| diff-jfk | https://github.com/ivanov/diff-jfk | V |
| Post de diff-jfk | https://pirsquared.org/blog/diff-jfk.html | V |
| NARA, JFK release 2023 | https://www.archives.gov/research/jfk/release-2023?page=5 | V |
| NARA/PIDB, estado de la colección JFK 2026 | https://transforming-classification.blogs.archives.gov/2026/05/18/current-status-of-the-jfk-records-collection/ | V |
| API del Catálogo de NARA | https://www.archives.gov/research/catalog/help/api | V |
| Tarifas de NARA | https://www.archives.gov/research/order/fees | V (de 2018) |
| History Lab, colecciones | https://lab.history.columbia.edu/content/collections | SV |
| History Lab, documentación / Declassification Engine | https://brown.columbia.edu/portfolio/the-declassification-engine | NR |
| NSArchive, documento Colombia | https://nsarchive.gwu.edu/document/22939-10-colombia-security-version-2 | SV |
| Comisión de la Verdad, 15.000 documentos | https://radionacional.co/actualidad/paz/comision-de-la-verdad-hace-publicos-archivos-desclasificados-de-eeuu | V |
| Plan de muestreo Z1.4 (DOE/PMA) | https://www.energy.gov/documents/seb-portsiss-doclib-image-quality-statistical-sampling-plan | V |
| Guía de calidad de digitalización de NARA 2023 | https://Archives.gov/files/records-mgmt/policy/digitization-quality-mgmt-guide.pdf | V |
| Holley, calidad de OCR | https://dlib.org/dlib/march09/holley/03holley.html | V |
| Tanner, Muñoz y Ros (British Library) | https://dlib.org/dlib/july09/munoz/07munoz.html | V |
| van Strien et al. (umbral 70-80 %) | https://www.scitepress.org/Papers/2020/91690/91690.pdf | NR (el umbral es de otro estudio) |
| Transcribe Bentham | https://melissaterras.org/wp-content/uploads/2018/08/fqx064.pdf | V |
| Zooniverse, Anti-Slavery Manuscripts | https://jdmdh.episciences.org/5759/pdf | V |
| FromThePage, control de calidad (blog) | https://content.fromthepage.com/quality-control-for-crowdsourced-transcription/ | V (blog de 2012) |
| Biblioteca del Congreso, voluntarios y OCR | https://blogs.loc.gov/thesignal/2025/05/volunteers-ocr/ | NR salvo la herramienta de OCR en Concordia |
