"""A live window onto the prime search. Open it with "Watch the search.bat", or watch.sh on Linux.

It only reads the search's files and never writes to them, so it can be opened and closed at any
time. The page is served to this PC only (127.0.0.1) and nothing uses the internet. It stops by
itself a few minutes after its window is closed. Needs Python 3 and no packages.
"""
import argparse
import ctypes
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = pathlib.Path(__file__).resolve().parent
IDLE_LIMIT = 300  # seconds without a page asking for news (hidden windows only ask once a minute)


class Search:
    def __init__(self, folder):
        self.dir = folder
        title, m, expected, p = (folder / 'job.txt').read_text().split('\n')[:4]
        self.title, self.m, self.expected = title.strip(), int(m), float(expected)
        # The numbers are N = (P + c) * 2^M + 1. Keep what the page needs to show their real first and last digits.
        if hasattr(sys, 'set_int_max_str_digits'):
            sys.set_int_max_str_digits(0)
        p = int(p)
        n = p << self.m
        size = int(math.log10(n >> (n.bit_length() - 900)) + (n.bit_length() - 900) * math.log10(2)) + 1
        self.digits, self.head = size, str(n // 10 ** (size - 5))
        self.tail = [str(p % 10 ** 10), str(pow(2, self.m, 10 ** 10))]
        self.candidates = (folder / 'candidates.txt').read_bytes()
        numbers = self.candidates.split()
        self.total, self.largest = len(numbers), int(numbers[-1])
        self.results, self.read_to = [], 0
        self.app_started, self.was_running = 0, False
        self.lock = threading.Lock()

    def new_results(self):
        path = self.dir / 'results.csv'
        if not path.exists():
            return
        if path.stat().st_size < self.read_to:  # the file was replaced: start over
            self.results, self.read_to = [], 0
        with open(path, 'rb') as f:
            f.seek(self.read_to)
            data = f.read()
        data = data[:data.rfind(b'\n') + 1]  # leave a half-written line for next time
        self.read_to += len(data)
        for line in data.decode().split('\n'):
            part = line.strip().split(',')
            if len(part) == 4 and part[0].isdigit():
                self.results.append([int(part[0]), part[1], round(float(part[2]), 1), part[3]])

    def running(self):
        if os.name != 'nt':  # the Linux search leaves its process number in a file
            try:
                note = self.dir / 'running.pid'
                self.app_started = note.stat().st_mtime
                return b'primesearch.py' in pathlib.Path('/proc', note.read_text().strip(), 'cmdline').read_bytes()
            except OSError:
                return False
        kernel = ctypes.windll.kernel32
        kernel.OpenMutexW.restype = ctypes.c_void_p
        handle = kernel.OpenMutexW(0x00100000, False, 'primesearch-one-at-a-time')
        if handle:
            kernel.CloseHandle(ctypes.c_void_p(handle))
        if handle and not self.was_running:  # a resumed test keeps its old file date, so note the restart
            ask = "[DateTimeOffset]::new((Get-Process primesearch | Select -First 1).StartTime).ToUnixTimeSeconds()"
            try:
                self.app_started = float(subprocess.run(['powershell', '-NoProfile', '-Command', ask], capture_output=True,
                                                        text=True, timeout=20, creationflags=0x08000000).stdout)
            except (ValueError, subprocess.SubprocessError):
                self.app_started = 0
        self.was_running = bool(handle)
        return self.was_running

    def active(self):
        done = {r[0] for r in self.results[-200:]}
        tests = []
        for folder in sorted((self.dir / 'work').glob('*'), key=lambda f: (len(f.name), f.name)):
            try:
                c = int((folder / 'c.txt').read_text())
                began = (folder / 'c.txt').stat().st_mtime
            except (OSError, ValueError):  # being replaced at this very moment
                continue
            if c not in done:
                tests.append([int(folder.name) + 1, c, max(began, self.app_started)])
        return tests

    def state(self, since):
        with self.lock:
            self.new_results()
            found = self.dir / 'FOUND.txt'
            running = self.running()
            since = since if since <= len(self.results) else 0
            return {'title': self.title, 'digits': self.digits, 'expected': self.expected, 'total': self.total,
                    'largest': self.largest, 'head': self.head, 'tail': self.tail, 'now': time.time(), 'running': running,
                    'found': found.read_text() if found.exists() else None,
                    'active': self.active() if running and not found.exists() else [], 'since': since, 'results': self.results[since:]}


class Page(BaseHTTPRequestHandler):
    search = None
    last_seen = time.time()

    def do_GET(self):
        Page.last_seen = time.time()
        url = urlparse(self.path)
        if url.path == '/':
            self.reply((HERE / 'index.html').read_bytes(), 'text/html; charset=utf-8')
        elif url.path == '/state':
            since = parse_qs(url.query).get('since', ['0'])[0]
            self.reply(json.dumps(self.search.state(int(since) if since.isdigit() else 0)).encode(), 'application/json')
        elif url.path == '/candidates':
            self.reply(self.search.candidates, 'text/plain')
        elif url.path == '/verses':
            self.reply((HERE / 'verses.json').read_bytes(), 'application/json')
        else:
            self.send_error(404)

    def reply(self, body, kind):
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def open_window(url):
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser'):
        if os.name != 'nt' and shutil.which(name):
            subprocess.Popen([name, '--app=' + url, '--window-size=1280,860'], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    for base in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'):
        for name in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
            exe = pathlib.Path(os.environ.get(base, '')) / name
            if exe.is_file():
                subprocess.Popen([str(exe), '--app=' + url, '--window-size=1280,860'])
                return
    webbrowser.open(url)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--folder', type=pathlib.Path, default=HERE.parent / 'search')
    a.add_argument('--port', type=int, default=8733)
    a.add_argument('--no-window', action='store_true')
    a = a.parse_args()
    url = f'http://127.0.0.1:{a.port}/'
    try:
        server = ThreadingHTTPServer(('127.0.0.1', a.port), Page, bind_and_activate=False)
        server.allow_reuse_address = os.name != 'nt'  # on Windows, reuse would let two copies share the port
        server.server_bind()
        server.server_activate()
    except OSError:  # already open: show another window onto the same view
        urllib.request.urlopen(url + 'state', timeout=10).close()
        if not a.no_window:
            open_window(url)
        return
    Page.search = Search(a.folder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if not a.no_window:
        open_window(url)
    while time.time() - Page.last_seen < IDLE_LIMIT:
        time.sleep(5)


if __name__ == '__main__':
    sys.exit(main())
