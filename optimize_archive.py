"""Losslessly validate and size-optimize the published daily wallpaper archive.

The images use a small, deliberately chosen color palette. PNG palette encoding
with Floyd-Steinberg dithering greatly reduces transfer and Pages deployment size.
The JSON indexes are rewritten atomically with hashes of the optimized PNG files.
"""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"
ARCHIVE = PUBLIC / "archive-2026-2027.json"
EXPECTED = {"2026": 20, "2027": 365}


def atomic_json(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def optimize(item, colors=256, force=False):
    rel = item["url"].lstrip("/")
    path = PUBLIC / rel
    if not path.is_file():
        raise FileNotFoundError(path)
    original = path.read_bytes()
    if "sha256" in item and hashlib.sha256(original).hexdigest() != item["sha256"]:
        raise ValueError(f"Original SHA-256 mismatch: {rel}")

    with Image.open(path) as source:
        source.load()
        if source.format != "PNG" or source.size != (1320, 2868):
            raise ValueError(f"Unexpected image: {rel}: {source.format} {source.size}")
        # Palette PNGs are already optimized. Avoid re-quantizing 385 files every night.
        if source.mode == "P" and not force:
            item["sha256"] = hashlib.sha256(original).hexdigest()
            item["bytes"] = len(original)
            return len(original), len(original)
        rgb = source.convert("RGB")
    palette = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                           dither=Image.Dither.FLOYDSTEINBERG)
    tmp = path.with_suffix(".optimized.png")
    palette.save(tmp, format="PNG", optimize=True, compress_level=9)
    with Image.open(tmp) as check:
        check.verify()
    candidate = tmp.read_bytes()
    if len(candidate) < len(original):
        tmp.replace(path)
        final = candidate
    else:
        tmp.unlink(missing_ok=True)
        final = original
    with Image.open(path) as check:
        if check.format != "PNG" or check.size != (1320, 2868):
            raise ValueError(f"Optimized image failed validation: {rel}")
    item["sha256"] = hashlib.sha256(final).hexdigest()
    item["bytes"] = len(final)
    return len(original), len(final)


def main():
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    if archive.get("total_days") != 385 or len(archive.get("files", [])) != 385:
        raise ValueError("Expected the complete 385-image archive")
    totals = [0, 0]
    for item in archive["files"]:
        old, new = optimize(item, colors=256)
        totals[0] += old
        totals[1] += new

    # A fallback palette protects Pages size limits if a future design adds detail.
    for colors in (128, 64):
        if totals[1] <= 350_000_000:
            break
        print(f"Archive still exceeds 350 MB; reducing palette to {colors} colors.", flush=True)
        totals[1] = 0
        for item in archive["files"]:
            _, new = optimize(item, colors=colors, force=True)
            totals[1] += new

    for year, expected in EXPECTED.items():
        path = PUBLIC / f"year-{year}.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        entries = [item for item in archive["files"] if item["date"].startswith(year + "-")]
        if len(entries) != expected or manifest.get("days") != expected:
            raise ValueError(f"Incorrect number of images in {year}")
        by_date = {item["date"]: item for item in entries}
        for item in manifest["files"]:
            source = by_date.get(item["date"])
            if source is None:
                raise ValueError(f"Missing date {item['date']} in archive")
            item["sha256"] = source["sha256"]
            item["bytes"] = source["bytes"]
        atomic_json(path, manifest)

    atomic_json(ARCHIVE, archive)
    saved = 100 * (1 - totals[1] / totals[0]) if totals[0] else 0
    print(f"Archive optimized: {totals[0]:,} -> {totals[1]:,} bytes ({saved:.1f}% smaller)")
    if totals[1] > 350_000_000:
        raise RuntimeError(f"Archive remains too large for sustainable Pages deploy: {totals[1]:,} bytes")


if __name__ == "__main__":
    main()
