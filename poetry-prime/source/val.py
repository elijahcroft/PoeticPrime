import math,model
t=open('whitman.txt').read();v=t[int(.95*len(t)):][20000:23000]
C=[[] for _ in range(2)];s=0;z=None
for i,c in enumerate(v):
    k=model.A.index(c)
    if i>0:
        g=max(z);s-=z[k]-g-math.log(sum(math.exp(e-g) for e in z))
    z=model.step(k,C)
print('packed model, held-out loss',s/(len(v)-1))
