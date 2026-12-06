# Canonical Huffman Lab

Canonical Huffman Lab is a small teaching project for exploring lossless coding. It builds a Huffman code for byte data, converts the resulting code lengths into canonical codes, and packs those codes into a byte string.

The project uses only the Python standard library. It is intended for learning and experimentation, not as a general-purpose file format or compression utility.

## Requirements

- Python 3.11 or newer

## Try it

From the project directory, run:

```text
python -m hufflab "BANANA BANDANA"
```

The command prints a JSON summary containing the UTF-8 input size, encoded bit count, packed bytes in hexadecimal, code lengths, and decoded text. The command does not read or write files.

To run the tests:

```text
python -m unittest discover -s tests -v
```

If the project is installed, the same demonstration is available as `hufflab "BANANA BANDANA"`.

## Python API

```python
from hufflab import decode, encode

original = "Hello, Huffman!".encode("utf-8")
encoded = encode(original)
restored = decode(encoded)
assert restored == original
```

`encode` accepts `bytes` and returns an immutable `EncodedData` value. The value contains the packed payload, the number of meaningful bits, and `(symbol, code_length)` pairs. The code lengths let the decoder reconstruct the canonical codes without storing a tree.

## How it works

1. Count the frequency of each byte.
2. Use a min-heap to build a Huffman tree. Frequency, smallest symbol in a subtree, and a unique insertion number provide deterministic tie-breaking.
3. Record each symbol's tree depth. A one-symbol input uses a one-bit code so it can still be decoded unambiguously.
4. Assign canonical codes by sorting symbols by `(code length, symbol)`.
5. Write each code most-significant bit first, padding the final byte with zero bits when necessary.

For `n` input bytes and `k` distinct byte values, tree construction takes `O(k log k)` time. Encoding and decoding take time proportional to the number of input bytes and encoded bits, respectively. The byte alphabet bounds the number of distinct symbols at 256.

## Validation behavior

The decoder checks payload size, bit count, symbol and code-length ranges, canonical-code validity, padding bits, and whether the bit stream ends on a code boundary. Invalid or truncated data raises `ValueError`; it is not silently repaired.

The format is an in-memory teaching representation: it does not include a file header, versioning, checksums, or a serialization standard.