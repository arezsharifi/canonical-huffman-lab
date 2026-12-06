"""Build, pack, and decode deterministic canonical Huffman codes."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
from typing import Mapping


@dataclass(frozen=True)
class EncodedData:
    """Packed Huffman data and the code lengths needed to decode it.

    ``payload`` stores bits most-significant-bit first. ``bit_length`` excludes
    any zero padding in the last byte. ``code_lengths`` contains byte symbols
    and their positive code lengths, sorted by symbol.
    """

    payload: bytes
    bit_length: int
    code_lengths: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class _TreeNode:
    """A node in the temporary Huffman tree."""

    frequency: int
    smallest_symbol: int
    symbol: int | None = None
    left: _TreeNode | None = None
    right: _TreeNode | None = None


def _make_code_lengths(data: bytes) -> dict[int, int]:
    """Build deterministic Huffman code lengths for the symbols in data."""
    frequencies: dict[int, int] = {}
    for symbol in data:
        frequencies[symbol] = frequencies.get(symbol, 0) + 1

    if not frequencies:
        return {}

    heap: list[tuple[int, int, int, _TreeNode]] = []
    serial = 0
    for symbol, frequency in sorted(frequencies.items()):
        node = _TreeNode(frequency, symbol, symbol=symbol)
        heapq.heappush(heap, (frequency, symbol, serial, node))
        serial += 1

    if len(heap) == 1:
        only_node = heap[0][3]
        assert only_node.symbol is not None
        return {only_node.symbol: 1}

    while len(heap) > 1:
        left_frequency, _, _, left = heapq.heappop(heap)
        right_frequency, _, _, right = heapq.heappop(heap)
        parent = _TreeNode(
            frequency=left_frequency + right_frequency,
            smallest_symbol=min(left.smallest_symbol, right.smallest_symbol),
            left=left,
            right=right,
        )
        heapq.heappush(
            heap,
            (parent.frequency, parent.smallest_symbol, serial, parent),
        )
        serial += 1

    root = heap[0][3]
    lengths: dict[int, int] = {}
    stack: list[tuple[_TreeNode, int]] = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if node.symbol is not None:
            lengths[node.symbol] = depth
        else:
            assert node.left is not None and node.right is not None
            stack.append((node.right, depth + 1))
            stack.append((node.left, depth + 1))
    return lengths


def _canonical_codes(lengths: Mapping[int, int]) -> dict[int, tuple[int, int]]:
    """Return symbol-to-(integer code, bit length) canonical assignments."""
    ordered = sorted((length, symbol) for symbol, length in lengths.items())
    codes: dict[int, tuple[int, int]] = {}
    code = 0
    previous_length = 0

    for index, (length, symbol) in enumerate(ordered):
        if index:
            code = (code + 1) << (length - previous_length)
        if code >= (1 << length):
            raise ValueError("code lengths describe an oversubscribed code")
        codes[symbol] = (code, length)
        previous_length = length

    return codes


def encode(data: bytes) -> EncodedData:
    """Encode bytes using deterministic canonical Huffman coding.

    Empty input has an empty payload and no code lengths. For non-empty input,
    code bits are written most-significant-bit first and the final byte is
    padded with zero bits if needed.
    """
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes")

    lengths = _make_code_lengths(data)
    if not lengths:
        return EncodedData(b"", 0, ())

    codes = _canonical_codes(lengths)
    output = bytearray()
    accumulator = 0
    pending_bits = 0
    bit_length = 0

    for symbol in data:
        code, width = codes[symbol]
        accumulator = (accumulator << width) | code
        pending_bits += width
        bit_length += width

        while pending_bits >= 8:
            pending_bits -= 8
            output.append((accumulator >> pending_bits) & 0xFF)
            accumulator &= (1 << pending_bits) - 1

    if pending_bits:
        output.append((accumulator << (8 - pending_bits)) & 0xFF)

    return EncodedData(
        payload=bytes(output),
        bit_length=bit_length,
        code_lengths=tuple(sorted(lengths.items())),
    )


@dataclass
class _TrieNode:
    """A node used while validating and decoding canonical codes."""

    children: list[_TrieNode | None]
    symbol: int | None = None

    @classmethod
    def create(cls) -> _TrieNode:
        return cls([None, None])


def _make_decode_trie(codes: Mapping[int, tuple[int, int]]) -> _TrieNode:
    """Create a prefix trie, rejecting any code collision."""
    root = _TrieNode.create()
    for symbol, (code, width) in codes.items():
        node = root
        for shift in range(width - 1, -1, -1):
            if node.symbol is not None:
                raise ValueError("code lengths are not prefix-free")
            bit = (code >> shift) & 1
            child = node.children[bit]
            if child is None:
                child = _TrieNode.create()
                node.children[bit] = child
            node = child

        if node.symbol is not None or any(child is not None for child in node.children):
            raise ValueError("code lengths are not prefix-free")
        node.symbol = symbol
    return root


def _validated_codes(encoded: EncodedData) -> dict[int, tuple[int, int]]:
    """Validate an encoded value's metadata and return its canonical codes."""
    if not isinstance(encoded.payload, bytes):
        raise ValueError("payload must be bytes")
    if type(encoded.bit_length) is not int or encoded.bit_length < 0:
        raise ValueError("bit_length must be a non-negative integer")
    if not isinstance(encoded.code_lengths, tuple):
        raise ValueError("code_lengths must be a tuple")
    if len(encoded.payload) != (encoded.bit_length + 7) // 8:
        raise ValueError("payload size does not match bit_length")

    if not encoded.code_lengths:
        if encoded.payload or encoded.bit_length:
            raise ValueError("empty code table requires an empty payload")
        return {}
    if encoded.bit_length == 0:
        raise ValueError("a non-empty code table requires encoded bits")

    lengths: dict[int, int] = {}
    for entry in encoded.code_lengths:
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise ValueError("each code length must be a (symbol, length) pair")
        symbol, length = entry
        if type(symbol) is not int or not 0 <= symbol <= 255:
            raise ValueError("symbols must be integers in the range 0..255")
        if type(length) is not int or not 1 <= length <= 255:
            raise ValueError("code lengths must be integers in the range 1..255")
        if symbol in lengths:
            raise ValueError("duplicate symbol in code table")
        lengths[symbol] = length

    codes = _canonical_codes(lengths)
    _make_decode_trie(codes)

    unused_bits = (-encoded.bit_length) % 8
    if unused_bits and encoded.payload[-1] & ((1 << unused_bits) - 1):
        raise ValueError("padding bits must be zero")
    return codes


def decode(encoded: EncodedData) -> bytes:
    """Decode an ``EncodedData`` value, raising ``ValueError`` if malformed."""
    if not isinstance(encoded, EncodedData):
        raise TypeError("encoded must be an EncodedData instance")

    codes = _validated_codes(encoded)
    if not codes:
        return b""

    root = _make_decode_trie(codes)
    node = root
    output = bytearray()
    for bit_index in range(encoded.bit_length):
        byte = encoded.payload[bit_index // 8]
        bit = (byte >> (7 - bit_index % 8)) & 1
        child = node.children[bit]
        if child is None:
            raise ValueError("payload contains a bit sequence absent from the code table")
        node = child
        if node.symbol is not None:
            output.append(node.symbol)
            node = root

    if node is not root:
        raise ValueError("payload ends in the middle of a code")
    return bytes(output)
