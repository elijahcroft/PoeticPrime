"""Checks found pages: rebuilds each number from the official page bytes and the claimed c, and proves it.

Usage: python verify.py BOOK.bin [found.json]          checks every entry, exits 1 if any fails
       python verify.py BOOK.bin --page K --c C        checks one claim (used by the claim workflow)
Never trusts a submitted number, only the counter c.
"""
import json
import pathlib
import sys

from pages import HERE, manifest, number, page_bytes, proven, sha

a = sys.argv[1:]
book = pathlib.Path(a[0]).read_bytes()
m = manifest()
if sha(book) != m["sha256"]["book"]:
    sys.exit("book.bin is not the official book (sha256 differs)")


def check(k, c):
    if not (0 <= k < m["pages"]) or not (0 < c < 1 << 32):
        return False
    N, top, M = number(k, page_bytes(book, k), c)
    return proven(N, top, M)


if "--page" in a:
    k, c = int(a[a.index("--page") + 1]), int(a[a.index("--c") + 1])
    ok = check(k, c)
    print(f"page {k}, c = {c}: {'PROVEN PRIME' if ok else 'REJECTED'}")
    sys.exit(0 if ok else 1)

found = json.loads(pathlib.Path(a[1] if len(a) > 1 else HERE / "found.json").read_text())
bad = [f for f in found if not check(f["page"], f["c"])]
print(f"{len(found) - len(bad)} of {len(found)} pages proven; {m['pages'] - len({f['page'] for f in found})} still to find")
for f in bad:
    print("FAILED:", f)
sys.exit(1 if bad else 0)
