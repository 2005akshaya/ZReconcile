import json

from fastapi.testclient import TestClient

from app.main import app
from app.services.dataset_registry import build_dataset_catalog


def test_missing_datasets_directory_is_explicit_and_empty(tmp_path):
    catalog = build_dataset_catalog(tmp_path)

    assert catalog["status"] == "not_found"
    assert catalog["categories"] == []
    assert catalog["file_count"] == 0


def test_manifest_reports_missing_files_without_inventing_them(tmp_path):
    (tmp_path / "manifest.json").write_text(
        json.dumps({
            "provenance": {"bank_statements": {"repository": "example/source"}},
            "categories": {
                "bank_statements": {
                    "provenance": {"repository": "example/source", "license": "Apache-2.0"},
                    "files": ["bank_transactions.json", "statements.pdf"],
                }
            },
        }),
        encoding="utf-8",
    )
    (tmp_path / "datasets" / "bank_statements").mkdir(parents=True)
    (tmp_path / "datasets" / "bank_statements" / "bank_transactions.json").write_text("{}", encoding="utf-8")

    catalog = build_dataset_catalog(tmp_path)
    category = catalog["categories"][0]

    assert catalog["status"] == "partial"
    assert category["status"] == "partial"
    assert {item["path"] for item in category["files"]} == {
        "bank_statements/bank_transactions.json",
        "bank_statements/statements.pdf",
    }
    missing = next(item for item in category["files"] if item["path"].endswith("statements.pdf"))
    assert missing["exists"] is False
    assert missing["status"] == "missing"
    assert missing.get("size_bytes") is None
    assert category["provenance"]["license"] == "Apache-2.0"


def test_actual_unlisted_files_are_scanned(tmp_path):
    data_dir = tmp_path / "datasets" / "payroll"
    data_dir.mkdir(parents=True)
    (data_dir / "salary_register.xlsx").write_bytes(b"data")

    catalog = build_dataset_catalog(tmp_path)

    assert catalog["status"] == "available"
    assert catalog["categories"][0]["files"][0]["path"] == "payroll/salary_register.xlsx"


def test_catalog_route_is_available(key):
    response = TestClient(app, headers={"Authorization": f"Bearer {key}"}).get("/api/datasets/catalog")

    assert response.status_code == 200
    body = response.json()
    assert {"status", "categories", "provenance"}.issubset(body)
