"""Descarga reproducible de los PDFs de un inventario (issue #2).

Lee un CSV de inventario (p. ej. data/inventory/piloto_v1.csv), descarga cada
`url_pdf_oficial` a `raw_pdfs/<doc_id>.pdf` (carpeta ignorada por git), calcula
SHA-256 y escribe un manifiesto liviano que SÍ se versiona.

- Idempotente: si el archivo ya existe y su hash coincide con el manifiesto, no se vuelve a bajar.
- Escritura atómica (.part -> rename) para no dejar PDFs a medias.
- Reintentos con espera exponencial y pausa entre peticiones.
- Valida que la respuesta sea un PDF (cabecera %PDF).
- Detecta duplicados por hash (mismo PDF bajo dos doc_id).
- Log en logs/download_pdfs.log.

Uso:
    python3 scrapers/download_pdfs.py --inventory data/inventory/piloto_v1.csv --sample
    python3 scrapers/download_pdfs.py --inventory data/inventory/piloto_v1.csv

Solo usa la biblioteca estándar de Python.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "desclasificados-co-pipeline/0.1 (+https://github.com/desclasificados-co/pipeline-desclasificados)"
MANIFEST_FIELDS = ["doc_id", "url_pdf_oficial", "archivo", "bytes", "sha256", "descargado_utc", "estado", "detalle"]
RETRYABLE_HTTP = {408, 425, 429, 500, 502, 503, 504}

log = logging.getLogger("download_pdfs")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


def save_manifest(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        w.writeheader()
        for doc_id in sorted(rows):
            w.writerow({k: rows[doc_id].get(k, "") for k in MANIFEST_FIELDS})
    os.replace(tmp, path)


def download(url: str, dest: Path, retries: int, timeout: int) -> None:
    """Descarga `url` a `dest` de forma atómica. Lanza excepción si falla tras los reintentos."""
    part = dest.with_suffix(dest.suffix + ".part")
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r, open(part, "wb") as f:
                head = r.read(5)
                if not head.startswith(b"%PDF"):
                    raise ValueError(f"la respuesta no es un PDF (empieza con {head!r}, content-type={r.headers.get('Content-Type')})")
                f.write(head)
                while chunk := r.read(1 << 16):
                    f.write(chunk)
            os.replace(part, dest)
            return
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code not in RETRYABLE_HTTP:
                break
        except ValueError as e:  # no es PDF: reintentar no sirve
            last_err = e
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last_err = e
        finally:
            part.unlink(missing_ok=True)
        wait = 2**attempt
        log.warning("intento %d/%d falló para %s: %s; reintento en %ds", attempt, retries, url, last_err, wait)
        time.sleep(wait)
    raise RuntimeError(str(last_err))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inventory", required=True, help="CSV con columnas doc_id y url_pdf_oficial")
    ap.add_argument("--out-dir", default="raw_pdfs")
    ap.add_argument("--manifest", help="por defecto: <inventario>_manifest.csv junto al inventario")
    ap.add_argument("--sample", action="store_true", help="solo filas con muestra_ocr no vacía")
    ap.add_argument("--limit", type=int, help="máximo de documentos a procesar")
    ap.add_argument("--delay", type=float, default=1.5, help="segundos de pausa entre descargas")
    ap.add_argument("--retries", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--log", default="logs/download_pdfs.log")
    args = ap.parse_args()

    Path(args.log).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(args.log, encoding="utf-8"), logging.StreamHandler(sys.stderr)],
    )

    inv_path = Path(args.inventory)
    manifest_path = Path(args.manifest) if args.manifest else inv_path.with_name(inv_path.stem + "_manifest.csv")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(inv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.sample:
        rows = [r for r in rows if r.get("muestra_ocr")]
    if args.limit:
        rows = rows[: args.limit]

    manifest = load_manifest(manifest_path)
    stats = {"ok": 0, "ya_existia": 0, "error": 0}
    log.info("procesando %d documentos de %s -> %s/", len(rows), inv_path, out_dir)

    for i, r in enumerate(rows, 1):
        doc_id, url = r["doc_id"], r["url_pdf_oficial"]
        dest = out_dir / f"{doc_id}.pdf"
        prev = manifest.get(doc_id, {})

        if dest.exists() and prev.get("sha256") and prev.get("url_pdf_oficial") == url and sha256_file(dest) == prev["sha256"]:
            stats["ya_existia"] += 1
            log.info("[%d/%d] %s ya descargado, hash verificado", i, len(rows), doc_id)
            continue

        try:
            download(url, dest, args.retries, args.timeout)
            digest = sha256_file(dest)
            if prev.get("sha256") and prev["sha256"] != digest:
                log.warning("%s: el PDF cambió en la fuente (sha256 %s -> %s)", doc_id, prev["sha256"][:12], digest[:12])
            manifest[doc_id] = {
                "doc_id": doc_id,
                "url_pdf_oficial": url,
                "archivo": dest.name,
                "bytes": dest.stat().st_size,
                "sha256": digest,
                "descargado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "estado": "ok",
                "detalle": "",
            }
            stats["ok"] += 1
            log.info("[%d/%d] %s ok (%d KB, sha256 %s…)", i, len(rows), doc_id, dest.stat().st_size // 1024, digest[:12])
        except Exception as e:  # noqa: BLE001
            stats["error"] += 1
            manifest[doc_id] = {**prev, "doc_id": doc_id, "url_pdf_oficial": url, "estado": "error", "detalle": str(e)[:300]}
            log.error("[%d/%d] %s ERROR: %s", i, len(rows), doc_id, e)
        save_manifest(manifest_path, manifest)  # guardar tras cada doc: se puede interrumpir y reanudar
        time.sleep(args.delay)

    # duplicados: el mismo PDF bajo distintos doc_id
    by_hash: dict[str, list[str]] = {}
    for m in manifest.values():
        if m.get("estado") == "ok" and m.get("sha256"):
            by_hash.setdefault(m["sha256"], []).append(m["doc_id"])
    for digest, ids in by_hash.items():
        if len(ids) > 1:
            log.warning("DUPLICADO sha256 %s…: %s", digest[:12], ", ".join(sorted(ids)))

    log.info("fin: %d descargados, %d ya existían, %d errores. Manifiesto: %s", stats["ok"], stats["ya_existia"], stats["error"], manifest_path)
    return 1 if stats["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
