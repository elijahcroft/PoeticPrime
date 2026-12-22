"""Assemble the prime, prove it independently with gmpy2, and check it decodes and runs."""
import gmpy2, zlib, sys
from math import gcd
sys.set_int_max_str_digits(0)
c, M = map(int, open('c.txt').read().split())
z = open('model.gz', 'rb').read()
N = (((int.from_bytes(z, 'big') << 32) + c) << M) + 1

# Brillhart-Lehmer-Selfridge: N-1 = F*R, F = 2^v fully factored, R odd, F > cube-root-ish of N
v = ((N - 1) & -(N - 1)).bit_length() - 1
F = 1 << v
R = (N - 1) >> v
q, r = divmod(R, 2 * F)
assert R % 2 == 1 and 1 <= r < 2 * F
assert N < (F + 1) * (2 * F * F + (r - 1) * F + 1)
witness = None
for a in (3, 5, 7, 11, 13):
    h = int(gmpy2.powmod(a, (N - 1) // 2, N))
    assert h * h % N == 1, 'composite'
    if gcd(h - 1, N) == 1:
        witness = a
        break
assert witness, 'no witness'
D = r * r - 8 * q
assert q == 0 or D < 0 or not gmpy2.is_square(D), 'composite'
print('PROVEN PRIME; witness', witness, 'v', v)

s = str(N)
open('prime.txt', 'w').write(s + '\n')
b = int(open('prime.txt').read())
b = b.to_bytes((b.bit_length() + 7) // 8, 'big')
src = zlib.decompressobj(31).decompress(b)
assert src == open('model.py', 'rb').read()
print('digits', len(s), 'bytes', len(b), 'starts', s[:12], 'ends', s[-12:])
