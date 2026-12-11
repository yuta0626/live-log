#!/usr/bin/env python3
"""Validate uploaded photo ZIPs, create optimized WebP files and a manifest."""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = ROOT / "photo-uploads"
PHOTO_DIR = ROOT / "photos"
MANIFEST = PHOTO_DIR / "manifest.json"

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_ARCHIVES = 20
MAX_ARCHIVE_BYTES = 25 * 1024 * 1024
MAX_ENTRIES_PER_ARCHIVE = 2500
MAX_UNCOMPRESSED_ARCHIVE_BYTES = 400 * 1024 * 1024
MAX_SINGLE_IMAGE_BYTES = 25 * 1024 * 1024
MAX_IMAGE_PIXELS = 35_000_000
MAX_TOTAL_OUTPUT_BYTES = 450 * 1024 * 1024
MAX_SIDE = 1800
WEBP_QUALITY = 86

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def slugify(value: str) -> str:
    stem = Path(value).stem.strip()
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-_")
    return (slug[:60] or "photo").lower()


def load_manifest() -> list[dict[str, str]]:
    if not MANIFEST.exists():
        return []
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        photos = data.get("photos", []) if isinstance(data, dict) else []
        return [
            item for item in photos
            if isinstance(item, dict)
            and isinstance(item.get("src"), str)
            and item["src"].startswith("photos/")
        ]
    except (OSError, json.JSONDecodeError):
        print("Existing manifest is invalid; refusing to overwrite it.", file=sys.stderr)
        raise


def safe_image_bytes(data: bytes) -> bytes:
    with Image.open(io.BytesIO(data)) as source:
        if source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError("image pixel count exceeds the configured safety limit")
        source.verify()
    with Image.open(io.BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source)
        image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        if image.mode in ("RGBA", "LA") or (
            image.mode == "P" and "transparency" in image.info
        ):
            converted = image.convert("RGBA")
        else:
            converted = image.convert("RGB")
        output = io.BytesIO()
        converted.save(
            output,
            format="WEBP",
            quality=WEBP_QUALITY,
            method=6,
            optimize=True,
        )
        return output.getvalue()


def main() -> int:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)

    archives = sorted(UPLOAD_DIR.glob("*.zip"))
    if not archives:
        print("No ZIP files found in photo-uploads/. Nothing to do.")
        return 0
    if len(archives) > MAX_ARCHIVES:
        raise RuntimeError(
            f"Found {len(archives)} ZIPs; the safety limit is {MAX_ARCHIVES} per run."
        )

    manifest_photos = load_manifest()
    known_sources = {item["src"] for item in manifest_photos}
    known_hashes = {
        match.group(1)
        for item in manifest_photos
        if (match := re.search(r"-([0-9a-f]{12})\.webp$", item["src"]))
    }
    output_bytes = sum(
        path.stat().st_size for path in PHOTO_DIR.glob("*.webp") if path.is_file()
    )
    added = 0
    skipped = 0
    processed_archives: list[Path] = []

    for archive in archives:
        archive_size = archive.stat().st_size
        if archive_size > MAX_ARCHIVE_BYTES:
            raise RuntimeError(
                f"{archive.name} is {archive_size / 1024 / 1024:.1f} MB; "
                f"the configured limit is {MAX_ARCHIVE_BYTES / 1024 / 1024:.0f} MB."
            )

        print(f"Processing {archive.name} ({archive_size:,} bytes)")
        archive_added = 0
        valid_images = 0
        with zipfile.ZipFile(archive) as zf:
            infos = [info for info in zf.infolist() if not info.is_dir()]
            if len(infos) > MAX_ENTRIES_PER_ARCHIVE:
                raise RuntimeError(
                    f"{archive.name} contains too many files ({len(infos)})."
                )
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_UNCOMPRESSED_ARCHIVE_BYTES:
                raise RuntimeError(
                    f"{archive.name} expands beyond the configured safety limit."
                )

            for info in infos:
                path = PurePosixPath(info.filename)
                if path.is_absolute() or ".." in path.parts:
                    skipped += 1
                    print(f"  SKIP unsafe path: {info.filename}")
                    continue

                ext = Path(path.name).suffix.lower()
                if ext not in ALLOWED_EXTENSIONS:
                    skipped += 1
                    continue
                if info.file_size <= 0 or info.file_size > MAX_SINGLE_IMAGE_BYTES:
                    skipped += 1
                    print(f"  SKIP file size: {info.filename}")
                    continue

                try:
                    raw = zf.read(info)
                    webp = safe_image_bytes(raw)
                    valid_images += 1
                except (
                    UnidentifiedImageError,
                    OSError,
                    ValueError,
                    Image.DecompressionBombError,
                    Image.DecompressionBombWarning,
                ) as exc:
                    skipped += 1
                    print(f"  SKIP invalid image {info.filename}: {exc}")
                    continue

                digest = hashlib.sha256(webp).hexdigest()
                short_hash = digest[:12]
                if short_hash in known_hashes:
                    skipped += 1
                    print(f"  SKIP duplicate: {info.filename}")
                    continue

                filename = f"{slugify(path.name)}-{short_hash}.webp"
                destination = PHOTO_DIR / filename
                if destination.exists():
                    skipped += 1
                    known_hashes.add(short_hash)
                    continue

                if output_bytes + len(webp) > MAX_TOTAL_OUTPUT_BYTES:
                    raise RuntimeError(
                        "Optimized photo total would exceed the configured "
                        "450 MB safety limit. Split the ZIP into smaller batches."
                    )

                destination.write_bytes(webp)
                relative_src = f"photos/{filename}"
                manifest_photos.append(
                    {
                        "src": relative_src,
                        "title": path.name,
                    }
                )
                known_sources.add(relative_src)
                known_hashes.add(short_hash)
                output_bytes += len(webp)
                added += 1
                archive_added += 1
                print(f"  ADDED {relative_src} ({len(webp):,} bytes)")

        if valid_images > 0:
            processed_archives.append(archive)
        else:
            print(f"  No supported valid images in {archive.name}; ZIP kept for review.")

    if added:
        manifest_photos.sort(key=lambda item: item["src"].casefold())
        MANIFEST.write_text(
            json.dumps(
                {"schema_version": 1, "photos": manifest_photos},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    for archive in processed_archives:
        archive.unlink(missing_ok=True)

    print(
        f"Finished: added {added} images, skipped {skipped}, "
        f"remaining manifest entries {len(manifest_photos)}."
    )
    if added == 0 and not processed_archives:
        raise RuntimeError("No supported images were found; source ZIPs were kept.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
