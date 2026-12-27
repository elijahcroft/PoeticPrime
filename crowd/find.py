"""Finds pages on this computer: the backstop that guarantees the book gets finished.

Usage: python find.py BOOK.bin [--from K] [--count N] [--workers W]
Works pages from the END of the book downwards by default (visitors get random pages), skips pages already
in found.json, and appends each page it finds to found.json. Install gmpy2 (pip install gmpy2): with it a page
takes about 2 minutes of one core; without it, pure Python, about 25.
"""
import json
import multiprocessing as mp
import pathlib
import random
import sys
import time

from pages import HERE, PAGE, SMALL, number, proven

SIEVE = [p for p in range(3, 1 << 16, 2) if all(p % q for q in SMALL if q * q <= p)]


def search(args):
    k, page = args
    rng = random.Random()
    while True:
        base = rng.randrange(1, 1 << 31) | 1            # odd start; the window holds odd c only
        n0, top0, M = number(k, page, 0)
        D32 = top0                                       # D * 2^32
        alive = bytearray([1]) * 32768                   # c = base + 2i
        for p in SIEVE:
            t = pow(2, M, p)
            if t == 0:
                continue
            # N(c) = (D32 + c) * t + 1 = 0 mod p  <=>  c = -1/t - D32 mod p
            c0 = (-pow(t, -1, p) - D32) % p
            # c = base + 2i = c0 mod p  <=> i = (c0 - base) / 2 mod p
            i0 = (c0 - base) * pow(2, -1, p) % p
            alive[i0::p] = bytes(len(range(i0, 32768, p)))
        tests = 0
        for i in range(32768):
            if alive[i]:
                c = base + 2 * i
                N, top, M = number(k, page, c)
                tests += 1
                if proven(N, top, M):
                    return k, c, tests


def main():
    a = sys.argv[1:]
    book = pathlib.Path(a[0]).read_bytes()
    opt = lambda n, d: int(a[a.index(n) + 1]) if n in a else d
    pages = -(-len(book) // PAGE)
    start, count, workers = opt("--from", pages - 1), opt("--count", 10), opt("--workers", mp.cpu_count())
    fj = HERE / "found.json"
    found = json.loads(fj.read_text()) if fj.exists() else []
    done = {f["page"] for f in found}
    todo = [k for k in range(start, -1, -1) if k not in done][:count]
    t0 = time.time()
    with mp.Pool(workers) as pool:
        for k, c, tests in pool.imap_unordered(search, [(k, book[k * PAGE:(k + 1) * PAGE]) for k in todo]):
            found.append({"page": k, "c": c, "by": "ej (seed)"})
            found.sort(key=lambda f: f["page"])
            fj.write_text(json.dumps(found, indent=0) + "\n")
            print(f"page {k}: c = {c} after {tests} tests, {time.time() - t0:.0f} s so far", flush=True)


if __name__ == "__main__":
    main()
