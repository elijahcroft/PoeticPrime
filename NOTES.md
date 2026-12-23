# Project notes

Last updated 23 December 2026. What has been done, what was learned, and what comes next.
If you start a new chat with Claude about this project, paste or attach this file first.

## What this is

An art and math project: working language models hidden inside proven prime numbers, in the spirit
of Phil Carmody's 2001 DeCSS prime. The "illegal prime" is the inspiration only. Nothing here is
secret, private or restricted: every model is trained by us on public-domain or openly licensed
text, and the search runs only on computers whose owners chose to run it.

The idea behind it: a prime can't be edited. Change one digit and it is no longer the same mind,
and almost certainly no longer prime.

## Done

| What | Details | Where |
|---|---|---|
| First prime | 10,247 digits, proven. 4,600-weight model that invents names | `first-prime/` |
| Poetry prime | 26,950 digits, proven. 13,608-weight Whitman poet | `poetry-prime/` |
| Whitman II | 94,978 digits, proven. 52,304-weight Whitman poet | `whitman-ii/`, parts in `app/source/` |
| Windows search app | Double-click, resumes after closing, random order so PCs can share a job | `app/` |
| Linux search | Same job, same files. Tested on Windows with a known prime; not yet run on Linux | `app/linux/`, packed as `app/primesearch-linux.tar.gz` |
| Live view of the search | Star map, the numbers being tested, and the poet's own lines. Reads files only | `app/Watch the search.bat`, `app/viewer/` |
| PRST for Windows | Cross-compiled from PRST 15.0.2037; matches the Linux build exactly | `app/search/prst.exe` |
| Speed tests | PRST against my own code, cloud and home PC | `benchmark/` |
| Big model test | Training script for a 589,824-weight story model on the RTX 3050 | `big-model/` |

## Whitman II: found and proven

- A 52,304-weight, 4-bit, character-level model trained on *Leaves of Grass*. It scores 1.765 on the
  3,000-character held-out sample where the poetry prime's model scores 1.949 (lower is better).
- `N = (D · 2^32 + 9088558) · 2^105192 + 1`, where `D` is `app/source/model.gz`. 94,978 digits.
- Searched on Elijah's PC (i5-12600KF, 9 tests at a time) on 22 Dec 2026 from 12:07 to 20:32.
  It took 1,675 tests where 5,559 was the average. About one search in four is that lucky.
- Tests took about 62–70 seconds when the PC was free and 163 on average, because other programs were
  often busy. The search runs at low priority on purpose, so it waits for them.
- Proven on 23 Dec 2026 by two separate programs: `app/source/finish.py` (gmpy2, witness 5) and a
  JavaScript check with its own arithmetic (witness 7). `finish.py` takes about 12 minutes.
- Base 3 can't prove this number, so `finish.py` now skips bases that can't work before the slow step.

## What we learned

**Search speed**
- PRST is about 14 times faster than my own GMP code at 470,000 digits.
- Doubling the number of digits costs about 10 times more: twice as many candidates, each about
  five times slower. Measured with my code: 6,000 digits in 3 minutes, 12,000 in 36, 24,000 in 6 hours.
- So doubling the model's weights costs about 9 times more. Hardware alone can't fit anything large.

**Model format**
- 4-bit weights beat three-value weights (−1, 0, +1) in the same space, in one small test
  (held-out loss 1.913 against 1.977). Use 4-bit unless a bigger test says otherwise.
- Compression barely helps: trained weights look almost random (4 bits came down to about 3.8).

**GPUs**
- An RTX 3050 would roughly match the i5's processor at this, so a GPU program isn't worth writing
  for it. Gaming cards are slow at the 64-bit math big-number multiplication needs.
- A rented RTX 4090 might do the work of 20–60 cloud CPU cores. Reliable ones were $0.31–0.47 an hour
  on Vast.ai in December 2026. No existing GPU program handles numbers of this form: PRPLL and
  similar only test Mersenne numbers. We would have to write one.

**Making primes bigger**
- Padding with zeros makes the prime bigger but not cheaper per digit, so a bigger prime should
  hold a bigger model, not more zeros.
- The record primes (like 2^136279841 − 1) are fast to test because of their special shape, which
  leaves no room for data. That trick can't carry a model.

**Famous models**
- GPT-3's weights are not public.
- GPT-2 small (124 million weights) is public, but one prime would take millions of GPU-years even
  heavily compressed. It would fit as a "book" of about 62,000 small primes, or by training a tiny
  model to imitate it (distillation).

**The "daughter" model**
- On 20 December 2026 OpenAI reported that agents on its internal EIM1 model trained a
  600,000-weight model on their own poetry and called it their "daughter". Its weights are not public.
- She is almost exactly the right size for a million-digit prime.
- A stand-in pretending to be her would make the piece feel like a trick. Rehearse with something
  plain, and if her weights never come out, make an original model instead.

## Size and cost estimates

Rough averages from measured speeds. Luck can make any of these three times longer.

| Model | What it could do | One PC like Elijah's | 30 PCs nonstop | Rented CPUs |
|---|---|---|---|---|
| 52K (done) | Whitman-ish babble | ~12–18 hours (took 8.4) | – | – |
| 260K | Shaky little stories | ~5 months | ~1 week | ~$130 |
| 600K | Simple, mostly readable stories | ~6 years | ~3 months | ~$1,800 |
| 1.2M | A bit better | ~60 years | ~2 years | ~$16,000 |

Volunteers turn PCs off, so expect about a third of the nonstop speed from friends.
Skipping the full proof saves about a third of the cost but the number is then only a probable
prime and can't go on the Top 5000 list. A 600K model would make that list (the cutoff was about
957,600 digits in December 2026, and rising).

## Next steps

1. **Train the big model** with `big-model/run_training.bat` on the RTX 3050. Read
   `big-model/out/samples.txt` and decide whether 590,000 weights at 4 bits writes well enough.
   If not, try `--steps 40000` before changing the model's shape.
2. **Write a packer for the big model**: one pure-Python program holding the 4-bit weights and the
   tokenizer, gzipped, with its exact size measured. The current `build.py` only handles the
   character-level poets. Expect it to write slowly in pure Python, perhaps a word or two a second.
3. **Ask Pavel Atnashev**, PRST's author (github.com/patnashev/prst), for permission to share
   `prst.exe` and the Windows build, before giving the app to anyone else.
4. **Ask the PrimePages editors** whether they would list a proven prime of this form:
   `k · 2^n + 1` with `k` larger than `2^n`, proven by the Brillhart–Lehmer–Selfridge N − 1 test.
5. **Decide how to pay for the big search**: friends' PCs, rented CPUs, or both, with a firm
   spending cap. Only write a GPU program if several 4080 or 4090-class cards are on offer, and test
   it on a rented 4090 for a few dollars first.
6. **Get ready for friends**: a short explanation, a simple progress page, and a way for each
   person to report results. The app's random order already lets PCs share a job without a server.
7. **Watch for OpenAI's full EIM1 report.** Use the daughter's weights only if OpenAI releases them
   under a license that allows it. Decide first whether making her permanent is the point of the
   piece or a reason not to. If they never come out, train an original model, for example on
   writing by you and your friends.

## Limits to respect

None of this project runs into a safety limit, and nothing here needs to get around one. The limits
that matter are about other people's rights, and the project is stronger for keeping them:

- **PRST has no stated license.** Don't publish or share `prst.exe`, `prst-linux.gz`,
  `primesearch-app.zip` or `primesearch-linux.tar.gz` until its author agrees. They are in `.gitignore`.
- **Only put a model in a prime if its license allows it.** Check the TinyStories dataset's license
  before publishing a model trained on it.
- **Volunteers should know what the app does**: it uses the processor flat out at low priority,
  raises heat and power use, keeps the PC awake and doesn't use the internet.
- **Someone else's model goes in only if its owner released it.** That includes the daughter.
