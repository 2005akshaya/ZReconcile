"""Repository dataset cataloging.

This module is deliberately read-only.  A manifest can describe datasets that
are expected or downloaded from external repositories, but only files that are
actually present below ``datasets/`` are reported as available.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


DEFAULT_CATEGORIES = (
    "bank_statements",
    "client_invoices",
    "vendor_invoices",
    "payroll",
    "saas_subscriptions",
    "employee_expenses",
)
MANIFEST_NAMES = ("manifest.json", "dataset_manifest.json", "datasets.json", "SOURCES.yaml", "sources.yaml")
CONTROL_FILES = {"README", "README.md", "SOURCES.yaml", "sources.yaml", ".gitkeep"}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _read_manifest(root: Path) -> tuple[dict[str, Any], Path | None]:
    for name in MANIFEST_NAMES:
        candidate = root / name
        if candidate.is_file():
            try:
                text = candidate.read_text(encoding="utf-8")
                if candidate.suffix.lower() in {".yaml", ".yml"}:
                    import yaml

                    payload = yaml.safe_load(text)
                else:
                    payload = json.loads(text)
            except (OSError, json.JSONDecodeError, ImportError):
                return {}, candidate
            return payload if isinstance(payload, dict) else {}, candidate
    return {}, None


def _manifest_categories(manifest: dict[str, Any]) -> dict[str, Any]:
    raw = manifest.get("categories", manifest.get("datasets", {}))
    if isinstance(raw, dict):
        return raw
    result: dict[str, Any] = {}
    for item in _as_list(raw):
        if isinstance(item, dict):
            name = item.get("name") or item.get("category") or item.get("id")
            if name:
                result[str(name)] = item
    return result


def _file_spec(item: Any) -> tuple[str, dict[str, Any]]:
    if isinstance(item, str):
        return item.replace("\\", "/"), {}
    if isinstance(item, dict):
        path = item.get("path") or item.get("file") or item.get("name")
        return (str(path).replace("\\", "/"), item) if path else ("", item)
    return "", {}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _file_record(path: Path, root: Path, spec: dict[str, Any] | None = None) -> dict[str, Any]:
    relative = path.relative_to(root).as_posix()
    is_directory = path.name.endswith("/") or path.is_dir()
    exists = path.is_file() if not is_directory else path.is_dir()
    record: dict[str, Any] = {
        "name": path.name,
        "path": relative,
        "exists": exists,
        "status": "available" if exists else "missing",
        "kind": "directory" if is_directory else "file",
    }
    if spec:
        for key in ("source", "repository", "url", "license", "description", "format"):
            if key in spec:
                record[key] = spec[key]
        if "provenance" in spec:
            record["provenance"] = spec["provenance"]
        if "sha256" in spec:
            record["expected_sha256"] = spec["sha256"]
    if exists and not is_directory:
        stat = path.stat()
        record.update({"size_bytes": stat.st_size, "sha256": _sha256(path)})
    return record


def _category_record(name: str, datasets_root: Path, spec: Any) -> dict[str, Any]:
    category_root = datasets_root / name
    metadata = spec if isinstance(spec, dict) else {}
    provenance = metadata.get("provenance")
    if provenance is None:
        provenance = {
            key: metadata[key]
            for key in ("source", "source_url", "license", "synthetic", "attribution")
            if key in metadata
        } or None
    expected = metadata.get("files", metadata.get("expected_files", []))
    records: list[dict[str, Any]] = []
    expected_paths: set[str] = set()
    for item in _as_list(expected):
        relative, file_spec = _file_spec(item)
        if not relative:
            continue
        if isinstance(item, str) and item.endswith("/"):
            relative = relative.rstrip("/") + "/"
        expected_path = category_root / relative
        expected_paths.add(expected_path.relative_to(datasets_root).as_posix())
        record = _file_record(expected_path, datasets_root, file_spec)
        # A placeholder directory (for example ``salary_slips/``) is not a
        # downloaded dataset file.  Only contained, non-control files count as
        # available evidence.
        if relative.endswith("/") and expected_path.is_dir():
            contained = [
                item for item in expected_path.rglob("*")
                if item.is_file() and item.name not in CONTROL_FILES
            ]
            if not contained:
                record["exists"] = False
                record["status"] = "missing"
        if provenance is not None and "provenance" not in record:
            record["provenance"] = provenance
        records.append(record)

    if category_root.is_dir():
        for actual in sorted(
            p for p in category_root.rglob("*")
            if p.is_file() and p.name not in CONTROL_FILES and p.suffix.lower() not in {".md", ".yaml", ".yml"}
        ):
            if actual.relative_to(datasets_root).as_posix() not in expected_paths:
                record = _file_record(actual, datasets_root)
                if provenance is not None:
                    record["provenance"] = provenance
                records.append(record)
    records.sort(key=lambda item: item["path"])
    available = sum(item["exists"] for item in records)
    declared_status = metadata.get("status")
    if not category_root.exists() and records:
        status = "missing"
    elif not records:
        status = "empty" if category_root.is_dir() else "missing"
    elif available == len(records):
        status = "available"
    elif available:
        status = "partial"
    else:
        status = "missing"
    if declared_status and available == 0 and status in {"empty", "missing"}:
        status = str(declared_status)
    return {
        "name": name,
        "status": status,
        "file_count": len(records),
        "available_file_count": available,
        "files": records,
        "provenance": provenance,
    }


def build_dataset_catalog(repository_root: str | Path | None = None) -> dict[str, Any]:
    """Return a manifest-aware, filesystem-authoritative dataset catalog."""
    root = Path(repository_root or Path(__file__).resolve().parents[3]).resolve()
    datasets_root = root / "datasets"
    manifest, manifest_path = _read_manifest(root)
    if manifest_path is None:
        manifest, manifest_path = _read_manifest(datasets_root)
    manifest_categories = _manifest_categories(manifest)
    names = list(manifest_categories)
    if datasets_root.is_dir():
        names.extend(path.name for path in datasets_root.iterdir() if path.is_dir() and path.name not in names)
    categories = [_category_record(name, datasets_root, manifest_categories.get(name, {})) for name in sorted(names)]
    if not datasets_root.exists():
        status = "not_found"
    elif not categories:
        status = "empty"
    elif sum(item["available_file_count"] for item in categories) > 0:
        status = "partial" if any(item["status"] != "available" for item in categories) else "available"
    elif any(item["status"] in {"partial", "missing"} for item in categories):
        status = "partial"
    else:
        status = str(manifest.get("status", "empty"))
    return {
        "status": status,
        "datasets_root": datasets_root.as_posix(),
        "manifest": manifest_path.relative_to(root).as_posix() if manifest_path else None,
        "categories": categories,
        "category_count": len(categories),
        "file_count": sum(item["file_count"] for item in categories),
        "available_file_count": sum(item["available_file_count"] for item in categories),
        "provenance": manifest.get("provenance", manifest.get("sources", {})),
    }


def get_dataset_catalog() -> dict[str, Any]:
    return build_dataset_catalog()
