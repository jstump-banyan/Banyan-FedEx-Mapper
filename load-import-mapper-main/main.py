"""
main.py
-------
CLI entry point for the Load Import Mapper.
Run from the project root:

    python main.py --carrier fedex --input "path/to/invoice.xlsx"

A Tkinter UI wrapping this same logic will be added later.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Registry: add new carriers here as they are built
# ---------------------------------------------------------------------------
from mappers.fedex_mapper import FedExMapper

CARRIER_REGISTRY: dict[str, type] = {
    "fedex": FedExMapper,
    # "ups":       UPSMapper,       # future
    # "purolator": PurolatorMapper, # future
    # "canadapost": CanadaPostMapper, # future
}

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Convert a carrier invoice to a ProShip load import CSV."
    )
    p.add_argument(
        "--carrier",
        required=True,
        choices=list(CARRIER_REGISTRY),
        help="Carrier whose invoice you are mapping.",
    )
    p.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to the raw carrier invoice file (.xlsx / .xls / .csv).",
    )
    p.add_argument(
        "--output-dir",
        default=Path("output"),
        type=Path,
        help="Directory to write the output CSV to (default: ./output/).",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    input_path: Path = args.input
    if not input_path.exists():
        logger.error("Input file not found: %s", input_path)
        return 1

    mapper_cls = CARRIER_REGISTRY[args.carrier]
    mapper = mapper_cls(input_path)

    try:
        out_path = mapper.run(args.output_dir)
        print(f"\n✓ Done — output written to: {out_path}\n")
        return 0
    except Exception as exc:
        logger.exception("Mapping failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())