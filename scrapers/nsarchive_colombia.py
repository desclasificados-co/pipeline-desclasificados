"""Inventario de documentos del National Security Archive sobre Colombia.

Recorre las publicaciones (briefing books) del Colombia Documentation Project
y extrae, por cada documento: título, fecha, URL de la ficha y URL directa del PDF.
No descarga PDFs: solo genera metadatos livianos (CSV).

Uso:
    python3 scrapers/nsarchive_colombia.py --out data/inventory/nsarchive_colombia_raw.csv

Solo usa la biblioteca estándar de Python.
"""

from __future__ import annotations

import argparse
import csv
import html
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

BASE = "https://nsarchive.gwu.edu"
PROJECT_POSTINGS = BASE + "/project/292/postings/all?page={page}"
USER_AGENT = "desclasificados-co-pipeline/0.1 (+https://github.com/desclasificados-co/pipeline-desclasificados)"
DELAY_S = 1.0  # cortesía con el servidor


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read().decode("utf-8", errors="replace")
    time.sleep(DELAY_S)
    return data


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def posting_urls(max_pages: int = 10) -> list[str]:
    urls: list[str] = []
    for page in range(max_pages):
        page_html = fetch(PROJECT_POSTINGS.format(page=page))
        found = re.findall(r'href="(https://nsarchive[^"]*(?:/briefing-book/|/NSAEBB/)[^"]*)"', page_html)
        new = [u for u in dict.fromkeys(found) if u not in urls]
        if not new:
            break
        urls.extend(new)
    return urls


def parse_date(raw: str) -> str:
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%b %Y", "%Y"):
        try:
            d = datetime.strptime(raw.strip(), fmt)
            return d.strftime("%Y-%m-%d" if "%d" in fmt else ("%Y-%m" if "%b" in fmt else "%Y"))
        except ValueError:
            pass
    return raw.strip()


def field(page_html: str, name: str) -> str:
    m = re.search(
        r'field--name-field-' + name + r'\b.*?<div class="field__item">(.*?)</div>',
        page_html,
        re.S,
    )
    return clean(m.group(1)) if m else ""


def scrape_new_posting(url: str) -> list[dict]:
    """Publicaciones del sitio nuevo: enlazan fichas /document/NNNN-..."""
    page_html = fetch(url)
    posting_title = clean(re.search(r"<title>(.*?)</title>", page_html, re.S).group(1)).split("|")[0].strip()
    rows = []
    for path in dict.fromkeys(re.findall(r'href="(/document/[^"#?]+)"', page_html)):
        doc_url = BASE + path
        try:
            doc = fetch(doc_url)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {doc_url}: {e}", file=sys.stderr)
            continue
        title_m = re.search(r'<meta name="twitter:title" content="([^"]*)"', doc)
        pdf_m = re.search(r'href="([^"]+\.pdf)"', doc)
        date_m = re.search(r'field--name-field-date.*?class="datetime">([^<]+)<', doc, re.S)
        rows.append(
            {
                "posting_url": url,
                "posting_title": posting_title,
                "doc_page_url": doc_url,
                "titulo_original": html.unescape(title_m.group(1)).strip() if title_m else "",
                "fecha_doc": parse_date(date_m.group(1)) if date_m else "",
                "fuente": field(doc, "source"),
                "url_pdf_oficial": urllib.parse.urljoin(BASE, pdf_m.group(1)) if pdf_m else "",
            }
        )
    return rows


def scrape_old_posting(url: str) -> list[dict]:
    """Electronic Briefing Books antiguos (nsarchive2): enlaces directos a PDF."""
    page_html = fetch(url)
    posting_title = clean(re.search(r"<title>(.*?)</title>", page_html, re.S | re.I).group(1))
    rows = []
    for m in re.finditer(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', page_html, re.S | re.I):
        href, label = m.group(1), clean(m.group(2))
        # el texto descriptivo suele ir justo después del enlace
        tail = clean(page_html[m.end() : m.end() + 600])
        pdf_url = urllib.parse.urljoin(url, href)
        name = pdf_url.rsplit("/", 1)[-1]
        date_guess = re.match(r"(\d{4})(\d{2})(\d{2})", name)
        rows.append(
            {
                "posting_url": url,
                "posting_title": posting_title,
                "doc_page_url": url,
                "titulo_original": (label + " " + tail).strip()[:300],
                "fecha_doc": "-".join(date_guess.groups()) if date_guess else "",
                "fuente": "",
                "url_pdf_oficial": pdf_url,
            }
        )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    postings = posting_urls()
    print(f"{len(postings)} publicaciones encontradas", file=sys.stderr)
    all_rows: list[dict] = []
    for p in postings:
        try:
            rows = scrape_old_posting(p) if "/NSAEBB/" in p else scrape_new_posting(p)
        except Exception as e:  # noqa: BLE001
            print(f"! {p}: {e}", file=sys.stderr)
            continue
        print(f"{len(rows):4d}  {p}", file=sys.stderr)
        all_rows.extend(rows)

    seen: set[str] = set()
    unique = []
    for r in all_rows:
        key = r["url_pdf_oficial"] or r["doc_page_url"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(unique[0].keys()))
        w.writeheader()
        w.writerows(unique)
    print(f"{len(unique)} documentos únicos -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
