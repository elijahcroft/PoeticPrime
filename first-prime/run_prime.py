"""Turn the prime back into a language model and run it.

Usage: python run_prime.py            (needs prime.txt in the same folder)
       python run_prime.py --source   (print the program hidden in the prime)

No packages needed. The prime, written as bytes, is a gzip file holding a
Python program with a 4,600-parameter transformer's trained weights inside.
"""
import pathlib
import sys
import zlib

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)  # Python caps int parsing at 4,300 digits by default

prime = int(pathlib.Path(__file__).with_name("prime.txt").read_text())
data = prime.to_bytes((prime.bit_length() + 7) // 8, "big")
source = zlib.decompressobj(31).decompress(data).decode()  # 31 = gzip; ignores trailing bytes

if "--source" in sys.argv:
    print(source)
else:
    exec(source, {"__name__": "__main__"})
