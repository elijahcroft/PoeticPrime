import re
t=open('whitman-leaves.txt',encoding='latin-1').read()
t=t[t.index('\n'):].replace('\r','')
t='\n'.join(l for l in t.split('\n') if not l.startswith('['))
t=re.sub(r'\n {2,}(?=\S)',' ',t)          # rejoin wrapped long lines
t=re.sub(r"[^a-z\n ,.;:!?'\-()]",'',t.replace('--',' - ').lower())
t='\n'.join(re.sub(' +',' ',l).strip() for l in t.split('\n'))
t=re.sub(r'\n{3,}','\n\n',t).strip()
open('whitman.txt','w').write(t);print(len(t))
