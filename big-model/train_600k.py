"""
Train a ~590,000-weight language model on your GPU at 4 bits per weight, to see whether a model
that size is good enough to be worth a prime.

  python train_600k.py                   downloads ~200 MB of TinyStories, then trains
  python train_600k.py --quick           a short smoke test (a few minutes)
  python train_600k.py --data poems.txt  train on your own text file instead
  python train_600k.py --steps 40000     train longer

Everything it makes goes in the out/ folder next to this script:
  samples.txt       what the model writes as it trains (read this to judge it)
  model_4bit.json   the 4-bit weights, which are what would go in the prime
  tokenizer.json    its vocabulary
  checkpoint.pt     the full training state

Press Ctrl+C at any time to stop early. It still saves what it has.
Needs: PyTorch with CUDA, and numpy.
"""
import argparse
import json
import math
import os
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
HF = 'https://huggingface.co/datasets/roneneldan/TinyStories/resolve/main/'
EOT = '<|endoftext|>'


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument('--data', help='your own text file instead of TinyStories')
    p.add_argument('--mb', type=int, default=200, help='MB of TinyStories to download')
    p.add_argument('--steps', type=int, default=20000)
    p.add_argument('--batch', type=int, default=128)
    p.add_argument('--ctx', type=int, default=256)
    p.add_argument('--vocab', type=int, default=1536)
    p.add_argument('--dim', type=int, default=96)
    p.add_argument('--layers', type=int, default=4)
    p.add_argument('--heads', type=int, default=4)
    p.add_argument('--lr', type=float, default=3e-3)
    p.add_argument('--quick', action='store_true', help='short smoke test')
    p.add_argument('--cpu', action='store_true', help='allow running without a GPU (very slow)')
    a = p.parse_args()
    if a.quick:
        a.mb, a.steps, a.batch = min(a.mb, 20), 600, 32
    return a


# ---------------------------------------------------------------- data

def download(name, path, limit):
    if os.path.exists(path):
        return
    print(f'Downloading {limit / 1e6:.0f} MB of {name} from Hugging Face...', flush=True)
    req = urllib.request.Request(HF + name, headers={'Range': f'bytes=0-{limit - 1}', 'User-Agent': 'primesearch'})
    got = bytearray()
    with urllib.request.urlopen(req, timeout=60) as r:
        while len(got) < limit:
            b = r.read(min(1 << 20, limit - len(got)))
            if not b:
                break
            got += b
            print(f'\r  {len(got) / 1e6:.0f} MB', end='', flush=True)
    t = got.decode('utf-8', 'ignore')
    if EOT in t:
        t = t[:t.rfind(EOT) + len(EOT)]          # drop the half story at the end
    with open(path + '.part', 'w', encoding='utf-8') as f:
        f.write(t)
    os.replace(path + '.part', path)
    print()


def load_text(a):
    if a.data:
        text = open(a.data, encoding='utf-8', errors='ignore').read()
        cut = int(len(text) * 0.98)
        return os.path.splitext(os.path.basename(a.data))[0], text[:cut], text[cut:]
    tag = f'tinystories{a.mb}'
    d = os.path.join(HERE, 'data', tag)
    os.makedirs(d, exist_ok=True)
    download('TinyStoriesV2-GPT4-train.txt', os.path.join(d, 'train.txt'), a.mb * 1_000_000)
    download('TinyStoriesV2-GPT4-valid.txt', os.path.join(d, 'valid.txt'), 4_000_000)
    rd = lambda n: open(os.path.join(d, n), encoding='utf-8').read()
    return tag, rd('train.txt'), rd('valid.txt')


PAT = re.compile(r" ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+(?!\S)|\s+")


class BPE:
    """A small byte-level tokenizer. Ids 0-255 are raw bytes, then one id per learned merge, then EOT."""
    def __init__(self, merges):
        self.merges = [tuple(m) for m in merges]
        self.rank = {p: 256 + i for i, p in enumerate(self.merges)}
        self.eot = 256 + len(self.merges)
        self.bytes = [bytes([i]) for i in range(256)]
        for x, y in self.merges:
            self.bytes.append(self.bytes[x] + self.bytes[y])
        self.bytes.append(b'')
        self.cache = {}

    @classmethod
    def train(cls, text, vocab):
        cnt = Counter()
        text = text.replace(EOT, '\n')
        for i in range(0, len(text), 1 << 20):
            cnt.update(PAT.findall(text[i:i + (1 << 20)]))
        words, freq = [list(w.encode('utf-8')) for w in cnt], list(cnt.values())
        pairs, where = Counter(), defaultdict(set)
        for wi, w in enumerate(words):
            for p in zip(w, w[1:]):
                pairs[p] += freq[wi]
                where[p].add(wi)
        merges = []
        while len(merges) < vocab - 257 and pairs:
            p = max(pairs, key=pairs.get)
            if pairs[p] < 2:
                break
            new = 256 + len(merges)
            merges.append(p)
            touched = set()
            for wi in where.pop(p, ()):
                w, f = words[wi], freq[wi]
                for q in zip(w, w[1:]):
                    pairs[q] -= f
                    touched.add(q)
                nw, j = [], 0
                while j < len(w):
                    if j + 1 < len(w) and w[j] == p[0] and w[j + 1] == p[1]:
                        nw.append(new)
                        j += 2
                    else:
                        nw.append(w[j])
                        j += 1
                words[wi] = nw
                for q in zip(nw, nw[1:]):
                    pairs[q] += f
                    where[q].add(wi)
                    touched.add(q)
            for q in touched:
                if pairs[q] <= 0:
                    del pairs[q]
            pairs.pop(p, None)
        return cls(merges)

    def word(self, w):
        ids = self.cache.get(w)
        if ids is None:
            ids = list(w.encode('utf-8'))
            while len(ids) > 1:
                r, i = min((self.rank.get(q, 1 << 30), i) for i, q in enumerate(zip(ids, ids[1:])))
                if r == 1 << 30:
                    break
                q, nw, j = (ids[i], ids[i + 1]), [], 0
                while j < len(ids):
                    if j + 1 < len(ids) and (ids[j], ids[j + 1]) == q:
                        nw.append(r)
                        j += 2
                    else:
                        nw.append(ids[j])
                        j += 1
                ids = nw
            if len(self.cache) < 2_000_000:
                self.cache[w] = ids
        return ids

    def encode(self, text):
        out = []
        for k, part in enumerate(text.split(EOT)):
            if k:
                out.append(self.eot)
            for w in PAT.findall(part):
                out += self.word(w)
        return out

    def decode(self, ids):
        return b''.join(self.bytes[i] for i in ids).decode('utf-8', 'replace')

    def save(self, path):
        with open(path, 'w') as f:
            json.dump({'type': 'byte-level BPE', 'eot': EOT, 'merges': self.merges}, f)

    @classmethod
    def load(cls, path):
        return cls(json.load(open(path))['merges'])


def get_tokenizer(a, folder, text):
    path = os.path.join(folder, f'tokenizer{a.vocab}.json')
    if os.path.exists(path):
        return BPE.load(path)
    print('Building a vocabulary (a minute or two)...', flush=True)
    tok = BPE.train(text[:30_000_000], a.vocab)
    tok.save(path)
    return tok


def encode(tok, text, path):
    if os.path.exists(path):
        return np.fromfile(path, dtype=np.uint16)
    print(f'Encoding {len(text) / 1e6:.0f} MB of text (a few minutes the first time)...', flush=True)
    ids, step = [], 2_000_000
    i = 0
    while i < len(text):                              # cut at story or line ends so no word is split
        j = min(len(text), i + step)
        if j < len(text):
            k = text.find(EOT, j)
            j = k + len(EOT) if 0 <= k < j + 100_000 else (text.find('\n', j) + 1 or len(text))
        ids.append(np.array(tok.encode(text[i:j]), dtype=np.uint16))
        i = j
        print(f'\r  {i / len(text):.0%}', end='', flush=True)
    print()
    arr = np.concatenate(ids)
    arr.tofile(path)
    return arr


# ---------------------------------------------------------------- model

def rms(x):
    return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-5)


class QW(nn.Module):
    """A weight matrix that can switch to 4 bits: 15 levels (-7..7) times one scale per row."""
    def __init__(self, rows, cols, std):
        super().__init__()
        self.w = nn.Parameter(torch.randn(rows, cols) * std)

    def scale(self):
        return (self.w.abs().mean(1, keepdim=True) * 0.52).clamp_min(1e-8).detach()

    def forward(self, quant):
        if not quant:
            return self.w
        s = self.scale()
        x = (self.w / s).clamp(-7, 7)
        return (x + (x.round() - x).detach()) * s   # round going forward, pass gradients straight through

    def ints(self):
        return (self.w / self.scale()).round().clamp(-7, 7).to(torch.int8)


class Model(nn.Module):
    def __init__(self, a):
        super().__init__()
        d, H, L = a.dim, a.heads, a.layers
        self.d, self.H = d, H
        self.emb = QW(a.vocab, d, d ** -0.5)
        out_std = d ** -0.5 / math.sqrt(2 * L)
        self.blocks = nn.ModuleList(nn.ModuleList([
            QW(d, d, d ** -0.5), QW(d, d, d ** -0.5), QW(d, d, d ** -0.5), QW(d, d, out_std),
            QW(4 * d, d, d ** -0.5), QW(d, 4 * d, out_std)]) for _ in range(L))
        self.g = nn.Parameter(torch.tensor(1.0))
        # ALiBi: each head prefers recent tokens at its own rate, so no position weights are needed
        i = torch.arange(a.ctx)
        dist = (i[None, :] - i[:, None]).float()
        slopes = torch.tensor([2.0 ** (-8 * (h + 1) / H) for h in range(H)])
        bias = (slopes[:, None, None] * dist).masked_fill(dist > 0, float('-inf'))
        self.register_buffer('bias', bias, persistent=False)

    def mats(self):
        yield 'emb', self.emb
        for l, blk in enumerate(self.blocks):
            for n, m in zip('qkvoab', blk):
                yield f'{n}{l}', m

    def forward(self, X, quant):
        B, T = X.shape
        d, H = self.d, self.H
        E = self.emb(quant)
        x = E[X]
        sp = lambda z: z.view(B, T, H, d // H).transpose(1, 2)
        for blk in self.blocks:
            q, k, v, o, a, b = (m(quant) for m in blk)
            y = rms(x)
            att = F.scaled_dot_product_attention(sp(y @ q.T), sp(y @ k.T), sp(y @ v.T),
                                                 attn_mask=self.bias[:, :T, :T].to(y.dtype))
            x = x + att.transpose(1, 2).reshape(B, T, d) @ o.T
            x = x + F.gelu(rms(x) @ a.T) @ b.T
        return (rms(x) @ E.T) * self.g


# ---------------------------------------------------------------- helpers

@torch.no_grad()
def evaluate(model, val, a, quant, dev):
    model.eval()
    n = min(100 * a.batch, (len(val) - 1) // a.ctx)
    X = val[:n * a.ctx].view(n, a.ctx).long()
    Y = val[1:n * a.ctx + 1].view(n, a.ctx).long()
    tot = 0.0
    for i in range(0, n, a.batch):
        with torch.autocast(dev, dtype=torch.bfloat16, enabled=dev == 'cuda'):
            lg = model(X[i:i + a.batch], quant)
        tot += F.cross_entropy(lg.float().reshape(-1, lg.shape[-1]), Y[i:i + a.batch].reshape(-1), reduction='sum').item()
    model.train()
    return tot / (n * a.ctx)


@torch.no_grad()
def write(model, tok, a, quant, dev, prompt, n=200, heat=0.8):
    model.eval()
    ids = tok.encode(prompt)
    eot = tok.eot
    for _ in range(n):
        x = torch.tensor([ids[-a.ctx:]], device=dev)
        with torch.autocast(dev, dtype=torch.bfloat16, enabled=dev == 'cuda'):
            lg = model(x, quant)[0, -1].float()
        t = torch.multinomial(F.softmax(lg / heat, -1), 1).item()
        if t == eot:
            break
        ids.append(t)
    model.train()
    return tok.decode(ids)


def estimate(model):
    """Rough prime size from the weights' entropy (gzip gets close to it), and a rough search time
    scaled from the 52K-weight poet's measured 18.3 hours for 94,978 digits on Elijah's PC."""
    bits = rows = 0
    for _, m in model.mats():
        c = torch.bincount(m.ints().flatten().long() + 7, minlength=15).double()
        p = c[c > 0] / c.sum()
        bits += float(-(p * p.log2()).sum() * c.sum())
        rows += m.w.shape[0]
    payload = bits / 8 + rows * 2 + 9000          # weights + per-row scales + program and vocabulary
    digits = payload * 8 * 1.5 * math.log10(2)    # a third of the prime is zeros, for the proof
    hours = 18.3 * (digits / 94978) ** 3.1
    return bits / 8, digits, hours


def span(h):
    return f'{h:.0f} hours' if h < 72 else f'{h / 24:.0f} days' if h < 24 * 400 else f'{h / 8766:.1f} years'


def export(model, tok, a, info):
    os.makedirs(OUT, exist_ok=True)
    tok.save(os.path.join(OUT, 'tokenizer.json'))
    W = {n: m.ints().tolist() for n, m in model.mats()}
    S = {n: [round(float(s), 6) for s in m.scale().flatten()] for n, m in model.mats()}
    cfg = {k: getattr(a, k) for k in ('vocab', 'dim', 'layers', 'heads', 'ctx')}
    with open(os.path.join(OUT, 'model_4bit.json'), 'w') as f:
        json.dump({'config': cfg, 'g': float(model.g), 'scales': S, 'weights': W, 'info': info}, f)
    torch.save({'model': model.state_dict(), 'config': cfg, 'info': info}, os.path.join(OUT, 'checkpoint.pt'))


# ---------------------------------------------------------------- main

def main():
    a = get_args()
    torch.manual_seed(0)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    if dev == 'cpu' and not (a.cpu or a.quick):
        sys.exit('PyTorch can\'t see a GPU. Install the CUDA version:\n'
                 '  pip install torch --index-url https://download.pytorch.org/whl/cu126\n'
                 '(or add --cpu to run anyway, very slowly)')
    print('Using', torch.cuda.get_device_name(0) if dev == 'cuda' else 'the CPU (slow)')
    torch.backends.cuda.matmul.allow_tf32 = True

    tag, train_text, val_text = load_text(a)
    folder = os.path.join(HERE, 'data', tag)
    os.makedirs(folder, exist_ok=True)
    tok = get_tokenizer(a, folder, train_text)
    tr = encode(tok, train_text, os.path.join(folder, f'train{a.vocab}.bin'))
    va = encode(tok, val_text, os.path.join(folder, f'valid{a.vocab}.bin'))
    del train_text, val_text
    tr = torch.from_numpy(tr.astype(np.int16)).to(dev)
    va = torch.from_numpy(va.astype(np.int16)).to(dev)
    prompt = 'Once upon a time' if tag.startswith('tinystories') else tok.decode(tr[:8].long().tolist())

    model = Model(a).to(dev)
    n_w = sum(m.w.numel() for _, m in model.mats())
    print(f'{n_w:,} weights. {len(tr) / 1e6:.0f}M training tokens. {a.steps:,} steps of {a.batch} x {a.ctx} tokens.')
    print('Training at full precision first, then switching to 4 bits for the last 60%.\n')

    decay = [m.w for _, m in model.mats()]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': 0.01}, {'params': [model.g], 'weight_decay': 0}],
                            lr=a.lr, betas=(0.9, 0.95))
    warm, q_at = min(300, a.steps // 10), int(a.steps * 0.4)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / warm) * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * i / a.steps))))
    off = torch.arange(a.ctx + 1, device=dev)
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, 'samples.txt'), 'a', encoding='utf-8')
    log.write(f'\n===== new run, {time.ctime()}, {n_w:,} weights, data: {tag} =====\n')

    t0, step, quant = time.time(), 0, False
    try:
        for step in range(a.steps):
            if step == q_at:
                quant = True
                print('\n-- switching to 4-bit weights (expect the loss to jump, then recover) --')
            ix = torch.randint(0, len(tr) - a.ctx - 1, (a.batch,), device=dev)
            b = tr[ix[:, None] + off].long()
            with torch.autocast(dev, dtype=torch.bfloat16, enabled=dev == 'cuda'):
                lg = model(b[:, :-1], quant)
            loss = F.cross_entropy(lg.float().reshape(-1, lg.shape[-1]), b[:, 1:].reshape(-1))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            if step % 100 == 99:
                el = time.time() - t0
                print(f'\rstep {step + 1:,}/{a.steps:,}  loss {loss.item():.3f}  '
                      f'{(step + 1) * a.batch * a.ctx / el / 1e3:.0f}K tokens/s  '
                      f'about {(a.steps - step - 1) * el / (step + 1) / 60:.0f} min left   ', end='', flush=True)
            if (step + 1) % 2000 == 0 or step + 1 == a.steps:
                v = evaluate(model, va, a, quant, dev)
                s = write(model, tok, a, quant, dev, prompt)
                head = f'step {step + 1:,} ({"4-bit" if quant else "full precision"}), held-out loss {v:.3f}'
                print(f'\n\n{head}\n{s}\n')
                log.write(f'\n--- {head} ---\n{s}\n')
                log.flush()
    except KeyboardInterrupt:
        print('\n\nStopping early and saving...')

    vf, vq = evaluate(model, va, a, False, dev), evaluate(model, va, a, True, dev)
    wbytes, digits, hours = estimate(model)
    info = {'weights': n_w, 'steps_done': step + 1, 'held_out_loss_full': vf, 'held_out_loss_4bit': vq,
            'weight_entropy_bytes': round(wbytes), 'est_prime_digits': round(digits), 'est_search_hours_one_pc': round(hours)}
    samples = [write(model, tok, a, True, dev, prompt, n=250) for _ in range(3)]
    log.write('\n--- final 4-bit samples ---\n' + '\n\n'.join(samples) + '\n')
    log.write(json.dumps(info) + '\n')
    log.close()
    export(model, tok, a, info)
    print('\n'.join(['', '=' * 70, 'FINAL SAMPLES (4-bit, what the prime would hold):', ''] + [s + '\n' for s in samples]))
    print(f'Held-out loss: {vf:.3f} at full precision, {vq:.3f} at 4 bits.')
    print(f'Rough prime size: {digits:,.0f} digits. Rough search on one PC like yours: {span(hours)}.')
    print(f'Everything is saved in {OUT}')


if __name__ == '__main__':
    main()
