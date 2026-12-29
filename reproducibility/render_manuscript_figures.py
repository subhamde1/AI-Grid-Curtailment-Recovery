"""Rasterize the archived vector drawings into the manuscript's print PNGs."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf
from PIL import Image

import hashlib

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_print_png(path):
    with path.open("rb") as stream:
        stream.seek(-12, 2)
        assert stream.read() == bytes.fromhex("0000000049454e44ae426082"), path
    with Image.open(path) as image:
        assert image.format == "PNG", path
        image.verify()
    with Image.open(path) as image:
        # PNG CRC was verified above; metadata inspection does not decompress huge rasters.
        width, height = image.size
        dpi = image.info["dpi"]
    assert width >= 7680 and height >= 4320, (path, width, height)
    assert 1200 <= min(dpi) <= max(dpi) <= 1200.1, (path, dpi)
    return width, height, dpi

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "figure_sources"
# A width of 8,000 pixels supports 1,200 pixels per inch at a 6.5-inch
# placement. The PDF guard measures the actual placement of each image.
RASTER_WIDTH_FLOOR = 8000
RASTER_HEIGHT_FLOOR = 4320
# PNG stores integer pixels per metre. Round the nominal value upwards.
PNG_DPI = 1200.02


def rasterize(source, destination, row):
    if sha(source) != row["source_sha256"]:
        raise ValueError(f"Vector source checksum mismatch: {source}")
    with pymupdf.open(source) as document:
        if document.page_count != 1:
            raise ValueError(f"Expected a one-page vector drawing: {source}")
        page = document[0]
        target_width = max(RASTER_WIDTH_FLOOR, row["prior_width"])
        target_height = max(RASTER_HEIGHT_FLOOR, row["prior_height"])
        scale = max(target_width / page.rect.width, target_height / page.rect.height)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        with Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples) as image:
            image.save(destination, dpi=(PNG_DPI, PNG_DPI))
    width, height, dpi = verify_print_png(destination)
    if width < target_width or height < target_height:
        raise ValueError(f"Raster fell below the target dimensions: {destination}")
    return {
        **row,
        "width": width,
        "height": height,
        "dpi": round(dpi[0], 2),
        "sha256": sha(destination),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "regenerated_figures")
    output = parser.parse_args().output_dir.resolve()
    if output.exists():
        parser.error("Choose a new directory for the regenerated figures.")
    output.parent.mkdir(parents=True, exist_ok=True)
    source_rows = json.loads((SOURCES / "manifest.json").read_text(encoding="utf-8"))
    matches = 0
    reference = json.loads((SOURCES / "print_reference.json").read_text(encoding="utf-8"))
    expected = {r["active_file"]: r["sha256"] for r in reference}
    with TemporaryDirectory(dir=output.parent) as staging:
        stage = Path(staging) / "figures"
        stage.mkdir()
        manifest = []
        for row in source_rows:
            destination = stage / row["active_file"]
            record = rasterize(SOURCES / row["source_pdf"], destination, row)
            matches += int(expected[row["active_file"]] == record["sha256"])
            manifest.append(record)
            print(f'Figure {row["number"]}: {destination.name}, '
                  f'{record["width"]} x {record["height"]} pixels', flush=True)
        (stage / "figure_manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        stage.replace(output)
        print(f"{matches}/{len(expected)} print images match the manuscript byte for byte.")
        if matches != len(expected):
            print("Check renderer versions and compare the new PNGs with the reference images before use.")


if __name__ == "__main__":
    main()
