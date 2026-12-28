"""Only regenerate public catalog metadata. Never change a brief or guess a date."""
from pathlib import Path
from xml.etree import ElementTree as ET
import re
import subprocess
import sys

ROOT = 'https://aartusscience.org/'
SITEMAP = Path('sitemap.xml')
CATALOG = [Path('explore/index.html'), Path('mysteries/index.html')]
PUBLIC = ('', 'founder', 'explore', 'frontier', 'history', 'mysteries',
          'progress', 'simulations', 'tools', 'trails', 'open-research/', 'start/', 'corrections/', 'research/', 'about/')

def plan():
    home = Path('index.html').read_text()
    entries = re.findall(r'<a href="(/research/asrb-\d+-[a-z0-9-]+)/?" class="row">', home)
    if not entries or len(set(entries)) != len(entries):
        raise ValueError('Archive missing or ambiguous')
    topics = re.findall(r'<h2><a href="(/research/asrb-\d+-[a-z0-9-]+)/?"', CATALOG[1].read_text())
    if not topics or len(set(topics)) != len(topics) or not set(topics) <= set(entries):
        raise ValueError('Check the evidence catalog before updating counts')
    changes = {}
    for path in CATALOG:
        original = path.read_text()
        updated = re.sub(r'Search the evidence behind \d+ questions\b',
                         f'Search the evidence behind {len(topics)} questions', original)
        if updated != original:
            changes[path] = updated

    xml = SITEMAP.read_text()
    root = ET.fromstring(xml)
    if root.tag != '{http://www.sitemaps.org/schemas/sitemap/0.9}urlset' or xml.count('</urlset>') != 1:
        raise ValueError('Unknown sitemap format')
    known = {e.text.rstrip('/') for e in root.iterfind('.//{*}loc')}
    expected = set(PUBLIC) | {link[1:] for link in entries}
    expected.update(p.parent.as_posix() for p in Path('tools').glob('*/index.html')
                    if re.fullmatch(r'[a-z0-9-]+', p.parent.name))
    additions = []
    for slug in sorted(expected):
        url = ROOT + slug
        if url.rstrip('/') in known:
            continue
        page = (Path(slug)/'index.html').read_text()
        canonical=re.search(r'<link rel="?canonical"? href="('+re.escape(url.rstrip('/'))+r'/?)"',page)
        if re.search(r'noindex',page,re.I) or not canonical:
            continue
        url=canonical.group(1)
        additions.append('<url><loc>'+url+'</loc></url>')
    if additions:
        changes[SITEMAP] = xml.replace('</urlset>', ''.join(additions)+'</urlset>')
    return changes

def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()

def approve_revert(sha):
    if not re.fullmatch('[0-9a-f]{40}',sha) or sha != git('rev-parse','HEAD'):
        raise ValueError('Enter the full current commit SHA to approve its reversal')
    if len(git('rev-list','--parents','-1','HEAD').split()) != 2:
        raise ValueError('Review merges manually')
    paths = git('diff','--name-only','HEAD^','HEAD').splitlines()
    if not paths or not all(re.fullmatch(r'[a-zA-Z0-9_/-]+\.(html|js|css|webp|png|jpg|svg)|sitemap\.xml',p) for p in paths):
        raise ValueError('Only a public content commit can be rolled back here')
    subprocess.run(['git','revert','--no-commit',sha],check=True)

def restore_assets():
    # Only undelete a referenced, known image. Never overwrite existing files.
    path = Path('saturn.webp')
    if path.exists() or path.is_symlink() or 'saturn.webp' not in Path('index.html').read_text():
        return
    if git('ls-tree','HEAD^','--',str(path)).startswith('100644 blob '):
        subprocess.run(['git','restore','--source=HEAD^','--staged','--worktree','--',str(path)],check=True)

if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]:
        approve_revert(sys.argv[1])
    else:
        restore_assets()
    changes = plan()
    for path, content in changes.items():
        if path.is_symlink() or not path.resolve().is_relative_to(Path.cwd()):
            raise ValueError('Unexpected path')
        print('Restoring catalog metadata in',path)
        path.write_text(content)
        subprocess.run(['git','add','--',str(path)],check=True)
    if plan():
        raise ValueError('Recovery did not converge')
