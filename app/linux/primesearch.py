#!/usr/bin/env python3
"""The prime search for Linux. It does the same job as primesearch.exe and keeps the same files.

  python3 primesearch.py            use all but one processor core
  python3 primesearch.py -n 2       run 2 tests at a time (cooler and quieter)
  python3 primesearch.py --check    repeat a test the Windows PC has done and compare the answers

    N = (P + c) * 2^M + 1     P and M are fixed by the job; c is the candidate.

job.txt         line 1: title   line 2: M   line 3: expected number of tests   line 4: P (decimal)
candidates.txt  one c per line (survivors of the sieve)

Every PC works through the candidates in its own random order, so several can share a job with very
little overlap. Press Ctrl+C to stop; it carries on from there next time. Needs Python 3, no packages.
"""
import argparse
import ctypes
import os
import pathlib
import platform
import random
import re
import signal
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
LINUX = sys.platform.startswith('linux')
KNOWN_REMAINDER = '2A521BB335E95FD3'                # of the second number in known.txt, which isn't prime
CHECK = (4914601, '93747490D838E8B9')               # a full-size test done on the first PC
stopping = False


def say(text, end='\n'):
    try:
        print(text, end=end, flush=True)
    except OSError:                                 # the terminal has been closed
        pass


def ask_to_stop(*_):
    global stopping
    stopping = True


def physical_cores():
    try:
        cores = {f.read_text() for f in pathlib.Path('/sys/devices/system/cpu').glob('cpu[0-9]*/topology/thread_siblings_list')}
    except OSError:
        cores = ()
    return len(cores) or max(1, (os.cpu_count() or 2) // 2)


def span(seconds):
    if seconds < 5400:
        return f'{seconds / 60:.0f} minutes'
    return f'{seconds / 3600:.1f} hours' if seconds < 172800 else f'{seconds / 86400:.1f} days'


def verdict(folder):
    """'PRIME', the 64-bit remainder of a number that isn't prime, or None if the test didn't finish."""
    try:
        text = (folder / 'result.txt').read_text()
    except OSError:
        return None
    if 'is a probable prime' in text or 'is prime' in text:
        return 'PRIME'
    left = re.search(r'RES64: ([0-9A-F]{16})', text)
    return left and left[1]


class Tester:
    def __init__(self, prst):
        self.prst = str(prst)
        self.libc = ctypes.CDLL(None) if LINUX else None

    def in_child(self):
        os.setpgid(0, 0)                            # Ctrl+C reaches us first, and we stop the tests tidily
        self.libc.prctl(1, signal.SIGTERM)          # if we vanish, the test stops too

    def start(self, folder):
        extra = {'preexec_fn': self.in_child} if LINUX else {}
        return subprocess.Popen([self.prst, '-batch', 'n.txt', '-fermat', '-t', '1'], cwd=folder, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **extra)

    @staticmethod
    def stop(tests):
        for t in tests:
            if t.poll() is None:
                t.terminate()                       # PRST saves its progress on the way out
        for t in tests:
            try:
                t.wait(20)
            except subprocess.TimeoutExpired:
                t.kill()

    def one(self, folder, number):
        clear(folder)
        (folder / 'n.txt').write_text(number + '\n')
        test = self.start(folder)
        while test.poll() is None and not stopping:
            time.sleep(0.2)
        self.stop([test])
        return verdict(folder)


def clear(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for f in folder.iterdir():
        if f.is_file():
            f.unlink()


class Slot:
    def __init__(self, folder):
        self.folder, self.test, self.c, self.began, self.fails = folder, None, None, 0, 0


def main():
    a = argparse.ArgumentParser(description='Search for the prime.')
    a.add_argument('-n', type=int, help='how many tests to run at a time')
    a.add_argument('--check', action='store_true', help='repeat a known full-size test and compare')
    a.add_argument('--limit', type=int, default=0, help='stop after this many tests')
    a.add_argument('--folder', type=pathlib.Path, default=HERE, help=argparse.SUPPRESS)
    a.add_argument('--prst', type=pathlib.Path, default=HERE / 'prst', help=argparse.SUPPRESS)
    a = a.parse_args()
    here = a.folder.resolve()
    for name in ('SIGINT', 'SIGTERM', 'SIGHUP'):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), ask_to_stop)

    if platform.machine().lower() not in ('x86_64', 'amd64'):
        sys.exit(f'This needs a 64-bit Intel or AMD processor. This one is {platform.machine()}.')
    if not a.prst.is_file():
        sys.exit(f'{a.prst} is missing.')
    if LINUX:
        import fcntl
        lock = open(here / 'search.lock', 'w')      # held until we exit
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit('The search is already running.')
        if not os.access(a.prst, os.X_OK):
            a.prst.chmod(0o755)
        os.nice(19)                                 # give way to everything else
        try:
            pathlib.Path('/proc/self/autogroup').write_text('19')
        except OSError:
            pass

    title, m, expected, p = (here / 'job.txt').read_text().split('\n')[:4]
    title, m, expected = title.strip(), int(m), max(1.0, float(expected))
    if hasattr(sys, 'set_int_max_str_digits'):
        sys.set_int_max_str_digits(0)
    p = int(p)
    found, results, work = here / 'FOUND.txt', here / 'results.csv', here / 'work'
    if found.exists():
        say('This job is already finished:\n\n' + found.read_text())
        return
    tester = Tester(a.prst.resolve())

    known = (HERE / 'known.txt').read_text().split()
    if [tester.one(work / 'test', k) for k in known] != ['PRIME', KNOWN_REMAINDER]:
        sys.exit('' if stopping else 'PRST gave a wrong answer on a number we already know, so the search has not started.')
    say('PRST gives the right answers on a known prime and a known non-prime.')
    if a.check:
        c, want = CHECK
        say('Repeating a full-size test from the first PC. This takes a few minutes...')
        t0, got = time.time(), tester.one(work / 'test', f'{p + c}*2^{m}+1')
        if not stopping:
            say(f'{"They match" if got == want else "THEY DO NOT MATCH"}: {got} here, {want} there ({time.time() - t0:.0f} seconds).')
        return

    candidates = [int(c) for c in (here / 'candidates.txt').read_text().split()]
    order = here / 'order.txt'
    if not order.exists():
        order.write_text(f'{random.SystemRandom().getrandbits(32)}\n')
    random.Random(int(order.read_text())).shuffle(candidates)
    known_c = set(candidates)

    done, busy = set(), 0.0
    if results.exists():
        for line in results.read_text().split('\n')[1:]:
            part = line.split(',')
            if len(part) == 4:
                done.add(int(part[0]))
                busy += float(part[2])
    else:
        results.write_text('candidate,result,seconds,finished\n')

    cores = physical_cores()
    n = max(1, min(256, a.n or cores - 1))
    say(f'\n{title}\nOn average a prime takes about {expected:,.0f} tests, but it is pure luck.')
    say(f'Running {n} tests at a time (this PC has {cores} cores), at low priority.')
    say('Press Ctrl+C to stop. It picks up where it left off next time.\n')
    if done:
        say(f'Welcome back: {len(done):,} tests already done here.')

    slots = [Slot(work / str(i)) for i in range(n)]
    taken, queue, session, start = set(), iter(candidates), 0, time.time()

    def launch(s):
        s.test, s.began = tester.start(s.folder), time.time()

    def fill(s):
        c = next((c for c in queue if c not in done and c not in taken), None)
        if c is None:
            return
        taken.add(c)
        clear(s.folder)
        s.c, s.fails = c, 0
        (s.folder / 'n.txt').write_text(f'{p + c}*2^{m}+1\n')
        (s.folder / 'c.txt').write_text(f'{c}\n')
        launch(s)

    pid = here / 'running.pid'                      # tells the live view that the search is on
    pid.write_text(str(os.getpid()))
    try:
        for s in slots:                             # half-finished tests first
            try:
                c = int((s.folder / 'c.txt').read_text())
            except (OSError, ValueError):
                continue
            if c in known_c and c not in done and c not in taken:
                taken.add(c)
                s.c = c
                launch(s)
        for s in slots:
            if not s.test:
                fill(s)
        while not stopping:
            time.sleep(0.5)
            for s in slots:
                if not s.test or s.test.poll() is None or stopping:
                    continue
                seconds, answer = time.time() - s.began, verdict(s.folder)
                if not answer:                      # crashed or was interrupted: try the same number again
                    s.fails += 1
                    if s.fails > 5:
                        raise SystemExit('\nPRST keeps stopping early. See the work folder.')
                    launch(s)
                    continue
                when = time.strftime('%Y-%m-%d %H:%M:%S')
                with open(results, 'a') as f:
                    f.write(f'{s.c},{answer},{seconds:.3f},{when}\n')
                done.add(s.c)
                busy += seconds
                session += 1
                if answer == 'PRIME':
                    text = (f'{title}\nPrime found with candidate c = {s.c}\nN = (P + {s.c}) * 2^{m} + 1\n'
                            f'Found {when} after {len(done)} tests on this PC.\n'
                            'This is a probable prime until it has been proved. Send this file back.\n')
                    found.write_text(text)
                    say(f'\n\n*** FOUND ONE! ***\n\n{text}\a')
                    return
                if a.limit and session >= a.limit:
                    say(f'\nStopped after {session} tests, as asked.')
                    return
                s.test = None
                fill(s)
            if not any(s.test for s in slots):
                say('\nEvery candidate in this job has been tested.')
                return
            up = span(time.time() - start)
            if session:
                each = busy / len(done)
                say(f'\r{len(done):,} tests done | {each:.0f} s per test | average wait for a prime: {span(expected * each / n)} | running {up}      ', end='')
            else:
                say(f'\rFirst tests running... {up}      ', end='')
        say('\nStopping and saving...')
    finally:
        tester.stop([s.test for s in slots if s.test])
        pid.unlink()


if __name__ == '__main__':
    main()
