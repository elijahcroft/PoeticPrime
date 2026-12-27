"""Records a claimed page in found.json after proving it. First valid claim for a page wins.

Usage: python claim.py BOOK.bin --page K --c C --by NAME          (an email claim, run by the author)
       python claim.py BOOK.bin --issue                            (in the GitHub workflow: reads ISSUE_BODY, ISSUE_USER)
Prints one line (never an @mention) for the reply and exits 0 if found.json changed, 2 if the page was already found, 1 if rejected.
"""
import json
import os
import pathlib
import re
import sys

from pages import HERE, manifest, number, page_bytes, proven, sha

a = sys.argv[1:]
book = pathlib.Path(a[0]).read_bytes()
m = manifest()
assert sha(book) == m["sha256"]["book"], "book.bin is not the official book"
if "--issue" in a:
    body, by, issue = os.environ.get("ISSUE_BODY", "")[:2000], os.environ["ISSUE_USER"], int(os.environ["ISSUE_NUMBER"])
    pg = re.search(r"^\s*page\s*:\s*(\d{1,6})\s*$", body, re.I | re.M)
    cc = re.search(r"^\s*c\s*:\s*(\d{1,12})\s*$", body, re.I | re.M)
    if not (pg and cc):
        print("I couldn't find a page number and a c in this issue. Please use the button on the page, which fills them in.")
        sys.exit(1)
    k, c = int(pg.group(1)), int(cc.group(1))
else:
    k, c, by = int(a[a.index("--page") + 1]), int(a[a.index("--c") + 1]), a[a.index("--by") + 1]
    issue = 10 ** 9                                  # email claims rank after any GitHub claim already recorded

fj = HERE / "found.json"
found = json.loads(fj.read_text()) if fj.exists() else []
if not (0 <= k < m["pages"] and 0 < c < 1 << 32) or not proven(*number(k, page_bytes(book, k), c)):
    print(f"Page {k} with c = {c} is not a proven prime, so it can't be recorded. Please copy the numbers again.")
    sys.exit(1)
for f in found:
    if f["page"] == k:
        if f.get("issue", 0) <= issue:               # the earliest claim wins, however the runs finish
            print(f"Page {k} checks out, but {f['by']} claimed it first. Every unfound page is still open: find another!")
            sys.exit(2)
        found.remove(f)
        if f.get("issue", 10 ** 9) < 10 ** 9:       # tell the later claim, recorded a moment ago, that it lost the race
            (HERE / "replaced.txt").write_text(f"{f['issue']}\nPage {k} went to an earlier claim, issue #{issue}, which was "
                                               "checked at the same moment. Sorry! Every unfound page is still open: find another!\n")
        break
found.append({"page": k, "c": c, "by": by, "issue": issue})
found.sort(key=lambda f: f["page"])
fj.write_text(json.dumps(found, indent=0) + "\n")
print(f"Proven and recorded: page {k} is yours, {by}. {len(found):,} of {m['pages']:,} pages found.")
