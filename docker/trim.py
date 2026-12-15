"""Omit vendor sample assets from the runtime copy, never edit the full verifier."""

import sys
from pathlib import Path


def trim():
    site = Path(sys.prefix) / "lib/python3.12/site-packages"
    if sys.prefix != "/runtime" or sys.prefix == sys.base_prefix or not site.is_dir():
        raise RuntimeError("expected dedicated Linux venv")
    count = 0
    for p in site.rglob("*"):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(site)
        if (
            {"tests", "test", "sample_data"}.intersection(rel.parts)
            and p.suffix
            not in {
                ".py",
                ".so",
                ".pyi",
                ".pyx",
                ".pxd",
                ".h",
                ".c",
                ".cpp",
                ".md",
                ".rst",
                ".txt",
            }
            or rel.as_posix().startswith(
                ("sklearn/datasets/data/", "altair/datasets/_metadata/")
            )
            and p.name.endswith((".csv", ".csv.gz", ".parquet"))
        ):
            p.unlink()
            count += 1
    print("B33_VENDOR_SAMPLE_FILES_OMITTED", count)


if __name__ == "__main__":
    trim()
