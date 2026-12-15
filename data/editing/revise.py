"""Apply one or more E-numbered paragraphs from stdin to the working copy."""
from pathlib import Path
import sys,re
p=Path(f'library/english/arc-07/{int(sys.argv[1])}.md')
s=p.read_text()
a=s.rstrip('\n').split('\n\n')
seen=set()
for line in sys.stdin:
 if not line.strip():continue
 m=re.fullmatch(r'E?(\d+)\s+(.+)',line.strip())
 assert m,line
 i=int(m[1])-1
 assert i not in seen and 0<=i<len(a) and not a[i].startswith(('![','[![')),line
 seen.add(i)
 a[i]=m[2].strip()
assert seen
p.write_text('\n\n'.join(a)+'\n')
print(f'{len(seen)} updated')
