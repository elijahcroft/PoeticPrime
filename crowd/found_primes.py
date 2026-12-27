"""Writes every found page as its prime, in decimal, one per line: the input for rebuild.py.

Usage: python found_primes.py BOOK.bin [found.json] > primes.txt
(Once the book is full, publish primes.txt: from then on her file can be rebuilt from the primes alone.)
"""
import json
import pathlib
import sys

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)
from pages import HERE, number, page_bytes

book = pathlib.Path(sys.argv[1]).read_bytes()
for f in json.loads(pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "found.json").read_text()):
    print(number(f["page"], page_bytes(book, f["page"]), f["c"])[0])
