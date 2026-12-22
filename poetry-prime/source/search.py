"""Find a prime whose leading bytes are model.gz. Usage: python search.py [workers]"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.set_int_max_str_digits(0)
PRST = os.environ.get('PRST', 'prst')
W = int(sys.argv[1]) if len(sys.argv) > 1 else os.cpu_count()
z = open('model.gz', 'rb').read()
D = int.from_bytes(z, 'big') << 32
P = D.bit_length()
M = (P // 2 + 40) // 8 * 8          # trailing zeros: just over a third of the number, enough for a full proof
R = 20 * P                           # far more candidates than should be needed
open('M.txt', 'w').write(str(M))
c = [int(x) for x in subprocess.run(['./sieve', 'model.gz', str(M), str(R), '400000000'], capture_output=True, text=True, check=True).stdout.split()]
print(f'{(P + M) * .30103:.0f} digits, {len(c)} candidates left of {R}', flush=True)
t0 = time.time(); found = []; done = 0
def parse(out, cc):
    i, hit = -1, []
    for l in out.replace('\r', '\n').split('\n'):
        m = re.match(r'(\d+) of (\d+): ', l)
        if m: i = int(m[1]) - 1
        if 'is a probable prime' in l or 'is prime' in l: hit.append(cc[i])
    return hit
def run(cc):
    global done
    if found: return
    d = f'work/{cc[0]}'; os.makedirs(d, exist_ok=True)
    open(d + '/n.txt', 'w').write(''.join(f'{D + k}*2^{M}+1\n' for k in cc))
    out = subprocess.run([PRST, '-batch', 'n.txt', '-fermat', '-t', '1'], cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    assert 'Batch of' in out, out[-400:]
    done += len(cc); hit = parse(out, cc)
    if hit:
        found.append(hit[0]); open('c.txt', 'w').write(f'{hit[0]} {M}\n')
        print('PROBABLE PRIME at c =', hit[0], flush=True)
    if done % 100 < len(cc) or hit: print(f'{done} tests, {time.time() - t0:.0f}s', flush=True)
B = 10
with ThreadPoolExecutor(W) as ex: list(ex.map(run, [c[i:i + B] for i in range(0, len(c), B)]))
print('finished', bool(found))
