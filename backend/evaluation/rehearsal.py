"""Generate the fictional PDFs used by the end-to-end procurement rehearsal."""

import argparse
from pathlib import Path

from evaluation.v1.fixtures import make_pdf

ORIGINALS = ("registration", "tax", "original-bank", "insurance")
PACKET = {
    "registration": (
        ["Company registration certificate\nLegal name: Synthetic Vale Pvt Ltd"],
        ["native"],
    ),
    "tax": (
        [
            "Tax registration document\nRegistered business name: Synthetic Vale Private Limited"
        ],
        ["native"],
    ),
    "original-bank": (
        ["Bank verification letter\nAccount holder: Synthetic Rival Ltd"],
        ["native"],
    ),
    "insurance": (
        ["Insurance certificate\nExpiry date: 2020-01-01", "x"],
        ["native", "degraded"],
    ),
    "corrected-bank": (
        ["Bank verification letter\nAccount holder: Synthetic Vale Private Limited"],
        ["native"],
    ),
}


def rehearsal_pdf(name):
    pages, media = PACKET[name]
    return make_pdf({"pages": pages, "media": media})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=False)
    for name in PACKET:
        (directory / f"{name}.pdf").write_bytes(rehearsal_pdf(name))
