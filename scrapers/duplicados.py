"""Agrupa los PDF idénticos (mismo sha256) y elige uno canónico por grupo. No mueve ni borra nada.

    python3 scrapers/duplicados.py --manifest ../hf-subida/manifest.csv --salida data/inventory/duplicados.csv

El OCR corre solo sobre los canónicos (doc_id == canonico); las copias apuntan al mismo resultado.
Solo ve copias byte a byte: dos escaneos, o dos liberaciones con censuras distintas, quedan separados a propósito.
"""
import argparse, csv
from collections import defaultdict

ORDEN = {"nsarchive": 0, "cia": 1, "cev": 2}   # preferimos la fuente con mejor ficha


def agrupar(filas):
    g = defaultdict(list)
    for f in filas:
        g[f["sha256"]].append(f)
    for sha, v in g.items():
        v.sort(key=lambda f: (ORDEN.get(f["doc_id"].split("-", 1)[0], 9), f["doc_id"]))
        for f in v:
            yield {"doc_id": f["doc_id"], "canonico": v[0]["doc_id"], "copias": len(v), "sha256": sha, "ruta": f["ruta"]}


_p = {f["doc_id"]: f for f in agrupar([{"doc_id": d, "sha256": s, "ruta": ""} for d, s in
                                      (("cev-1", "a"), ("nsarchive-9", "a"), ("cia-1", "b"))])}
assert _p["cev-1"]["canonico"] == "nsarchive-9" and _p["cia-1"]["canonico"] == "cia-1" and _p["cev-1"]["copias"] == 2

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True); ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    out = sorted(agrupar(csv.DictReader(open(a.manifest, newline=""))), key=lambda f: f["doc_id"])
    with open(a.salida, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]), lineterminator="\n"); w.writeheader(); w.writerows(out)
    print(f"{len(out)} archivos, {sum(f['doc_id'] == f['canonico'] for f in out)} contenidos distintos")
