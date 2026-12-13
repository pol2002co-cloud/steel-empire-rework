"""Read a local Toss QR and compare it with the actual WinForms renders, offline."""
import sys
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
import zxingcpp


def read_code(path):
    with Image.open(path) as image:
        codes = zxingcpp.read_barcodes(image, formats=zxingcpp.BarcodeFormat.QRCode)
    if len(codes) != 1 or not codes[0].valid:
        raise SystemExit("Expected exactly one readable QR code.")
    return codes[0]


def main():
    source = read_code(sys.argv[1])
    uri = urlsplit(source.text)
    if (uri.scheme, uri.netloc) != ("supertoss", "send") or not uri.query:
        raise SystemExit("Expected a Toss transfer QR.")
    # Use the original sampled module grid. Do not retain the photo, EXIF, or a plain-text URI.
    grid = source.to_image(add_quiet_zones=False)
    rows, cols = memoryview(grid).shape
    if rows != cols or not 21 <= rows <= 61 or rows % 4 != 1:
        raise SystemExit("Unsupported QR dimensions.")
    if sys.argv[2] == "--verify":
        for percent in (80, 100, 125, 150):
            shown = read_code(Path(__file__).with_name(f"preview-{percent}-3.png"))
            if shown.bytes != source.bytes or bytes(shown.to_image(add_quiet_zones=False)) != bytes(grid):
                raise SystemExit(f"QR mismatch at {percent}%.")
        print("PASS: original QR payload and module grid at 80%, 100%, 125%, 150%")
    else:
        Path(sys.argv[2]).write_bytes(bytes(grid))


if __name__ == "__main__":
    main()
