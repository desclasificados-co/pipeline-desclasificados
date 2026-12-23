"""Baja los PDF de la CIA desde el espejo de Internet Archive (colección ciareadingroom).

    python3 scrapers/descargar_cia_ia.py --inventario data/inventory/cia_raw.csv --salida ../pdfs [--minutos 600] [--parte 2/4]

El espejo guarda el PDF original de cia.gov (comprobado: 40 de 40 con sha256 idéntico), y se deja bajar
sin navegador. Mismo destino y mismo recibo que descargar_cia.js; reanudable. Cada descarga se valida contra
el sha1 que publica Internet Archive. url_pdf_oficial sigue siendo la de cia.gov: el espejo es solo el transporte.
Lo que no esté en el espejo se deja para descargar_cia.js.
"""
import argparse, csv, hashlib, json, os, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--inventario", required=True); ap.add_argument("--salida", required=True)
ap.add_argument("--minutos", type=float, default=600); ap.add_argument("--pausa", type=float, default=1.0)
ap.add_argument("--parte", default="1/1", help="i/n: solo la parte i de n (mismo reparto que pw/descargar.js)")
a = ap.parse_args()
salida = pathlib.Path(a.salida)
manifest = pathlib.Path(re.sub(r"(_raw)?\.csv$", "", a.inventario) + "_manifest.csv")
COLS = ["doc_id", "ruta", "sha256", "bytes", "estado", "url_pdf_oficial"]


def pedir(url):
    for intento in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; archive-fetch)"}), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): sys.exit(f"Internet Archive respondió {e.code}: paro, no se insiste")
            if e.code == 404: return None
        except OSError: pass
        time.sleep(10 * (intento + 1))
    return None


def destino(d):
    anio = d["fecha_doc"][:4] if re.match(r"\d{4}", d["fecha_doc"]) else "sin-fecha"
    return salida / anio / "cia" / (re.sub(r"[^\w.-]+", "_", d["doc_id"]) + ".pdf")


def ident(doc_id):
    x = doc_id[4:]
    return "cia-readingroom-document-" + (x.zfill(10) if x.isdigit() else "cia-" + x)


assert ident("cia-rdp82-00457r002600210010-3") == "cia-readingroom-document-cia-rdp82-00457r002600210010-3"
assert ident("cia-05497941") == "cia-readingroom-document-0005497941"

docs = [d for d in csv.DictReader(open(a.inventario)) if d["doc_id"]]
# un doc ya bajado puede estar en otra carpeta de año si su fecha se llenó después: se busca por nombre
ya = {p.stem for p in salida.glob("*/cia/*.pdf")}
pi, pn = (int(x) for x in a.parte.split("/"))
docs = [d for d in docs if int(hashlib.md5(d["doc_id"].encode()).hexdigest()[:8], 16) % pn + 1 == pi]
pend = [d for d in docs if re.sub(r"[^\w.-]+", "_", d["doc_id"]) not in ya]
print(f"inventario {len(docs)}, ya bajados {len(docs) - len(pend)}, pendientes {len(pend)}", flush=True)
fin, ok, no = time.time() + a.minutos * 60, 0, 0
nuevo = not manifest.exists()
with open(manifest, "a", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    if nuevo: w.writeheader()
    for d in pend:
        if time.time() > fin: break
        meta = pedir("https://archive.org/metadata/" + ident(d["doc_id"])); time.sleep(a.pausa)
        f = [x for x in json.loads(meta or b"{}").get("files", []) if x["name"].lower().endswith(".pdf") and x.get("source") == "original"]
        if not f: no += 1; continue
        b = pedir(f"https://archive.org/download/{ident(d['doc_id'])}/{urllib.parse.quote(f[0]['name'])}"); time.sleep(a.pausa)
        if not b or b[:5] != b"%PDF-" or hashlib.sha1(b).hexdigest() != f[0].get("sha1"):
            no += 1; print("FALLO", d["doc_id"], flush=True); continue
        r = destino(d); r.parent.mkdir(parents=True, exist_ok=True)
        with r.with_suffix(".part").open("wb") as fh:
            fh.write(b); fh.flush(); os.fsync(fh.fileno())   # sin esto un apagón deja el PDF en 0 bytes
        r.with_suffix(".part").rename(r)
        w.writerow({"doc_id": d["doc_id"], "ruta": str(r.relative_to(salida)), "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b),
                    "estado": "ok", "url_pdf_oficial": d["url_pdf_oficial"] or f"https://www.cia.gov/readingroom/docs/{f[0]['name']}"}); fh.flush()
        ok += 1
        if ok % 100 == 0: print(f"ok {ok}, no en espejo o fallo {no}", flush=True)
print(f"ok {ok}, no en espejo o fallo {no}, SIN_INTENTAR {len(pend) - ok - no}")
