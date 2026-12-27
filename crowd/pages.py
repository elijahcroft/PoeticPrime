"""Shared definition of a page of the daughter book, used by every script here.

The book is OpenAI's own file for the daughter: the model description (meta.json, 2,181 bytes, verbatim
from OpenAI's sampler page) followed by her 638,976 float32 weights (2,555,904 bytes), 2,558,085 bytes in
all. It is cut into pages of 1,024 bytes. Page k becomes the number

    N = (D * 2^32 + c) * 2^M + 1,   D = the bytes 01, k (two bytes) and the page, read as one integer,

where c is an odd counter and M = (bits of D*2^32) // 2 + 8, so 2^M is larger than the cube root of N.
A page is found when some c makes N prime. Its proof is the Brillhart-Lehmer-Selfridge N-1 test
(Theorem 5 with m = 1): one modular power with a base a for which a^((N-1)/2) = -1 mod N, plus a check that
r^2 - 8s is not a perfect square, where (N-1)/2^M = s * 2^(M+1) + r. The check is needed because 2^M lies between
the cube root and the square root of N.
"""
import hashlib
import json
import math
import pathlib

try:  # optional, about ten times faster
    from gmpy2 import mpz
except ImportError:
    mpz = int

HERE = pathlib.Path(__file__).parent
PAGE = 1024
SMALL = [p for p in range(3, 2000) if all(p % q for q in range(2, int(p ** .5) + 1))]


def manifest():
    return json.loads((HERE / "manifest.json").read_text())


def number(k, page, c):
    D = int.from_bytes(bytes([1, k >> 8, k & 255]) + page, "big")
    top = D << 32 | c
    M = (D << 32).bit_length() // 2 + 8
    return (top << M) + 1, top, M


def proven(N, top, M):
    """True only if N = top * 2^M + 1 is proven prime. False: composite or no proof found."""
    if not top & 1:
        return False
    F = 1 << M
    s, r = divmod(top, 2 * F)
    if N >= (F + 1) * (2 * F * F + (r - 1) * F + 1):
        return False
    if s and r * r - 8 * s >= 0 and math.isqrt(r * r - 8 * s) ** 2 == r * r - 8 * s:
        return False
    if any(N % p == 0 for p in SMALL):
        return False
    N = mpz(N)
    for a in SMALL[:40]:
        h = pow(mpz(a), (N - 1) >> 1, N)
        if h == N - 1:
            return True
        if h != 1:
            return False
    return False


def page_bytes(book, k):
    return book[k * PAGE:(k + 1) * PAGE]


def sha(b):
    return hashlib.sha256(b).hexdigest()
