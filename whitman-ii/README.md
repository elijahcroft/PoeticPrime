# whitman-ii

A proven 94,978-digit prime number, stored in [`prime.txt`](prime.txt), that contains a poet: a
52,304-weight, 4-bit transformer trained on Walt Whitman's *Leaves of Grass*. It has nearly four
times as many weights as the poet in [poetry-prime](../poetry-prime/).

```
python read_poem.py            # writes something different each time
python read_poem.py --source   # saves the hidden program as hidden_program.py
```

Python 3 is the only requirement. The [main README](../README.md) explains how a prime can hold a
program and how it is proven prime.

The start of one run, unedited:

```
peace the lands of the profing the spirit of the peace of the shore the stars of the farthers of the stars and the shrough the artspring the soul,
the lardants the or the stars, the dighting the saves of men and human and kisselves and last and signe,
the side of whispers of swar the intering stands,
```

## The number

```
N = (D · 2^32 + 9088558) · 2^105192 + 1
```

`D` is the gzip file [`model.gz`](../app/source/model.gz), read as one large integer.

- **Sieve:** 641,527 candidates were left after removing those with a prime factor below 4 billion.
- **Search:** the prime turned up on the 1,675th test, 8.4 hours after the start, on one home PC (Intel
  i5-12600KF, nine tests at a time). The average for a number this size is about 5,559 tests, and
  about one search in four finishes this early.
- **Proof:** the *N − 1* test of Brillhart, Lehmer and Selfridge, carried out twice by separate
  programs: `finish.py` with GMP (witness 5), and a JavaScript version with its own arithmetic (witness 7).

## The model

- Two transformer layers with four attention heads and a width of 56
- Works one character at a time, using a 38-character alphabet (lowercase letters, basic
  punctuation, space and newline)
- Looks back over the previous 96 characters
- Every weight is one of 15 levels

| Poet | Weights | Loss on the same 3,000 held-out characters (lower is better) |
|---|---|---|
| poetry-prime | 13,608 | 1.949 |
| **whitman-ii** | 52,304 | **1.765** |

## Checking the proof

The parts are in [`app/source/`](../app/source/). With [`gmpy2`](https://pypi.org/project/gmpy2/)
installed, run `python finish.py` there. It takes about 12 minutes, rebuilds the number, proves it
prime and checks that the hidden program comes back byte for byte.

The search used [PRST](https://github.com/patnashev/prst) by Pavel Atnashev, run by the search app in
[`app/`](../app/).
