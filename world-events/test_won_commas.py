"""Compile the comma pass alone and compare it with Python formatting."""
import re, subprocess, sys
from pathlib import Path
import world_event_compile as c
SRC = Path('world_event_native.c').read_text(encoding='utf-8-sig')
body = re.search(r'static int won_commas\(.*?\n}\n', SRC, re.S)[0]
CASES = ['0겔더', '999겔더', '1000겔더', '90000겔더', '1234567겔더', '4294967295겔더', '대금 12000겔더 · 손익 -3500겔더',
         '병사 5000명', '제1군단 1000', '설원 수정 30개 / 111600겔더', '', '가1000겔', '1,234,567겔더', '연 12000 겔더']
work = Path('../checks/won'); work.mkdir(exist_ok=True)
rows = ',\n'.join('{'+','.join(map(str, (t.encode('cp949')+bytes(120))[:120]))+'}' for t in CASES)
(work/'won.c').write_text('#include <stdio.h>\n#include <string.h>\n'+body+'static unsigned char t[][120]={'+rows+'};\n'
    'int main(void){for(unsigned i=0;i<sizeof(t)/120;i++){int n=won_commas((char*)t[i],strlen((char*)t[i]));'
    'printf("%d %s\\n",n==(int)strlen((char*)t[i]),(char*)t[i]);}}', encoding='utf-8')
zig = sys.argv[1] if len(sys.argv) > 1 else str(c.ZIG)
subprocess.run([zig, 'cc', '-w', 'won.c', '-o', 'won.exe'], cwd=work, check=True)
out = subprocess.run([work/'won.exe'], capture_output=True, check=True).stdout.decode('cp949').splitlines()
want = ['1 '+re.sub(r'(?<![\d,])\d+(?= ?겔더)', lambda m: f'{int(m[0]):,}', t) for t in CASES]
assert out == want, [(a, b) for a, b in zip(out, want) if a != b]
print('PASS', len(CASES), 'amount strings')
