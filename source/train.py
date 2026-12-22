import torch,torch.nn.functional as F,random,math,json,time
torch.manual_seed(1);random.seed(1);torch.set_num_threads(2)
names=open('data/names.txt').read().split();random.shuffle(names)
T=16;D=20;H=2;M=40
def enc(ns):
    X=torch.zeros(len(ns),T,dtype=torch.long);Y=torch.full((len(ns),T),-1)
    for i,n in enumerate(ns):
        s=[ord(c)-96 for c in n][:T-1]
        X[i,1:len(s)+1]=torch.tensor(s);Y[i,:len(s)+1]=torch.tensor(s+[0])
    return X,Y
n=int(.9*len(names));Xt,Yt=enc(names[:n]);Xv,Yv=enc(names[n:])
S=dict(e=(27,D),p=(T,D),q=(D,D),k=(D,D),v=(D,D),o=(D,D),a=(M,D),b=(D,M),h=(27,D))
W={k:torch.nn.Parameter(torch.randn(s)*(.3 if k in'ep' else s[1]**-.5)) for k,s in S.items()}
L={k:torch.nn.Parameter(torch.tensor(float(W[k].std()/3))) for k in S}
quant=False
def q(k):
    if not quant:return W[k]
    s=L[k].abs()+1e-6;x=(W[k]/s).clamp(-7,7);x=x+(x.round()-x).detach();return x*s
def norm(x):return x/(x.pow(2).mean(-1,keepdim=True)+1e-5).sqrt()
mask=torch.tril(torch.ones(T,T))==0
def f(X):
    w={k:q(k) for k in S};B=len(X)
    x=w['e'][X]+w['p'];y=norm(x)
    sp=lambda z:z.view(B,T,H,D//H).transpose(1,2)
    Q,K,V=[sp(y@w[c].T) for c in'qkv']
    A=(Q@K.transpose(-1,-2)/math.sqrt(D//H)).masked_fill(mask,-1e9).softmax(-1)
    x=x+(A@V).transpose(1,2).reshape(B,T,D)@w['o'].T
    x=x+F.relu(norm(x)@w['a'].T)@w['b'].T
    return norm(x)@w['h'].T
def loss(X,Y):return F.cross_entropy(f(X).view(-1,27),Y.view(-1),ignore_index=-1)
t=time.time()
for ph,N,lr0 in((0,8000,1e-2),(1,8000,4e-3)):
    if ph:
        quant=True
        for k in S:
            with torch.no_grad():
                L[k].copy_(min((W[k].std()*r/7 for r in [1.5+.1*i for i in range(25)]),key=lambda s:float(((W[k]/s).round().clamp(-7,7)*s-W[k]).pow(2).sum())))
    opt=torch.optim.AdamW([{'params':list(W.values()),'weight_decay':1e-3},{'params':list(L.values()),'weight_decay':0,'lr':1e-3}],lr=lr0,betas=(.9,.99))
    sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:min(1,i/200)*(.02+.98*.5*(1+math.cos(math.pi*i/N))))
    for i in range(N):
        ix=torch.randint(0,n,(512,));l=loss(Xt[ix],Yt[ix]);opt.zero_grad();l.backward();opt.step();sch.step()
        if i%2000==1999:
            with torch.no_grad():print(ph,i+1,'train %.4f val %.4f'%(loss(Xt,Yt),loss(Xv,Yv)),'%.0fs'%(time.time()-t),flush=True)
out={k:[[int(v) for v in r] for r in (W[k]/(L[k].abs()+1e-6)).round().clamp(-7,7).tolist()] for k in S}
json.dump(dict(w=out,s={k:float(L[k].abs()+1e-6) for k in S},val=names[n:]),open('m.json','w'))
print('params',sum(math.prod(s) for s in S.values()))
