"""Genera data/inventory/piloto_v1.csv a partir del inventario crudo del NSArchive.

Lote piloto v1: "Guerra Fría y años 70" (1963–1978), tres publicaciones del
National Security Archive:
  - Spy vs. Spy: Scenes from the Cold War in Colombia, 1963-72 (2025)
  - Jimmy Carter's Colombia Blacklist Revealed (2024)
  - "Naming Names at the Highest Level" (2026)

Uso:
    python3 scrapers/build_piloto.py \
        --raw data/inventory/nsarchive_colombia_raw.csv \
        --out data/inventory/piloto_v1.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import urllib.parse

POSTINGS = {
    "2025-09-03/spy-vs-spy": "spyvsspy",
    "2024-04-15/jimmy-carters-colombia-blacklist": "carterblacklist",
    "2026-11-10/naming-names": "namingnames",
}

# Submuestra para el benchmark de OCR (issue #3), elegida revisando los PDFs:
# capa de texto, resolución y estado visual de las páginas.
MUESTRA = {
    # limpios
    "nsarchive-19750129-namingnames-01": ("limpio", "Cable NARA con texto digital nativo; sirve de control y referencia exacta"),
    "nsarchive-19750926-namingnames-15": ("limpio", "Memo de la Casa Blanca mecanografiado, escaneo nítido a 300 dpi"),
    "nsarchive-19770620-namingnames-45": ("limpio", "Memo del Depto. de Estado mecanografiado con sellos, buen escaneo"),
    "nsarchive-19770427-carterblacklist-04": ("limpio", "Memo Top Secret de 1 página, nítido, sin capa de texto"),
    "nsarchive-19770514-carterblacklist-09": ("limpio", "Memo a la Casa Blanca mecanografiado, 2 páginas, legible"),
    # difíciles
    "nsarchive-19630327-spyvsspy-02": ("dificil", "Memo CIA de 1963, 45 págs., fotocopia antigua; ya tiene ficha en data/processed"),
    "nsarchive-19680524-spyvsspy-11": ("dificil", "Cable CIA con manuscritos, sellos y firmas sobre el texto"),
    "nsarchive-19770420-carterblacklist-03": ("dificil", "Memo CIA de 25 págs. con remitente tachado [Deleted] y recuadros de censura"),
    "nsarchive-19770624-carterblacklist-23": ("dificil", "Escaneo amarillento y desvaído a 100 dpi"),
    "nsarchive-19770726-carterblacklist-33": ("dificil", "Carta con anotaciones manuscritas extensas sobre el texto"),
}

AGENCIAS = [
    (r"^FBI\b", "FBI"),
    (r"^DEA\b", "DEA"),
    (r"\bCIA\b|Central Intelligence|Western Hemisphere Division", "CIA"),
    (r"Embassy Bogot|Embassy Colombia", "U.S. Embassy Bogotá"),
    (r"Embassy Caracas", "U.S. Embassy Caracas"),
    (r"U\.S\. Embassy cable", "U.S. Embassy (sin ciudad)"),
    (r"White House|the President|President Carter|President Gerald Ford|National Security Council|Brzezinski|Office of Drug Abuse Policy", "White House / NSC"),
    (r"State Department|Department of State|Secretary of State|Senior Adviser", "U.S. Department of State"),
    (r"\bArmy\b", "U.S. Army"),
]

CLASIFICACIONES = [
    "Top Secret",
    "Secret",
    "Confidential",
    "Limited Official Use",
    "Unclassified",
    "classification unknown",
]


def agencia(titulo: str) -> str:
    """Emisor = la primera entidad mencionada antes del título entre comillas."""
    head = titulo.split("“")[0]
    hits = [(m.start(), name) for pat, name in AGENCIAS if (m := re.search(pat, head))]
    return min(hits)[1] if hits else ""


def clasificacion(titulo: str) -> str:
    for c in CLASIFICACIONES:
        if re.search(r"\b" + re.escape(c) + r"\b", titulo, re.I):
            return c.upper() if c != "classification unknown" else "DESCONOCIDA"
    return ""


def paginas(titulo: str) -> str:
    m = re.search(r"(\d+)\s*pp?\.", titulo)
    return m.group(1) if m else ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out_rows = []
    with open(args.raw, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            slug = next((s for k, s in POSTINGS.items() if k in r["posting_url"]), None)
            if not slug:
                continue
            pdf_name = urllib.parse.unquote(r["url_pdf_oficial"].rsplit("/", 1)[-1])
            num = re.match(r"(\d+)-", pdf_name).group(1).zfill(2)
            fecha = r["fecha_doc"]
            doc_id = f"nsarchive-{fecha.replace('-', '')}-{slug}-{num}"
            tipo, nota = MUESTRA.get(doc_id, ("", ""))
            out_rows.append(
                {
                    "doc_id": doc_id,
                    "coleccion": f"National Security Archive — {r['posting_title']}",
                    "fecha_doc": fecha,
                    "agencia": agencia(r["titulo_original"]),
                    "titulo_original": r["titulo_original"],
                    "url_pdf_oficial": r["url_pdf_oficial"],
                    "url_ficha": r["doc_page_url"],
                    "clasificacion_original": clasificacion(r["titulo_original"]),
                    "paginas": paginas(r["titulo_original"]),
                    "fuente_archivo": r["fuente"],
                    "muestra_ocr": tipo,
                    "nota_muestra": nota,
                }
            )

    out_rows.sort(key=lambda x: (x["fecha_doc"], x["doc_id"]))
    ids = [r["doc_id"] for r in out_rows]
    assert len(ids) == len(set(ids)), "doc_id duplicados"
    missing = set(MUESTRA) - set(ids)
    assert not missing, f"Muestra no encontrada en el inventario: {missing}"

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print(f"{len(out_rows)} documentos -> {args.out} ({sum(1 for r in out_rows if r['muestra_ocr'])} en muestra OCR)")


if __name__ == "__main__":
    main()
