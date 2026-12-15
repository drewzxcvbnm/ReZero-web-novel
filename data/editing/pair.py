"""Show numbered source paragraphs side by side, ignoring illustration-only blocks."""
import sys
from pathlib import Path
n,lo,hi=map(int,sys.argv[1:4])
def read(l):
 return Path(f'library/{l}/arc-07/{n}.md').read_text().rstrip('\n').split('\n\n')
en,ja=read('original'),read('japanese')
pairs=[(i,x) for i,x in enumerate(en,1) if not x.startswith(('![','[!['))]
print(f'{n}: {len(en)} EN blocks ({len(pairs)} without images), {len(ja)} JP. Approximate pairing, check shifts.')
for k in range(lo-1,min(hi,max(len(pairs),len(ja)))):
 if k<len(ja):print(f'J{k+1} {ja[k]}')
 if k<len(pairs):print(f'E{pairs[k][0]} {pairs[k][1]}')
