#!/usr/bin/env python3
"""Cables del Departamento de Estado 1973-1979 (NARA, RG 59, Central Foreign Policy Files) sobre Colombia.

    python3 scrapers/cables_cfpf.py --salida ../cables [--anios 1973-1979]

NARA publica estos telegramas en Access to Archival Databases (aad.archives.gov), un cable por petición.
En Internet Archive hay una copia masiva por año (ítems U.s.DiplomaticCablesYear<año>, texto sacado de los
PDF de NARA en 2016, dominio público). Este script baja el año completo, lo valida contra el sha1 que publica
Internet Archive, se queda con los cables de, hacia o sobre Colombia y borra el resto:

    <salida>/<año>/colombia/<MRN>.txt        el texto de cada cable (no va a GitHub)
    data/inventory/cfpf_raw.csv              inventario con las columnas comunes
    data/inventory/cfpf_extra.csv            por qué entró cada cable, etiquetas TAGS y número de película

Un cable entra si lo envió la embajada en Bogotá (su número empieza por <año>BOGOTA), si Bogotá está entre
los destinatarios, o si el texto menciona "Colombia". Ojo: muchos de los que solo tienen a Bogotá como
destinataria son circulares a todas las embajadas.

Comprobado para 1979: 322.997 cables en total, 1.812 enviados desde Bogotá y 2.927 con "Colombia" en el texto,
las mismas cifras que da la búsqueda de NARA. El identificador estable es el número del cable (MRN); la URL de
NARA genera el PDF de nuevo en cada petición, así que su sha256 no sirve para comparar.

Necesita un descompresor de 7z: `7z` si está instalado o, si no, `uvx py7zr` (uv). Reanudable por año.
"""
import argparse, csv, hashlib, json, pathlib, re, shutil, subprocess, sys, urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
COLUMNAS = ["doc_id", "fuente", "coleccion", "fecha_doc", "agencia", "titulo_original", "url_pdf_oficial",
            "url_ficha", "clasificacion_original", "paginas", "tipo_doc"]
UA = {"User-Agent": "Mozilla/5.0 (compatible; archive-fetch)"}
A_BOGOTA = re.compile(r"^(TO|INFO)\b.*\bBOGOTA\b|^\s*AMEMBASSY BOGOTA\b", re.M)
MESES = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def campo(texto, nombre):
    """Valor de 'Nombre: valor' en el bloque de metadatos que NARA pone al final de cada cable."""
    m = re.search(rf"^{nombre}:[ \t]*(.*)$", texto, re.M)
    return m.group(1).strip() if m else ""


def fecha_iso(s):
    m = re.match(r"(\d{1,2})[ -](\w{3})[ -](\d{4})", s.lower())      # "06 sep 1979" o "03-Jan-1977 12:00:00 am"
    return f"{m.group(3)}-{MESES[m.group(2)]:02d}-{int(m.group(1)):02d}" if m and m.group(2) in MESES else ""


def clasificar(mrn, anio, texto):
    de = mrn.startswith(f"{anio}BOGOTA")
    hacia = not de and bool(A_BOGOTA.search(texto.split("\nTAGS:")[0]))
    return de, hacia, bool(re.search(r"\bcolombia", texto, re.I))


def bajar_anio(anio, destino):
    """Descarga y descomprime el año; devuelve la carpeta con los .txt y el index.csv."""
    item = f"U.s.DiplomaticCablesYear{anio}"
    with urllib.request.urlopen(urllib.request.Request(f"https://archive.org/metadata/{item}", headers=UA), timeout=60) as r:
        f = next(x for x in json.load(r)["files"] if "txt" in x["name"] and x["name"].endswith(".7z"))
    z = destino / "txt.7z"
    with urllib.request.urlopen(urllib.request.Request(f"https://archive.org/download/{item}/{f['name']}", headers=UA), timeout=300) as r, open(z, "wb") as fh:
        shutil.copyfileobj(r, fh)
    h = hashlib.sha1()
    with open(z, "rb") as fh:
        for trozo in iter(lambda: fh.read(1 << 20), b""): h.update(trozo)
    if h.hexdigest() != f["sha1"]: sys.exit(f"{anio}: el sha1 no coincide con el de Internet Archive")
    cmd = ["7z", "x", "-y", z.name] if shutil.which("7z") else ["uvx", "py7zr", "x", z.name]
    subprocess.run(cmd, cwd=destino, check=True, stdout=subprocess.DEVNULL)
    z.unlink()
    return next(destino.glob("us-diplomatic-cables-txt-*"))


def filtrar(anio, destino):
    src = bajar_anio(anio, destino)
    urls = {r["Document Number"]: r["URL"] for r in csv.DictReader(open(src / "index.csv", errors="replace"))}
    (destino / "colombia").mkdir(exist_ok=True)
    filas = []
    for f in src.glob("*/*.txt"):
        if any(clasificar(f.stem, anio, f.read_text(errors="replace"))):
            shutil.copy2(f, destino / "colombia" / f.name)
            filas.append({"mrn": f.stem, "url_aad": urls.get(f.stem, "")})
    with open(destino / f"colombia_{anio}.csv", "w", newline="") as fh:      # su existencia marca el año como hecho
        w = csv.DictWriter(fh, fieldnames=["mrn", "url_aad"]); w.writeheader(); w.writerows(filas)
    shutil.rmtree(src)
    print(f"{anio}: {len(urls)} cables en total, {len(filas)} de Colombia", flush=True)


def inventario(salida, anios):
    filas, extra = [], []
    for anio in anios:
        urls = {r["mrn"]: r["url_aad"] for r in csv.DictReader(open(salida / str(anio) / f"colombia_{anio}.csv"))}
        for f in sorted((salida / str(anio) / "colombia").glob("*.txt")):
            t = f.read_text(errors="replace")
            de, hacia, menciona = clasificar(f.stem, anio, t)
            filas.append({"doc_id": "cfpf-" + f.stem.lower(), "fuente": "cfpf", "coleccion": f"RG 59 CFPF Electronic Telegrams {anio}",
                          "fecha_doc": fecha_iso(campo(t, "Draft Date") or campo(t, "Sent Date")), "agencia": "Department of State",
                          "titulo_original": campo(t, "Subject"), "url_pdf_oficial": urls.get(f.stem, ""),
                          "url_ficha": "", "clasificacion_original": campo(t, "Original Classification"), "paginas": "", "tipo_doc": "cable"})
            extra.append({"doc_id": "cfpf-" + f.stem.lower(), "mrn": f.stem, "de_bogota": int(de), "a_bogota": int(hacia),
                          "menciona_colombia": int(menciona), "tags": campo(t, "TAGS"), "film_number": campo(t, "Film Number")})
    assert len({r["doc_id"] for r in filas}) == len(filas), "MRN repetido"
    for nombre, datos in (("cfpf_raw.csv", filas), ("cfpf_extra.csv", extra)):
        with open(REPO / "data/inventory" / nombre, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(datos[0])); w.writeheader(); w.writerows(datos)
    print(f"inventario: {len(filas)} cables; desde Bogotá {sum(e['de_bogota'] for e in extra)}, sin fecha {sum(not r['fecha_doc'] for r in filas)}, "
          f"sin título {sum(not r['titulo_original'] for r in filas)}, sin URL de NARA {sum(not r['url_pdf_oficial'] for r in filas)}")


if __name__ == "__main__":
    assert fecha_iso("06 sep 1979") == "1979-09-06" and fecha_iso("03-Jan-1977 12:00:00 am") == "1977-01-03" and fecha_iso("") == ""
    assert clasificar("1979BOGOTA09454", 1979, "x") == (True, False, False)
    assert clasificar("1979STATE00001", 1979, "TO AMEMBASSY BOGOTA\nTAGS: X\nnada") == (False, True, False)
    assert clasificar("1979LIMA00001", 1979, "TO SECSTATE\nTAGS: CO\nvisit to Colombia") == (False, False, True)
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", required=True); ap.add_argument("--anios", default="1973-1979")
    a = ap.parse_args()
    ini, fin = (int(x) for x in (a.anios.split("-") * 2)[:2])
    salida = pathlib.Path(a.salida)
    for anio in range(ini, fin + 1):
        d = salida / str(anio); d.mkdir(parents=True, exist_ok=True)
        if not (d / f"colombia_{anio}.csv").exists(): filtrar(anio, d)
    inventario(salida, range(ini, fin + 1))
