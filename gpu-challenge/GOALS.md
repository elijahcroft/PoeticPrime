# The open problem: a faster or cheaper prime test for our numbers

Written on the night of 23 December 2026 for anyone, person or AI, who wants to look for an edge. It stands on
its own: you need nothing else to work on it. Numbers marked "measured" were measured that night on rented
machines. Our working notes and code are not published yet; ask if you want the kernel described below.

## The job

We are searching for one prime of the form

    N = (D * 2^32 + c) * 2^M + 1

- `D` is a fixed block of data (a gzip file read as one big integer), 105 to 150 KB long. It looks random.
- `c` is a 32-bit counter. It is the only thing the search changes.
- `M` is about half the bit length of `D * 2^32`, so the low third of N is zeros followed by a 1. That makes
  N - 1 divisible by a power of 2 above the cube root of N, which is what the final proof of primality needs.
- N has 1.26 to 1.80 million bits (380,000 to 540,000 decimal digits).

Each candidate that survives sieving gets a Fermat test: compute `a^(N-1) mod N`. That is about one modular
squaring per bit of N, so 1.3 to 1.8 million squarings of a number that size, each needing the one before it.
We expect to test 15,000 to 20,000 candidates before a prime turns up. All candidates share `D` and `M` and
differ only in the 32 bits of `c`.

## What a win looks like

More tests per dollar, or a real cut in the work per test. The search splits perfectly across machines, so
speed on one machine matters only through its price.

The number to beat (measured, PRST 15.0 on a rented AMD EPYC 9B45 "Turin" core, AVX-512, $0.03 per
vCPU-hour, both hyperthreads of every core busy):

| Size of D | Bits of N | Squarings per test | One squaring, core to itself | Tests per dollar |
|---|---|---|---|---|
| 105 KB | 1,260,077 | 1,272,104 | 0.315 ms | 158 |
| 135 KB | about 1,620,000 | 1,633,589 | 0.411 ms | 95 |
| 150 KB | about 1,800,000 | 1,813,756 | 0.498 ms | 72 |

A GPU at P dollars an hour ties at `tests per dollar x P` tests an hour: 109 tests an hour at 105 KB for a card
at $0.69 an hour. We would switch for about three times the CPU figure. Close to even, CPUs win, because PRST
is long proven.

## What is already known

1. **How PRST does a step.** For a modulus with no special shape, the gwnum library under PRST uses
   Montgomery reduction in McLaughlin's form: work modulo R = 2^n - 1 (a cyclic transform) and Q = 2^n + 1
   (a negacyclic one). One modular squaring is 4 forward and 3 inverse transforms and 3 carry passes. At 105 KB
   it uses length 2 x 64K with 20 bits per word; at 135 KB 2 x 80K; at 150 KB 2 x 96K. (Read from the gwnum 30.19
   source: `gwsetup_general_mod_giant`, `MMGW_redc5`.) Rule of thumb: a generic step costs 3.5 times one
   special-form squaring of the same length.
2. **The low zeros of N do not help the reduction**, as far as two independent attempts could find. N = 1 mod 2^M
   makes Montgomery quotient digits free in radix 2^M, but it takes three such steps, each needing an M by 2M bit
   product, and the low half of x^2 as well. Best structured variant found: 10 transform units against 7.
3. **Our own GPU kernel**: batched McLaughlin squaring on double-precision FFTs (cuFFT through PyTorch),
   checked bit for bit against exact integers from 845 bits to 1.8 million bits. Round-off error at
   150 KB: 0.003 at 17 bits per digit, 0.013 at 18, 0.059 at 19, 0.215 at 20, so 18 bits is the working choice.
   Measured on a rented RTX 4090 at 150 KB: 11,200 squarings a second in total at a batch of 16 candidates, with
   no gain from larger batches. That is 22 tests an hour: 65 tests per dollar at $0.34 an hour (the cheapest
   4090 price, out of stock that night), 25 at $0.89. It is a kernel only, not a full tester.
4. **A GPU program for this job exists:** `annie` by Yves Gallot (github.com/galloty/annie, MIT licence,
   November 2026). It takes any number as an expression, uses the same McLaughlin scheme on integer transforms
   over 2 to 8 primes of 32 bits, and checks itself with the Gerbicz-Li method. It spends 8 transforms and
   4 carry passes per squaring. By its set-up rule it should choose 6 primes at length 2^14 for 105 KB,
   7 for 135 KB and 8 for 150 KB (read from its source, to be confirmed by a run). First measurement, RTX 4090,
   150 KB, one test at a time: 0.121 ms per squaring, 3 minutes 38 seconds per test, with the card only 74%
   busy. That is 16.5 tests an hour: 49 tests per dollar at $0.34 an hour, 19 at $0.89, against 72 for the CPU.
   So the GPU is roughly level with the CPU per dollar at best. Several tests at once on one card, and a
   data-centre card, were still being measured when this was written.
5. **Ruled out, with reasons:** special-form arithmetic (the modulus carries the whole of D as random bits);
   sharing work between candidates that differ only in `c`; a P-1 factoring attempt before each test (saves
   under 1%).

## Open leads, most promising first

1. **Fuse the last step in annie.** Keep the Q-side square in the transform domain and subtract it pointwise
   before one final inverse, as gwnum does (`gwmulmulsub5`): 7 transforms and 3 carries in place of 8 and 4.
   Expected gain about 12%. One new pointwise kernel.
2. **A triple product in the transform domain.** Compute m = x^2 * N' mod R as one pointwise product X*X*N',
   skipping an inverse, a carry and a forward transform: 5 transforms in place of 7. The R side must then hold a
   triple convolution (about 3b + 2*log2(L) bits per coefficient), so it only pays with exact integer
   transforms and extra primes on that side. Estimated gain about 10% beyond lead 1.
3. **A better integer transform for GPUs.** One transform over p = 2^64 - 2^32 + 1 at length 2^16 with 24-bit
   digits holds a 1,572,864-bit ring, enough up to about 131 KB; lengths 3*2^15 and 5*2^14 exist for more.
   Is that faster on a GPU than several 32-bit primes? Nobody here has measured it.
4. **Filling the card.** One test uses a small transform. How many candidates should run at once on one GPU,
   and does throughput keep rising?
5. **Double precision on data-centre cards**, which do not have the consumer cards' penalty.
6. **Sieving on a GPU.** For each prime p up to about 10^13 or 10^14 we need D mod p and 2^-M mod p. The CPU
   sieve does 2 to 3 microseconds per prime with product and remainder trees. Deeper sieving removes candidates
   before they cost a test.
7. **Anything we have not thought of**: a different exponentiation, a different residue representation, a
   different shape of N that keeps D in the leading bits and still has a proof.

## Rules for any claim

A silent arithmetic error would make the search walk straight past the prime, so:

- Check every squaring routine bit for bit against exact arithmetic (`pow(x, 2, N)` in Python or gmpy2), at
  small sizes and at full size, over many consecutive squarings.
- A full tester needs a running error check (Gerbicz-Li for the pure squarings) and a final residue that can be
  compared with PRST's on the same candidate.
- Report timings as squarings per second per candidate and in total, with the card, its hourly price and the
  batch size, and turn them into tests per dollar with the table above.
- Say what was measured and what is estimated.

## Test numbers

These stand-ins have exactly the form and size of the real candidates and hold no data of ours. Same seed,
same number, so results can be compared.

```python
import numpy as np

def standin(nbytes, seed=1):
    """Returns (D, M). Candidates are N(c) = (((D << 32) + c) << M) + 1."""
    body = np.random.default_rng(seed).integers(0, 256, nbytes - 10, dtype=np.uint8).tobytes()
    D = int.from_bytes(bytes([0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 2, 0xff]) + body, 'big')
    Pbits = (D << 32).bit_length()
    return D, (Pbits // 2 + 40) // 8 * 8

D, M = standin(105000)            # also 135000 and 150000
N = (((D << 32) + 12345) << M) + 1
```

## Not in this repository

The data that goes into the real `D` is private and is not needed for any of this. PRST itself is at
github.com/patnashev/prst; its author publishes builds there.
