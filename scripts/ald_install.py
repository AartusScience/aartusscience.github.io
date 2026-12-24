"""Add the same ALD loader to newly published HTML without changing its content."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
CSS='<link rel="stylesheet" href="/assets/ald/ald.css">'
JS='<script src="/assets/ald/ald.js" defer></script>'

def public_pages(root):
    return sorted(p for p in root.rglob('*.html') if not any(x.startswith('.') for x in p.relative_to(root).parts) and not p.is_symlink())

def install(root=ROOT):
    changed=[]
    for p in public_pages(root):
        original=p.read_bytes()
        text=original.decode('utf-8')
        if not re.search(r'<html\b',text,re.I):continue
        additions=''
        if not re.search(r'<link\b[^>]*href=["\']/assets/ald/ald\.css["\']',text,re.I):additions+=CSS
        if not re.search(r'<script\b[^>]*src=["\']/assets/ald/ald\.js["\']',text,re.I):additions+=JS
        if not additions:continue
        revised,n=re.subn(r'</head\s*>',lambda m:additions+m.group(0),text,count=1,flags=re.I)
        if n!=1:
            # HTML allows an implicit head. Put the loader after the title, as
            # the site's original minimal pages do, preserving every other byte.
            revised,n=re.subn(r'</title\s*>',lambda m:m.group(0)+additions,text,count=1,flags=re.I)
        if n!=1:raise ValueError(f'No head or title in {p.relative_to(root)}; no automatic edit')
        temp=p.with_suffix('.aldtmp')
        temp.write_bytes(revised.encode('utf-8'))
        temp.replace(p);changed.append(p)
    return changed

if __name__=='__main__':
    added=install()
    print(f'ALD: installed language controls on {len(added)} newly published pages')
    for p in added:print(p.relative_to(ROOT))
