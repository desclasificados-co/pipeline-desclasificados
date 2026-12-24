"""Arma la carpeta que se sube a Hugging Face, con rutas estables: <fuente>/<doc_id>.pdf.

    python3 scrapers/preparar_hf.py --pdfs ../pdfs --salida ../hf-subida

La carpeta de descarga está organizada por año, y el año puede corregirse: una ruta publicada
no puede depender de él. Acá cada PDF queda como enlace duro (no ocupa disco ni mueve el
original) y se escribe manifest.csv con doc_id, ruta, sha256, bytes y la URL oficial, que es
lo que un índice de embeddings necesita para apuntar siempre al archivo original.
Re-ejecutable: solo enlaza lo que falte.
"""
import argparse
import csv
import os
from collections import Counter
from pathlib import Path

INVENTARIO = Path(__file__).resolve().parent.parent / "data/inventory"
MAX_POR_CARPETA = 10_000  # recomendación de Hugging Face


def ruta_hf(doc_id: str) -> str:
    fuente = doc_id.split("-", 1)[0]
    # La Comisión de la Verdad tiene ~15 mil documentos: se reparten por las 2 últimas cifras del id.
    sub = f"{doc_id.rsplit('-', 1)[-1][-2:].zfill(2)}/" if fuente == "cev" else ""
    return f"{fuente}/{sub}{doc_id}.pdf"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    a = ap.parse_args()

    filas = {}  # doc_id -> fila; el manifest es append-only y manda el último "ok"
    for m in sorted(INVENTARIO.glob("*_manifest*.csv")):
        if m.name.startswith("piloto"):
            continue
        for f in csv.DictReader(l for l in m.open(newline="", errors="replace") if "\0" not in l):   # un corte de luz puede dejar una línea con nulos
            if f.get("estado") == "ok" and f.get("sha256"):
                filas[f["doc_id"]] = f

    # clasificar.py puede haberlo movido a la carpeta de otro año: se busca por nombre, no por la ruta del recibo
    en_disco = {p.name: p for p in a.pdfs.glob("*/*/*.pdf")}
    salida, faltan = [], 0
    for doc_id, f in sorted(filas.items()):
        origen = en_disco.get(Path(f["ruta"]).name)
        if not origen or origen.stat().st_size != int(f["bytes"]):  # borrado, o dañado después de bajarlo
            faltan += 1
            continue
        destino = a.salida / ruta_hf(doc_id)
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists():
            os.link(origen, destino)
        salida.append({"doc_id": doc_id, "ruta": ruta_hf(doc_id), "sha256": f["sha256"],
                       "bytes": f["bytes"], "url_pdf_oficial": f["url_pdf_oficial"]})

    por_carpeta = Counter(str(Path(s["ruta"]).parent) for s in salida)
    assert len({s["ruta"] for s in salida}) == len(salida), "rutas repetidas"
    assert max(por_carpeta.values(), default=0) <= MAX_POR_CARPETA, "una carpeta pasa de 10 mil archivos"
    with (a.salida / "manifest.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(salida[0]))
        w.writeheader()
        w.writerows(salida)
    gb = sum(int(s["bytes"]) for s in salida) / 2**30
    print(f"{len(salida)} PDF, {gb:.1f} GB, {len(por_carpeta)} carpetas; {faltan} del manifest no están en disco")


if __name__ == "__main__":
    main()
