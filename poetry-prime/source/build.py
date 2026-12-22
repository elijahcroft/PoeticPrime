"""Pack a trained model (NAME.json) into one self-contained program, model.py, then model.gz.

Three-value weights are packed five to a byte (3^5 = 243), 15-level weights one per letter.
The program is latin-1 text, so every byte of it can carry weights.
"""
import gzip
import json
import sys

import zopfli.gzip as zg

m = json.load(open(sys.argv[1] + '.json'))
D, NL, H = m['D'], m['NL'], m['H']
keys = ['e'] + [k + str(l) for l in range(NL) for k in 'qkvoab']
BAD = {0, 10, 13, 34, 92}  # NUL, newlines, double quote, backslash
SAFE = [i for i in range(256) if i not in BAD]
tern = m['lev'][keys[1]] == 1
flat = lambda k: [v for r in m['w'][k] for v in r]
E = ''.join(chr(104 + v) for v in flat('e'))
rest = [v for k in keys[1:] for v in flat(k)]
if tern:
    rest += [0] * (-len(rest) % 5)
    W = ''
    for i in range(0, len(rest), 5):
        x = 0
        for v in rest[i:i + 5]:
            x = x * 3 + v + 1
        W += chr(SAFE[x])
    dec = '''T=[i for i in range(256)if i not in(0,10,13,34,92)]
I=iter([ord(c)-104 for c in E]+[T.index(ord(c))//3**j%3-1 for c in W for j in(4,3,2,1,0)])'''
else:
    W = ''.join(chr(104 + v) for v in rest)
    dec = 'I=iter([ord(c)-104 for c in E+W])'
S = '[' + ','.join('%.3g' % m['s'][k] for k in keys) + ']'
src = '''# coding: latin-1
import math,random,sys
E="%s"
W="%s"
S=%s
A=%r
D=%d
%s
def M(s,r,c):return[[next(I)*s for _ in range(c)]for _ in range(r)]
def N(x):
 s=(sum(a*a for a in x)/len(x)+1e-5)**.5
 return[a/s for a in x]
def L(M,x):return[sum(map(float.__mul__,r,x))for r in M]
Z=[M(S[i],r,c)for i,(r,c)in enumerate([(len(A),D)]+%d*[(D,D),(D,D),(D,D),(D,D),(2*D,D),(D,2*D)])]
Z[0]=[N(r)for r in Z[0]]
h=D//%d
def step(t,C):
 x=Z[0][t]
 for l in range(%d):
  q,k,v,o,a,b=Z[1+6*l:7+6*l];y=N(x);Q=L(q,y);K=L(k,y);C[l]=(C[l]+[([N(K[i:i+h])for i in range(0,D,h)],L(v,y))])[-96:];n=len(C[l]);O=[]
  for j in range(D//h):
   u=N(Q[j*h:j*h+h]);p=[2*sum(map(float.__mul__,u,c[0][j]))/h**.5-(n-1-i)/2**(2*j+1)for i,c in enumerate(C[l])];g=max(p);p=[math.exp(e-g)for e in p];g=sum(p)
   O+=[sum(e*c[1][i]for e,c in zip(p,C[l]))/g for i in range(j*h,j*h+h)]
  x=[e+f for e,f in zip(x,L(o,O))]
  x=[e+f for e,f in zip(x,L(b,[max(0.,e)for e in L(a,N(x))]))]
 return[e*%.4g/D**.5 for e in L(Z[0],N(x))]
def write(n=600,heat=.5,seed="\\n\\n"):
 C=[[]for _ in range(%d)]
 for c in seed:z=step(A.index(c),C)
 for _ in range(n):
  g=max(z);t=random.choices(range(len(A)),[math.exp((e-g)/heat)for e in z])[0]
  sys.stdout.write(A[t]);sys.stdout.flush();z=step(t,C)
 print()
if __name__=="__main__":write()
''' % (E, W, S, m['ch'], D, dec, NL, H, NL, m['g'], NL)
b = src.encode('latin-1')
open('model.py', 'wb').write(b)
z = zg.compress(b, numiterations=300)
assert gzip.decompress(z) == b
open('model.gz', 'wb').write(z)
print('program', len(b), 'bytes; gzipped', len(z), 'bytes; expected digits', round((len(z) * 8 + 32) * 1.5 * .30103))
