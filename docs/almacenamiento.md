# Almacenamiento de PDFs crudos

Los PDFs **nunca** van a GitHub (`raw_pdfs/` está en `.gitignore`). En el repo solo se versionan el inventario (`data/inventory/piloto_v1.csv`) y el manifiesto con hashes (`data/inventory/piloto_v1_manifest.csv`), que permiten reconstruir y verificar la carpeta en cualquier máquina.

## Propuesta: Hugging Face Datasets (principal)

| | Hugging Face Datasets | Cloudflare R2 |
|---|---|---|
| Costo | Gratis para datasets públicos | Gratis hasta 10 GB; requiere tarjeta registrada |
| Acceso público | Sí, URL directa por archivo | Sí, vía dominio `r2.dev` o propio |
| Versionado | Sí (git + LFS, historial de commits) | No nativo |
| Cuenta para colaborar | Cuenta HF + membresía en la org | Claves de API compartidas |
| Descubrimiento | Indexado y buscable como dataset abierto | No |

**Recomendación:** Hugging Face como almacenamiento principal: es gratis sin tarjeta, versiona los cambios, da URLs públicas estables y encaja con un proyecto de datos abiertos. R2 queda como espejo opcional si algún día se necesita servir los PDFs desde la web con mucho tráfico.

Tamaño de referencia: el lote piloto v1 (112 PDFs, ~520 págs.) ocupa **~58 MB**.

## Estructura propuesta del dataset

Repositorio `desclasificados-co/pdfs-crudos` (tipo *dataset*, público):

```text
piloto_v1/
├── nsarchive-19630327-spyvsspy-02.pdf
├── ...
└── piloto_v1_manifest.csv   # copia del manifiesto con sha256
```

URL pública de cada archivo:
`https://huggingface.co/datasets/desclasificados-co/pdfs-crudos/resolve/main/piloto_v1/<doc_id>.pdf`

## Flujo de sincronización

Requiere `pip install -U huggingface_hub` y un token con permiso de escritura en la org (`hf auth login`; **nunca** subir el token al repo).

```bash
# 1. Descargar desde las fuentes oficiales (o reanudar) y verificar hashes
python3 scrapers/download_pdfs.py --inventory data/inventory/piloto_v1.csv

# 2. Subir la carpeta al dataset (solo sube lo que cambió)
hf upload desclasificados-co/pdfs-crudos raw_pdfs/ piloto_v1/ --repo-type dataset \
  --commit-message "piloto_v1: sincronizar PDFs"
hf upload desclasificados-co/pdfs-crudos data/inventory/piloto_v1_manifest.csv \
  piloto_v1/piloto_v1_manifest.csv --repo-type dataset

# 3. En otra máquina: bajar desde HF en vez de golpear las fuentes oficiales
hf download desclasificados-co/pdfs-crudos --repo-type dataset \
  --include "piloto_v1/*" --local-dir hf_mirror/
```

Tras bajar desde HF, cualquiera puede comprobar la integridad contra el manifiesto del repo (`sha256sum` de cada archivo vs. columna `sha256`).

## Pendiente (requiere decisión del equipo)

- Crear la organización `desclasificados-co` en Hugging Face y el dataset.
- Definir quién tiene token de escritura.
- Licencia y tarjeta del dataset: aclarar que los documentos son del Gobierno de EE. UU. (dominio público) obtenidos vía National Security Archive, citando siempre `source_url`.
