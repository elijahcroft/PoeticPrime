#!/bin/sh
# Opens the live view of the search. It closes itself a few minutes after its window does.
cd "$(dirname "$0")" || exit 1
nohup python3 viewer/viewer.py >/dev/null 2>&1 &
