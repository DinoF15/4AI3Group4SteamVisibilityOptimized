"""Restore the exact raw files used by the exploration notebook."""

import gzip
import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMMIT = "4a8b5703ca837ba8023621f8018d9fdf18598373"
FILES = {
    "steam_2025_5k-dataset-games_20250831.json": (
        "3b46222510ad64b87e8a0c63c92dba8f5788e0b8abdd4a1f3471ca0d7a70f2af",
        14089513,
    ),
    "steam_2025_5k-dataset-reviews_20250901.json": (
        "2be129e154505381c77800ca96ea11f09b8db96ddbd2db935c8421cbb4c35a8c",
        11202479,
    ),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    raw = ROOT / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    records = []
    for name, (expected_hash, expected_size) in FILES.items():
        url = (
            "https://media.githubusercontent.com/media/vintagedon/"
            f"steam-dataset-2025/{COMMIT}/data/01_raw/{name}.gz"
        )
        compressed = raw / f"{name}.gz"
        if not compressed.exists() or digest(compressed) != expected_hash:
            temporary = raw / f"{name}.gz.part"
            print(f"Downloading {name}.gz", flush=True)
            with urllib.request.urlopen(url, timeout=60) as response:
                with temporary.open("wb") as output:
                    shutil.copyfileobj(response, output)
            if temporary.stat().st_size != expected_size or digest(temporary) != expected_hash:
                raise ValueError(f"Source verification failed: {name}")
            temporary.replace(compressed)
        target = raw / name
        temporary = raw / f"{name}.part"
        with gzip.open(compressed, "rb") as source, temporary.open("wb") as output:
            shutil.copyfileobj(source, output)
        if target.exists() and digest(target) != digest(temporary):
            temporary.unlink()
            raise FileExistsError(f"Existing raw file differs; preserved: {target}")
        temporary.replace(target)
        records.append({
            "file": name,
            "url": url,
            "compressed_sha256": expected_hash,
            "compressed_bytes": expected_size,
            "sha256": digest(target),
            "bytes": target.stat().st_size,
        })
        print(f"Verified and extracted {name}", flush=True)
    manifest = {
        "repository": "https://github.com/vintagedon/steam-dataset-2025",
        "source_commit": COMMIT,
        "restored_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": records,
    }
    (raw / "source_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
