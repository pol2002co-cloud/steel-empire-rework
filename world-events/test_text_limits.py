"""Fixed Korean labels must fit the byte limit passed to cmd_text."""
import re,glob,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bad=0
def args(s,i):
    out=[];d=0;q=False;st=i
    while i<len(s):
        c=s[i]
        if q:
            if c=='\\':i+=1
            elif c=='"':q=False
        elif c=='"':q=True
        elif c in '([{':d+=1
        elif c in ')]}':
            if d==0:out.append(s[st:i]);return out
            d-=1
        elif c==',' and d==0:out.append(s[st:i]);st=i+1
        i+=1
n=0
for f in sorted(glob.glob('*.c')+glob.glob('*.h')):
    b=open(f,'rb').read()
    try:s=b.decode()
    except:s=b.decode('cp949','replace')
    for m in re.finditer(r'\b(cmd_text|cmd_line|cmd_center)\(',s):
        a=args(s,m.end())
        if not a or len(a)<6 or not a[4].strip().isdigit():continue
        n+=1
        for t in re.findall(r'"((?:[^"\\]|\\.)*)"',a[3]):
            l=len(t.encode('cp949','replace'))
            if l>int(a[4]):bad+=1;print(f'{f}:{s.count(chr(10),0,m.start())+1} {l}>{a[4]} {t}')
assert n>200 and not bad,(n,bad)
print('PASS',n,'labels fit')
