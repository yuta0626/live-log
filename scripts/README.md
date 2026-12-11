# Photo import script

`import_photo_zip.py` is run by GitHub Actions when a ZIP is committed to `photo-uploads/`.

It validates image files, converts accepted images to WebP, de-duplicates them by output hash, updates `photos/manifest.json`, and removes successfully processed source ZIPs to avoid retaining duplicate archives in the public repository.
