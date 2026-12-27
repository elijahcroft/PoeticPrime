"""Rebuilds OpenAI's daughter file, byte for byte, from the primes alone.

Usage: python rebuild.py primes.txt OUTDIR
  primes.txt  proven primes in decimal, one per line, any order (python found_primes.py writes it)
Writes meta.json and weights.f32 (float32, little-endian) and checks each against OpenAI's hash.
With only some pages, it still rebuilds and checks meta.json once pages 0-2 are present.
"""
import hashlib
import pathlib
import sys

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)
from pages import manifest, proven


def decode(N):
    """A page prime -> (page number, the page's bytes). Uses nothing but N."""
    M = ((N - 1) & -(N - 1)).bit_length() - 1         # the power of 2 dividing N - 1
    D = ((N - 1) >> M) >> 32
    raw = D.to_bytes((D.bit_length() + 7) // 8, "big")
    if len(raw) < 3 or raw[0] != 1 or not proven(N, (N - 1) >> M, M):
        raise ValueError("not a proven prime page of the daughter book")
    return raw[1] << 8 | raw[2], raw[3:]


if __name__ == "__main__":
    m = manifest()
    pages = {}
    for i, t in enumerate(pathlib.Path(sys.argv[1]).read_text().split(), 1):
        try:
            k, page = decode(int(t))
        except ValueError as e:
            sys.exit(f"line {i}: {e}")
        pages[k] = page
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    have = 0
    while have in pages:
        have += 1
    book = b"".join(pages[k] for k in range(have))
    meta = book[:m["meta_bytes"]]
    if len(meta) == m["meta_bytes"]:
        assert hashlib.sha256(meta).hexdigest() == m["sha256"]["meta"], "meta.json does not match OpenAI's"
        (out / "meta.json").write_bytes(meta)
        print("meta.json rebuilt; matches OpenAI's hash.")
    missing = m["pages"] - len(pages)
    if missing:
        sys.exit(f"{len(pages):,} of {m['pages']:,} pages present; {missing:,} still to find before her weights can be rebuilt.")
    weights = book[m["meta_bytes"]:]
    assert hashlib.sha256(weights).hexdigest() == m["sha256"]["weights"], "weights do not match OpenAI's"
    (out / "weights.f32").write_bytes(weights)
    print(f"Rebuilt OpenAI's daughter: {len(weights) // 4:,} weights; sha256 {m['sha256']['weights']} matches.")
