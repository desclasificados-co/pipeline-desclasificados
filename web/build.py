#!/usr/bin/env python3
"""Build the static GitHub Pages bundle from Hugging Face or local processed JSONs."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL_PROCESSED = ROOT / "data" / "processed"
SITE_DIR = ROOT / "web"
DIST_DIR = SITE_DIR / "dist"
DEFAULT_HF_REPO = "desclasificados-col/prueba-piloto"


def load_json_dir(directory: Path) -> list[dict]:
    """Load and sort all document JSON files from a directory."""
    docs: list[dict] = []
    if not directory.exists():
        return docs
    for path in sorted(directory.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            docs.append(json.load(fh))
    docs.sort(key=lambda d: (d.get("date") or "", d.get("doc_id") or ""), reverse=True)
    return docs


def fetch_from_hf(repo_id: str, subdir: str, token: str | None) -> list[dict]:
    """Download processed JSONs from a Hugging Face dataset repository."""
    from huggingface_hub import snapshot_download

    with tempfile.TemporaryDirectory() as tmp:
        snapshot_download(
            repo_id=repo_id,
            repo_type="dataset",
            allow_patterns=[f"{subdir}/*.json"],
            local_dir=tmp,
            token=token or None,
        )
        return load_json_dir(Path(tmp) / subdir)


def resolve_docs(source: str, repo_id: str, subdir: str) -> tuple[list[dict], str]:
    """Resolve documents from Hugging Face and/or local data/processed."""
    token = os.environ.get("HF_TOKEN") or None

    if source in ("hf", "auto"):
        try:
            docs = fetch_from_hf(repo_id, subdir, token)
            if docs:
                return docs, f"hf:{repo_id}/{subdir}"
        except Exception as exc:
            if source == "hf":
                raise
            print(f"[build] HF fetch skipped ({exc}); falling back to local data/processed")

    docs = load_json_dir(LOCAL_PROCESSED)
    return docs, "local:data/processed"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static site for Desclasificados CO.")
    parser.add_argument(
        "--source",
        choices=["auto", "hf", "local"],
        default="auto",
        help="Where to read processed JSONs from (default: auto).",
    )
    parser.add_argument(
        "--repo-id",
        default=os.environ.get("HF_DATASET_REPO", DEFAULT_HF_REPO),
        help="Hugging Face dataset repo ID.",
    )
    parser.add_argument(
        "--subdir",
        default="processed",
        help="Subdirectory inside the HF dataset containing JSON files.",
    )
    args = parser.parse_args()

    docs, origin = resolve_docs(args.source, args.repo_id, args.subdir)

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    shutil.copy2(SITE_DIR / "index.html", DIST_DIR / "index.html")
    (DIST_DIR / "data.json").write_text(
        json.dumps({"origin": origin, "count": len(docs), "documents": docs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[build] Built {len(docs)} documents from {origin} -> {DIST_DIR}")


if __name__ == "__main__":
    main()
