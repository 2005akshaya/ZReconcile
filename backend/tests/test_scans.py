import pytest
import pymupdf
from fastapi.testclient import TestClient
from app.main import app
from app.services.ocr import DATA


@pytest.mark.parametrize("kind", ["png", "jpg", "pdf"])
def test_scanned_invoice(key, kind):
    if not (DATA / "eng.traineddata").exists():
        pytest.skip("Install English OCR data")
    with pymupdf.open() as src:
        page = src.new_page(width=500, height=140)
        page.insert_text((20,60), "Invoice Number: INV-784", fontsize=24)
        image = page.get_pixmap(matrix=pymupdf.Matrix(2,2))
        content = image.tobytes("jpeg" if kind == "jpg" else "png")
        if kind == "pdf":
            with pymupdf.open() as pdf:
                scan = pdf.new_page(width=500, height=140)
                scan.insert_image(scan.rect, stream=content)
                content = pdf.tobytes()
    c = TestClient(app, headers={"Authorization": "Bearer " + key})
    result = c.post("/api/ocr/extract", files={"file": ("scan."+kind,content)})
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["fields"]["invoice_number"] == "INV-784"
    assert data["scanned_pages"] == 1 and not data["verified"]
