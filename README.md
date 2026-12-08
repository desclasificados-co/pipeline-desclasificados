# Desclasificados CO — Pipeline de Ingesta, OCR y Estructuración

Proyecto abierto y colaborativo para recopilar, digitalizar (OCR), estructurar e indexar los archivos desclasificados de EE. UU. sobre Colombia para consulta pública.

## Objetivo del Piloto (Sprint 0)

Procesar un lote cerrado de ~100 documentos (ej. carpeta de cables de la Embajada/DIA sobre falsos positivos 1986–2013 o dosier de glifosato 1982–1984) hasta lograr:
1. Descarga automatizada con inventario de URLs oficiales.
2. Extracción de texto (OCR) reproducible.
3. Fichas estructuradas en JSON + resumen en español con trazabilidad al PDF original.
4. Revisión humana y publicación en una web de búsqueda básica.

## Fuentes oficiales

- **Archivo de la Comisión de la Verdad** (colección desclasificados EE. UU.): https://archivo.comisiondelaverdad.co
- **National Security Archive – Colombia Documentation Project**: https://nsarchive.gwu.edu
- **CIA FOIA Electronic Reading Room**: https://www.cia.gov/readingroom

## Reglas del repositorio

- **No subir PDFs pesados a GitHub.** Los documentos binarios se alojarán en almacenamiento externo (Hugging Face Datasets / Cloudflare R2). Aquí solo va código, prompts, esquemas y metadatos livianos (JSON/CSV).
- **Cero secretos en el código.** Nunca subir API keys ni credenciales; usar `.env` local.
- **Trazabilidad obligatoria.** Todo registro procesado debe conservar su `source_url` oficial y estado de verificación (`ai_draft` vs. `human_verified`).

## Estructura propuesta

```text
pipeline-desclasificados/
├── scrapers/        # Scripts de descarga e inventario por fuente
├── ocr/             # Pipelines de PDF -> texto limpio
├── prompts/         # Prompts versionados para extracción estructurada
├── schemas/         # Esquemas JSON de validación (Pydantic / JSON Schema)
├── data/
│   ├── inventory/   # CSVs con URLs oficiales y metadatos base
│   └── processed/   # JSONs livianos generados (sin PDFs)
└── docs/            # Guías de contribución y verificación humana
