"""Command-line demonstration for canonical Huffman coding."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from .codec import decode, encode


def main(argv: Sequence[str] | None = None) -> int:
    """Print a JSON round-trip demonstration for the supplied text."""
    parser = argparse.ArgumentParser(
        description="Encode text as UTF-8 bytes with canonical Huffman coding."
    )
    parser.add_argument("text", help="text to encode")
    args = parser.parse_args(argv)

    original = args.text.encode("utf-8")
    encoded = encode(original)
    restored = decode(encoded)
    report = {
        "input_utf8_bytes": len(original),
        "encoded_bits": encoded.bit_length,
        "payload_hex": encoded.payload.hex(),
        "code_lengths": [
            {"symbol": symbol, "length": length}
            for symbol, length in encoded.code_lengths
        ],
        "round_trip_text": restored.decode("utf-8"),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
