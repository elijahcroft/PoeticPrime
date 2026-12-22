import json,gzip,zlib,math
try:
    import zopfli.gzip as zg
except ImportError: zg=None
m=json.load(open('m.json'))
# weights -7..7 -> letters a..o
order='epqkvoabh'
W=''.join(chr(104+v) for k in order for r in m['w'][k] for v in r)
sc=[float('%.3g'%m['s'][k]) for k in order]
src='''import math,random,sys
W="%s"
S=%s
I=iter(W)
E,P,Q,K,V,O,A,B,U=[[[(ord(next(I))-104)*s for _ in range(c)]for _ in range(r)]for s,r,c in zip(S,[27,16,20,20,20,20,40,20,27],[20]*7+[40,20])]
def L(M,x):return[sum(a*b for a,b in zip(r,x))for r in M]
def N(x):
 s=(sum(a*a for a in x)/20+1e-5)**.5
 return[a/s for a in x]
def F(z):
 m=max(z);z=[math.exp(a-m)for a in z];s=sum(z);return[a/s for a in z]
def step(t,C):
 x=[a+b for a,b in zip(E[t],P[len(C)])];y=N(x);q=L(Q,y);C.append((L(K,y),L(V,y)));o=[]
 for h in(0,10):
  a=F([sum(q[i]*k[i]for i in range(h,h+10))/10**.5 for k,v in C])
  o+=[sum(w*v[i]for w,(k,v)in zip(a,C))for i in range(h,h+10)]
 x=[a+b for a,b in zip(x,L(O,o))]
 x=[a+b for a,b in zip(x,L(B,[max(0,a)for a in L(A,N(x))]))]
 return F(L(U,N(x)))
def name():
 t=0;C=[];s=""
 while len(C)<16:
  t=random.choices(range(27),step(t,C))[0]
  if t<1:break
  s+=chr(96+t)
 return s
if __name__=="__main__":
 for _ in range(20):print(name())
'''%(W,str(sc).replace(' ',''))
open('model.py','w').write(src)
b=src.encode()
z=zg.compress(b,numiterations=200) if zg else gzip.compress(b,9,mtime=0)
assert gzip.decompress(z)==b
open('model.gz','wb').write(z);print(len(b),len(z),z[:12].hex())
from collections import Counter
c=Counter(W);print('entropy bytes',-sum(v*math.log2(v/len(W)) for v in c.values())/8)
