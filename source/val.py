import sys,json,math;sys.path.insert(0,'.');import model
v=json.load(open('m.json'))['val'];s=n=0
for w in v:
    C=[];t=0
    for c in [ord(c)-96 for c in w][:15]+[0]:
        s-=math.log(model.step(t,C)[c]);n+=1;t=c
print('pure-python val loss',s/n,len(v))
