#!/bin/sh
# Starts the search and keeps the laptop from going to sleep while it runs.
cd "$(dirname "$0")" || exit 1
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --what=idle:sleep true 2>/dev/null; then
  exec systemd-inhibit --what=idle:sleep --who="Prime search" --why="Searching for a prime" python3 search/primesearch.py "$@"
fi
exec python3 search/primesearch.py "$@"
