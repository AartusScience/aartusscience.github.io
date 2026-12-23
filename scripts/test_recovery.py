"""Exercise repairs and approval safeguards in a disposable Git repository."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import asrb_recover as repair

git = repair.git
root = Path.cwd()
with TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        repair.PUBLIC = ('explore','mysteries')
        repair.SITEMAP.write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>')
        link = '/research/asrb-001-example'
        brief = Path(link.strip('/'))
        brief.mkdir(parents=True)
        (brief/'index.html').write_text(f'<link rel="canonical" href="{repair.ROOT}{brief}">')
        Path('index.html').write_text(f'<a href="{link}" class="row">Example</a><img src="saturn.webp">')
        for p in repair.CATALOG:
            p.parent.mkdir()
            p.write_text(f'<link rel="canonical" href="{repair.ROOT}{p.parent}"><h2><a href="{link}">Example</a></h2>Search the evidence behind 99999 questions')
        changes = repair.plan()
        assert repair.SITEMAP in changes and all(p in changes for p in repair.CATALOG)
        for p,v in changes.items():
            p.write_text(v)
        assert repair.ROOT+'explore</loc>' in repair.SITEMAP.read_text()
        assert not repair.plan()
        git('init','-q')
        git('config','user.email','test@example.invalid')
        git('config','user.name','Local test')
        image = Path('saturn.webp')
        image.write_bytes(b'original')
        git('add','.')
        git('commit','-qm','base')
        git('rm','saturn.webp')
        git('commit','-qm','missing image')
        repair.restore_assets()
        assert image.read_bytes()==b'original'
        git('commit','-qm','restored image')
        image.write_bytes(b'latest')
        git('commit','-qam','image update')
        repair.restore_assets()
        assert image.read_bytes()==b'latest'
        try:
            repair.approve_revert(git('rev-parse','HEAD^'))
        except ValueError:
            pass
        else:
            raise AssertionError('Stale approval accepted')
        repair.approve_revert(git('rev-parse','HEAD'))
        assert image.read_bytes()==b'original'
        print('Passed sitemap, counts, repeat run, image recovery, stale approval and rollback tests')
    finally:
        os.chdir(root)
