"""Unit tests for canonical Huffman encoding and decoding."""

import unittest

from hufflab import EncodedData, decode, encode


class HuffmanCodecTests(unittest.TestCase):
    def test_empty_input(self) -> None:
        encoded = encode(b"")
        self.assertEqual(encoded, EncodedData(b"", 0, ()))
        self.assertEqual(decode(encoded), b"")

    def test_round_trip_text_bytes(self) -> None:
        original = "BANANA BANDANA".encode("utf-8")
        self.assertEqual(decode(encode(original)), original)

    def test_round_trip_all_byte_values(self) -> None:
        original = bytes(range(256))
        self.assertEqual(decode(encode(original)), original)

    def test_single_symbol_uses_one_bit_codes(self) -> None:
        encoded = encode(b"zzzzz")
        self.assertEqual(encoded.code_lengths, ((ord("z"), 1),))
        self.assertEqual(encoded.bit_length, 5)
        self.assertEqual(decode(encoded), b"zzzzz")

    def test_encoding_is_deterministic(self) -> None:
        data = b"abracadabra"
        self.assertEqual(encode(data), encode(data))

    def test_rejects_non_bytes_input(self) -> None:
        with self.assertRaises(TypeError):
            encode("not bytes")  # type: ignore[arg-type]

    def test_rejects_payload_size_mismatch(self) -> None:
        malformed = EncodedData(b"", 1, ((65, 1),))
        with self.assertRaisesRegex(ValueError, "payload size"):
            decode(malformed)

    def test_rejects_oversubscribed_code_lengths(self) -> None:
        malformed = EncodedData(b"\x00", 1, ((0, 1), (1, 1), (2, 1)))
        with self.assertRaisesRegex(ValueError, "oversubscribed"):
            decode(malformed)

    def test_rejects_nonzero_padding(self) -> None:
        # A one-symbol table assigns the code 0; the seven low bits are padding.
        malformed = EncodedData(b"\x01", 1, ((65, 1),))
        with self.assertRaisesRegex(ValueError, "padding"):
            decode(malformed)

    def test_rejects_truncated_code(self) -> None:
        # The sole code is 00, but only its first bit is present.
        malformed = EncodedData(b"\x00", 1, ((65, 2),))
        with self.assertRaisesRegex(ValueError, "middle of a code"):
            decode(malformed)

    def test_rejects_duplicate_symbols(self) -> None:
        malformed = EncodedData(b"\x00", 1, ((65, 1), (65, 2)))
        with self.assertRaisesRegex(ValueError, "duplicate symbol"):
            decode(malformed)


if __name__ == "__main__":
    unittest.main()
