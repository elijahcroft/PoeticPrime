# PoeticPrime

**Working language models hidden inside proven prime numbers.**

This repository contains three prime numbers. Write any of them in binary and the result is a valid
gzip file. Unzip it and you get a complete Python program with a small, trained transformer inside.
Run the program and the prime writes text.

**New, December 2026:** a [240,983-digit prime that writes poems in Chinese](https://github.com/elijahcroft/daughter-prime).
It has a repository of its own, and you can [talk to it here](https://elijahcroft.com/prime).

| | [first-prime](first-prime/) | [poetry-prime](poetry-prime/) | [whitman-ii](whitman-ii/) |
|---|---|---|---|
| Writes | Invented first names | Verse in the manner of Walt Whitman | The same, from a bigger poet |
| Size of the prime | 10,247 digits | 26,950 digits | 94,978 digits |
| Model weights | 4,600 | 13,608 | 52,304 |
| Architecture | 1 layer, 2 heads, width 20 | 2 layers, 4 heads, width 28 | 2 layers, 4 heads, width 56 |
| Weight precision | 4-bit (15 levels) | 4-bit (15 levels) | 4-bit (15 levels) |
| Hidden program | 5,605 bytes (2,831 gzipped) | 15,039 bytes (7,454 gzipped) | 53,736 bytes (26,286 gzipped) |
| Status | Proven prime | Proven prime | Proven prime |

All three numbers are *proven* prime by a deterministic theorem, not merely probable primes.

## Quick start

You need Python 3 and nothing else: no packages, no GPU, no downloads.

```
git clone https://github.com/elijahcroft/PoeticPrime.git
cd PoeticPrime
python first-prime/run_prime.py
python poetry-prime/read_poem.py
python whitman-ii/read_poem.py
```

Each run gives different output. Some names from one run of the first prime:

```
jaidonn   chandero   omeki   syran   jackyn   yannah
```

And a few lines from the second:

```
where stame and the be mand mumpleet lover the me or the song in and that the black of the soul,
and the sor the will and the wee that shaps and of the deat a mere t
```

And from the third, which has nearly four times as many weights:

```
peace the lands of the profing the spirit of the peace of the shore the stars of the farthers of the stars and the shrough the artspring the soul,
the lardants the or the stars, the dighting the saves of men and human and kisselves and last and signe,
```

Both poets work one letter at a time. They have picked up Whitman's long lines, rhythm and favorite
words, but not meaning.

To read the program hidden in each number, add `--source`:

```
python first-prime/run_prime.py --source      # prints the program
python poetry-prime/read_poem.py --source     # saves it as hidden_program.py
python whitman-ii/read_poem.py --source
```

## How it works

1. **Train.** A small character-level transformer is trained with its weights restricted to 15
   levels, so each weight fits in one letter of text.
2. **Pack.** The weights and the code that runs them are written as one self-contained Python
   program, which is then compressed with gzip.
3. **Search.** The gzip file, read as one large integer `D`, becomes the leading bytes of a
   candidate:

   ```
   N = (D · 2^32 + c) · 2^M + 1
   ```

   Only the counter `c` changes. Gzip readers stop at the end of the compressed data, so the bytes
   after `D` do not affect the hidden program. A sieve removes candidates with small factors, and
   the rest are tested until one passes.
4. **Prove.** `N − 1` is divisible by `2^M`, and `M` is chosen so that this known factor is larger
   than the cube root of `N`. That is enough for a complete proof using the *N − 1* test of
   Brillhart, Lehmer and Selfridge.

| | first-prime | poetry-prime | whitman-ii |
|---|---|---|---|
| `c` | 9,786 | 6,417 | 9,088,558 |
| `M` | 11,360 | 29,864 | 105,192 |
| Candidates left after sieving | 22,533 of 400,000 | 67,818 of 1,193,220 | 641,527 of about 12.6 million |
| Primality tests run | 516 | 340 | 1,675 |
| Search time | 997 s | 566 s | 8.4 hours |
| Witness used in the proof | 3 | 7 | 5 |

## Check the proof yourself

`finish.py` rebuilds each number from its parts, proves it prime, and confirms that the hidden
program comes back byte for byte. It needs [`gmpy2`](https://pypi.org/project/gmpy2/).

```
pip install gmpy2
cd source
python finish.py
```

Run the same script in `poetry-prime/source` for the second prime, and in `app/source` for the third,
which takes about 12 minutes.

## Repository layout

| Path | Contents |
|---|---|
| [`first-prime/`](first-prime/) | The 10,247-digit prime and the script that runs it |
| [`source/`](source/) | How the first prime was made |
| [`poetry-prime/`](poetry-prime/) | The 26,950-digit prime, the script that runs it, and how it was made |
| [`whitman-ii/`](whitman-ii/) | The 94,978-digit prime and the script that runs it |
| [`benchmark/`](benchmark/) | Speed tests for a much larger prime |
| [`app/`](app/) | The search app for Windows and Linux that found the third prime, its live view, and that prime's parts |
| [`big-model/`](big-model/) | Training script for a 589,824-weight story model, to test a much bigger prime |
| [`NOTES.md`](NOTES.md) | Project log: what was learned, cost estimates and next steps |

## Rebuilding from scratch

These steps rebuild the first prime. Run them inside `source/`, in order. The poetry prime has
[its own instructions](poetry-prime/README.md).

| Step | Script | Purpose | Requires |
|---|---|---|---|
| 1 | `train.py` | Trains the model and writes `m.json` | PyTorch |
| 2 | `build.py` | Packs weights and code into `model.py` and `model.gz` | `zopfli` (optional) |
| 3 | `val.py` | Scores the packed model on 3,204 held-out names | – |
| 4 | `find.c` | Searches for the prime and writes `c.txt` | Linux, GCC, GMP |
| 5 | `finish.py` | Builds the number, proves it prime and writes `prime.txt` | `gmpy2` |

To compile and run the search:

```
gcc -O3 -march=native -fopenmp find.c -o find -lgmp
./find model.gz
```

Retraining the model, or compressing with a different version of `zopfli`, produces a different
`model.gz`. The result is then a different prime, which needs a new search.

## What comes next

The longer goal is a million-digit prime holding a model of about 600,000 weights, big enough for
the list of the 5,000 largest known primes. See [NOTES.md](NOTES.md) for the plan and estimates.

## Background and credits

- The idea of a prime that unzips into a program goes back to Phil Carmody, who in 2001 published a
  1,401-digit prime containing the DeCSS source code. See
  [the PrimePages entry](https://t5k.org/glossary/xpage/Illegal.html).
- The proof method is from J. Brillhart, D. H. Lehmer and J. L. Selfridge, "New primality criteria
  and factorizations of 2^m ± 1", *Mathematics of Computation* 29 (1975), 620–647.
- `source/data/names.txt` is the names dataset from Andrej Karpathy's
  [makemore](https://github.com/karpathy/makemore) (MIT license).
- Both poets are trained on Walt Whitman's *Leaves of Grass*, which is in the public domain,
  using the text from NLTK's Gutenberg corpus.
- The searches for poetry-prime and whitman-ii used [PRST](https://github.com/patnashev/prst) by Pavel Atnashev.

## License

Released under the [MIT License](LICENSE). The names dataset in `source/data/` keeps its own
[MIT license and copyright notice](source/data/LICENSE).

