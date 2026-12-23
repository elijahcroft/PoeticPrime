"""Assemble the prime, prove it independently of PRST, and check the hidden program is intact."""
import gmpy2, sys, zlib
from math import gcd
sys.set_int_max_str_digits(0)
c, M = map(int, open('c.txt').read().split())
z = open('model.gz', 'rb').read()
N = (((int.from_bytes(z, 'big') << 32) + c) << M) + 1
# Brillhart-Lehmer-Selfridge: N-1 = F*R with F = 2^v, R odd, F above the cube root of N
v = ((N - 1) & -(N - 1)).bit_length() - 1
F, R = 1 << v, (N - 1) >> v
q, r = divmod(R, 2 * F)
assert R % 2 == 1 and 1 <= r < 2 * F and N < (F + 1) * (2 * F * F + (r - 1) * F + 1)
for a in (3, 5, 7, 11, 13, 17):
    if gmpy2.jacobi(a, N) != -1: continue  # a prime would give h = 1 here, which proves nothing
    h = int(gmpy2.powmod(a, (N - 1) // 2, N))
    assert h * h % N == 1, 'composite'
    if gcd(h - 1, N) == 1: break
else: sys.exit('no witness')
d = r * r - 8 * q
assert q == 0 or d < 0 or not gmpy2.is_square(d), 'composite'
s = str(N); open('prime.txt', 'w').write(s + '\n')
b = int(open('prime.txt').read()); b = b.to_bytes((b.bit_length() + 7) // 8, 'big')
assert zlib.decompressobj(31).decompress(b) == open('model.py', 'rb').read()
print('PROVEN PRIME, witness', a, '-', len(s), 'digits, starts', s[:12], 'ends', s[-12:])
