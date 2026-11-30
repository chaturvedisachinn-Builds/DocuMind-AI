import json

import fitz
from PIL import Image

from app.processing import extract_pdf_images


def test_extract_pdf_images_deduplicates_and_tracks_page_occurrences(tmp_path):
    image_path = tmp_path / "chart.png"
    Image.new("RGB", (40, 30), "white").save(image_path)

    pdf_path = tmp_path / "sample.pdf"
    pdf = fitz.open()
    for _ in range(2):
        page = pdf.new_page(width=300, height=300)
        page.insert_image(fitz.Rect(20, 30, 120, 110), filename=str(image_path))
    pdf.save(pdf_path)
    pdf.close()

    output_dir = tmp_path / "assets" / "doc-123"
    assets = extract_pdf_images(pdf_path, "doc-123", output_dir)

    assert len(assets) == 1
    asset = assets[0]
    assert asset["document_id"] == "doc-123"
    assert asset["width"] == 40
    assert asset["height"] == 30
    assert len(asset["occurrences"]) == 2
    assert [item["page_number"] for item in asset["occurrences"]] == [1, 2]
    assert (output_dir / "manifest.json").exists()
    assert json.loads((output_dir / "manifest.json").read_text())[0]["image_id"] == asset["image_id"]
    assert (output_dir / (asset["image_id"] + ".png")).exists()
