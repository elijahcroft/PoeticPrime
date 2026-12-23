# app

`search/` is the ready-to-run Windows search. Double-click `primesearch.exe` inside it.
`primesearch-app.zip` is a clean copy of the same folder, for other PCs.

**Not in the public repository:** `prst.exe`, `libgmp-gw1.dll` and the packages for other PCs, because PRST
has no stated license. Without the first two the search can't run from a fresh copy; "How prst.exe was built" below
says where they come from.

## Linux

`linux/` holds the same search for 64-bit Intel and AMD Linux PCs, written in Python with no packages
to install. `python linux/pack.py` builds `primesearch-linux.tar.gz`, a ready-to-run copy with PRST and
the live view. On the Linux PC:

```
tar xzf primesearch-linux.tar.gz
cd primesearch
./start.sh --check    # first time: repeats one test from the first PC and compares the answers
./start.sh            # start or carry on; Ctrl+C stops it
./watch.sh            # live view, in a second terminal
```

Before each start it checks PRST on a known prime and a known non-prime.

## Watching the search

Double-click `Watch the search.bat` (on Linux, run `./watch.sh`) for a live picture of it. Needs Python 3, but no packages and no
internet. It only reads the search's files, so open and close it whenever you like.

- **The map:** each speck is one of the 641,527 candidates. Tested ones are bright stars, and the
  numbered ones are being tested now. The ring around the edge fills up with the chance of having
  found a prime by now.
- **When a test finishes,** the last 64 bits of its remainder unfold as a pattern. A prime would
  leave a single dot.
- **Being tested now** shows the real first and last digits of each number. The progress bars are
  estimated from how long recent tests took.
- **The poem** is unedited writing by the poet hidden in the number, saved in `viewer/verses.json`.

The files are in `viewer/`.

**This job is finished.** It was a 52,304-weight, 4-bit poet trained on Walt Whitman's *Leaves of Grass*.
Its prime turned up on 22 December 2026, on the 1,675th test, and is in [`whitman-ii/`](../whitman-ii/).
Running the search again would only look for a second prime holding the same poet.

**When a search finds one:** `search/FOUND.txt` appears. The number is then a probable prime and
still needs its full proof. For this job, that is `source/finish.py`.

**Before sharing with friends:** PRST's repository states no license, so ask its author,
Pavel Atnashev (github.com/patnashev/prst), before passing on `prst.exe`.

## How prst.exe was built
PRST 15.0.2037 (commit 01a396e) and the libraries in its repository, compiled for Windows with
MinGW-w64 and linked with LLVM. `source/shim.c` supplies a few Microsoft runtime functions, and
`source/fixlib.py` tidies unused symbols in `gwnum64.lib`. It isn't an official build. It gave the
same results as the Linux build on known primes and non-primes.

`source/primesearch.cpp` is the search app. The other files there are the poet, its
training log, and `finish.py`, which rebuilds and proves the prime.
