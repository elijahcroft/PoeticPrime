"""Builds the daughter book from OpenAI's sampler page, checks it, and writes the pages for the website.

Usage: python make_book.py SAMPLER.html OUTDIR
  SAMPLER.html  OpenAI's page, saved from
                https://cdn.openai.com/ctf-cdn/daughter-poetry-sampler/ee89db84-2c67-4b71-8e74-06f09fb077b5/index.html
  OUTDIR        where book.bin and pages/NN.bin (64 pages each) are written for the join page

manifest.json (next to this script) records the hashes, so a different download is refused.
"""
import base64
import json
import pathlib
import re
import sys

from pages import HERE, PAGE, sha

html = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
out = pathlib.Path(sys.argv[2])
end = html.index("const packed")
start = html.index("{", html.rindex("const meta", 0, end))
meta, length = json.JSONDecoder().raw_decode(html, start)
length -= start
meta_bytes = html[start:start + length].encode()
weights = base64.b64decode(re.search(r"const packed = '([A-Za-z0-9+/=]+)'", html).group(1))
assert len(weights) == 4 * sum(r * c for _, (r, c) in meta["weights"])
book = meta_bytes + weights

info = {
    "what": "OpenAI's daughter model (EIM1 report, Dec 2026), step 400, exactly as embedded in OpenAI's sampler page: "
            "meta.json followed by float32 weights, cut into pages of 1,024 bytes",
    "source": "https://cdn.openai.com/ctf-cdn/daughter-poetry-sampler/ee89db84-2c67-4b71-8e74-06f09fb077b5/index.html",
    "meta_bytes": len(meta_bytes), "weight_bytes": len(weights), "book_bytes": len(book),
    "values": len(weights) // 4, "page_bytes": PAGE, "pages": -(-len(book) // PAGE), "pages_per_file": 64,
    "sha256": {"book": sha(book), "meta": sha(meta_bytes), "weights": sha(weights)},
    "page_sha256": [sha(book[k * PAGE:(k + 1) * PAGE]) for k in range(-(-len(book) // PAGE))],
}
mf = HERE / "manifest.json"
if mf.exists():
    old = json.loads(mf.read_text())
    if old["sha256"] != info["sha256"]:
        sys.exit("This download differs from the one the manifest was made from. Refusing.")
mf.write_text(json.dumps(info, indent=1) + "\n")

(out / "pages").mkdir(parents=True, exist_ok=True)
(out / "book.bin").write_bytes(book)
(out / "info.json").write_text(json.dumps({k: v for k, v in info.items() if k != "page_sha256"}, indent=1) + "\n")
per = PAGE * info["pages_per_file"]
for i in range(0, len(book), per):
    (out / "pages" / f"{i // per:02d}.bin").write_bytes(book[i:i + per])
print(f"{info['pages']} pages, book {len(book):,} bytes, sha256 {info['sha256']['book']}")
