"""Turn the prime back into a small poet and let it write.

Usage: python read_poem.py            (needs prime.txt in the same folder)
       python read_poem.py --source   (save the program hidden in the prime as hidden_program.py)

No packages needed. The prime, written as bytes, is a gzip file holding a Python
program with a 52,304-weight model trained on Walt Whitman's Leaves of Grass.
"""
import pathlib
import sys
import zlib

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)  # Python caps int parsing at 4,300 digits by default

here = pathlib.Path(__file__).parent
prime = int((here / "prime.txt").read_text())
data = prime.to_bytes((prime.bit_length() + 7) // 8, "big")
program = zlib.decompressobj(31).decompress(data)  # 31 = gzip; ignores trailing bytes

if "--source" in sys.argv:
    (here / "hidden_program.py").write_bytes(program)
    print("Saved hidden_program.py")
else:
    exec(program, {"__name__": "__main__"})
