"""Report the cached coverage of public HTML, including each research brief.
Counts source strings, not characters; machine entries are not human-verified.
"""
from pathlib import Path
from ald_translate import ROOT,ASSETS,extract,load
from ald_install import public_pages
import json
curated=load(ASSETS/'curated-zh.json')
generated=load(ASSETS/'generated-zh.json')['entries']
known=set(curated)|set(generated)
rows=[]
for p in public_pages(ROOT):
    source=set(extract(p))
    rows.append({'page':str(p.relative_to(ROOT)),'known':len(source&known),'total':len(source),'missing':sorted(source-known)})
all_source=set().union(*(set(extract(p)) for p in public_pages(ROOT)))
research=[r for r in rows if r['page'].startswith('research/')]
print(f'Public HTML: {len(all_source&known)}/{len(all_source)} unique translatable strings across {len(rows)} pages.')
print(f'Research briefs: {sum(r["known"]==r["total"] for r in research)}/{len(research)} with complete static-text dictionary coverage.')
print(f'Curated: {len(all_source&set(curated))}; machine-only: {len(all_source&set(generated)-set(curated))}; missing: {len(all_source-known)}')
for r in rows:
    if r['missing']:print(r['page'],f'{r["known"]}/{r["total"]}',r['missing'][:4])
