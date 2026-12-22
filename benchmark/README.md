# Benchmarks

Speed tests for the next goal: a prime containing a 260,000-parameter open-weight model, at roughly
470,000 digits.

## Results

Measured on 22 December 2026 with the 4-bit target.

| Program | Machine | Time per step | One full test (estimated) |
|---|---|---|---|
| Custom GMP code | Cloud Xeon, 1 core | 12.8 ms | 5.5 hours |
| PRST | Cloud Xeon, 1 core, 2 tests running | 0.89 ms | 23 minutes |
| PRST | Desktop PC, 4-CPU Linux VM, 4 tests running | 1.86 ms | 48 minutes |

- **Full-test times are calculated, not measured.** They multiply the time per step by the roughly
  1.56 million steps in a test. No test of this size has been run to completion.
- **About 20,000 tests are expected** before a prime is found. This is an average, and assumes
  candidates are first sieved to about 10^13.
- **A 3-bit model would need about half the total work,** at roughly 352,000 digits.

## Files

| File | Contents |
|---|---|
| `gmp-timing.c` | Times one step of the custom GMP code at both target sizes |
| `target-4bit-470k-digits.txt` | Random number the size of the 4-bit target |
| `target-3bit-352k-digits.txt` | Random number the size of the 3-bit target |
| `known-prime-and-composite.txt` | The first prime, followed by a composite number, for checking that a test program gives the right answers |

The target files are random stand-ins of the right size. They do not contain models.

## Reproducing

To build and run the GMP timing (Linux, needs GMP):

```
gcc -O3 -march=native -fopenmp gmp-timing.c -o gmp-timing -lgmp -lm
./gmp-timing
```

The PRST results used version 15.0.2037, built from commit
[`01a396e`](https://github.com/patnashev/prst/commit/01a396ee414f139c63ad93b182cfe639110c3f5d).
The program is not included here. Get it from the
[PRST repository](https://github.com/patnashev/prst).
