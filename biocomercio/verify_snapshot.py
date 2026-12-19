"""Comprueba la identidad exacta de una instantánea local autorizada."""
import csv
from hashlib import sha256
from pathlib import Path

from .config import ROOT


def verify(root=ROOT):
    root = Path(root)
    with (root / "data/snapshot_manifest.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    missing, different = [], []
    for row in rows:
        path = root / row["path"]
        if not path.is_file():
            missing.append(row["path"])
        elif sha256(path.read_bytes()).hexdigest() != row["sha256"] or path.stat().st_size != int(row["bytes"]):
            different.append(row["path"])
    return {"expected": len(rows), "missing": missing, "different": different}


if __name__ == "__main__":
    report = verify()
    print(f"Archivos esperados: {report['expected']}")
    for category in ("missing", "different"):
        print(f"{category}: {len(report[category])}")
        for file in report[category]:
            print("  ", file)
    raise SystemExit(bool(report["missing"] or report["different"]))
