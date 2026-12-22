import torch,torch.nn.functional as F,math,json,time,sys
name,D,LV,steps=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])  # LV: 1=ternary, 7=15 levels
torch.manual_seed(0);torch.set_num_threads(1)
txt=open('whitman.txt').read();ch=sorted(set(txt));V=len(ch);ix={c:i for i,c in enumerate(ch)}
d=torch.tensor([ix[c] for c in txt]);n=int(.95*len(d));tr,va=d[:n],d[n:]
H=4;NL=2;T=96;B=48
S={'e':(V,D)}
for l in range(NL):
    for k in 'qkvo':S[k+str(l)]=(D,D)
    S['a'+str(l)]=(2*D,D);S['b'+str(l)]=(D,2*D)
W={k:torch.nn.Parameter(torch.randn(s)*s[1]**-.5) for k,s in S.items()}
lev={k:(7 if k=='e' else LV) for k in S}
A={k:torch.nn.Parameter(torch.ones(())) for k in S};G=torch.nn.Parameter(torch.tensor(4.))
quant=False
def q(k):
    w=W[k]
    if not quant:return w
    s=A[k].abs()+1e-6;x=(w/s).clamp(-lev[k],lev[k]);return (x+(x.round()-x).detach())*s
def norm(x):return x/(x.pow(2).mean(-1,keepdim=True)+1e-5).sqrt()
r=torch.arange(T);dist=(r[None]-r[:,None]).float()   # <=0 for the past
bias=torch.stack([dist*2.**-(2*h+1) for h in range(H)]).masked_fill(dist>0,-1e9)
def f(X):
    b,t=X.shape;w={k:q(k) for k in S};x=norm(w['e'])[X]
    sp=lambda z:z.view(b,t,H,D//H).transpose(1,2)
    for l in map(str,range(NL)):
        y=norm(x);Q,K,Z=[sp(y@w[c+l].T) for c in 'qkv']
        at=(norm(Q)@norm(K).transpose(-1,-2)/math.sqrt(D//H)*2+bias[:,:t,:t]).softmax(-1)
        x=x+(at@Z).transpose(1,2).reshape(b,t,D)@w['o'+l].T
        x=x+F.relu(norm(x)@w['a'+l].T)@w['b'+l].T
    return norm(x)@norm(w['e']).T/math.sqrt(D)*G
def batch(s):i=torch.randint(0,len(s)-T-1,(B,));return torch.stack([s[j:j+T] for j in i]),torch.stack([s[j+1:j+T+1] for j in i])
@torch.no_grad()
def val():
    k=(len(va)-1)//T;X=va[:k*T].view(k,T);Y=va[1:k*T+1].view(k,T);return float(F.cross_entropy(f(X).reshape(-1,V),Y.reshape(-1)))
t0=time.time()
for ph,N,lr in((0,steps//3,6e-3),(1,steps-steps//3,4e-3)):
    if ph:
        quant=True
        with torch.no_grad():
            for k in S:
                sd=W[k].std();L=lev[k]
                A[k].copy_(min((sd*c/L for c in [.6+.1*i for i in range(35)]),key=lambda s:float(((W[k]/s).round().clamp(-L,L)*s-W[k]).pow(2).sum())))
    o=torch.optim.AdamW([{'params':list(W.values()),'weight_decay':1e-3 if ph==0 else 0},{'params':list(A.values())+[G],'weight_decay':0,'lr':1e-3}],lr=lr,betas=(.9,.99))
    sc=torch.optim.lr_scheduler.LambdaLR(o,lambda i:min(1,i/200)*(.02+.49*(1+math.cos(math.pi*i/N))))
    for i in range(N):
        X,Y=batch(tr);l=F.cross_entropy(f(X).reshape(-1,V),Y.reshape(-1));o.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(list(W.values()),1.);o.step();sc.step()
        if i%2500==2499 or i==N-1:print(name,ph,i+1,'train %.3f val %.3f'%(l,val()),'%.0fs'%(time.time()-t0),flush=True)
qw={k:(W[k]/(A[k].abs()+1e-6)).round().clamp(-lev[k],lev[k]).int().tolist() for k in S}
from collections import Counter
bits=0
for g in (['e'],[k for k in S if k!='e']):
    c=Counter(v for k in g for r_ in qw[k] for v in r_);m=sum(c.values());bits-=sum(v*math.log2(v/m) for v in c.values())
print(name,'weights',sum(a*b for a,b in S.values()),'entropy bytes',int(bits/8))
json.dump(dict(w=qw,s={k:float(A[k].abs()+1e-6) for k in S},g=float(G),ch=''.join(ch),D=D,NL=NL,H=H,lev=lev),open(name+'.json','w'))
