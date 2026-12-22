# poetry-prime

A proven 26,950-digit prime number, stored in [`prime.txt`](prime.txt), that contains a small poet:
a 13,608-weight, 4-bit transformer trained on Walt Whitman's *Leaves of Grass*.

```
python read_poem.py            # writes something different each time
python read_poem.py --source   # saves the hidden program as hidden_program.py
```

Python 3 is the only requirement. The [main README](../README.md) explains how a prime can hold a
program and how it is proven prime.

## The model

- Two transformer layers with four attention heads and a width of 28
- Works one character at a time, using a 38-character alphabet (lowercase letters, basic
  punctuation, space and newline)
- Looks back over the previous 96 characters
- Every weight is one of 15 levels

## Rebuilding it

Run these inside `source/`, in order.

| Step | Command | Purpose | Requires |
|---|---|---|---|
| 1 | `python prepare.py` | Cleans the text. Optional, since the result, `whitman.txt`, is included | `whitman-leaves.txt` from NLTK's Gutenberg corpus |
| 2 | `python train.py four 28 7 15000` | Trains the 4-bit model and writes `four.json` | PyTorch |
| 3 | `python build.py four` | Packs weights and code into `model.py` and `model.gz` | `zopfli` |
| 4 | `python val.py` | Checks the packed model on a 3,000-character sample of held-out text | – |
| 5 | `python search.py` | Finds the prime and writes `c.txt` | Linux, GCC, GMP, [PRST](https://github.com/patnashev/prst) |
| 6 | `python finish.py` | Builds the number, proves it prime and writes `prime.txt` | `gmpy2` |

Before step 5, compile the sieve and set `PRST` to the location of the PRST program:

```
gcc -O3 -march=native -fopenmp sieve.c -o sieve -lgmp
export PRST=/path/to/prst
```

Retraining, or using a different version of `zopfli`, changes `model.gz` and so needs a new search.

## Fewer precise weights, or more coarse ones?

A prime of a given size can hold a small number of 4-bit weights or a larger number of three-value
weights (−1, 0, +1). Both were trained to take up about the same space:

| Model | Weights | Weight data | Held-out loss (lower is better) |
|---|---|---|---|
| **4-bit** (used in the prime) | 13,608 | 6,464 bytes | **1.913** |
| Three-value | 32,648 | 6,651 bytes | 1.977 |

The 4-bit model did better. This compares a single training run of each, so treat it as an
indication rather than a firm result. To train the three-value model, run
`python train.py tern 44 1 15000`.

## Note

This is an independent project. It is not affiliated with OpenAI, and the model here is unrelated to
the "daughter" poetry model reported in connection with OpenAI's EIM1 agents.
