# The daughter book: her original weights in 2,499 proven primes

OpenAI's daughter model, exactly as OpenAI's own sampler page loads her: the model description
(`meta.json`, 2,181 bytes) followed by 638,976 float32 weights, 2,558,085 bytes in all
(sha256 of the weights `c5eec640…6142`). The book is cut into 2,499 pages of 1,024 bytes, and each page
becomes its own proven prime, found in volunteers' browsers.

Page *k* becomes `N = (D · 2^32 + c) · 2^M + 1`, where `D` is the byte 01, *k* as two bytes, then the page;
`M = bits(D · 2^32) // 2 + 8`; and `c` is an odd counter. Since `2^M` exceeds the cube root of `N`, one modular
power plus a perfect-square check proves it (Brillhart–Lehmer–Selfridge, Theorem 5 with m = 1). A page is about 3,700 digits.

| File | Does |
|---|---|
| `pages.py` | The shared definition: building `N` and proving it |
| `make_book.py` | Builds the book from OpenAI's page, checks its hash, writes the pages for the site |
| `join/` | The page at `/prime/join/`: picks an unfound page and searches it in Web Workers |
| `claim.py` | Proves a claimed page and records it in `found.json`; first claim wins |
| `workflow/claim-page.yml` | GitHub workflow for the results repository: claims arrive as issues |
| `verify.py` | Re-proves every entry in `found.json` |
| `find.py` | The backstop: finds pages on one PC (use gmpy2) |
| `found_primes.py`, `rebuild.py` | Writes the primes, and rebuilds her exact file from the primes alone |

Speed, measured: headless Chromium, about 0.9 s per try per core, about 434 tries per page on average, so
1 to 4 minutes on a 4-core laptop. With gmpy2 on one cloud core, about 0.15–0.33 s per try.
