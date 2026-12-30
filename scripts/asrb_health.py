"""ASRB read-only archive checks. Run from the repository root."""
import json, re, sys, time
from datetime import date, datetime
from html.parser import HTMLParser
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

ROOT = 'https://aartusscience.org/'
QUIZ = 'https://asrb.aartusscience.chatgpt.site/'
now = datetime.now(ZoneInfo('America/Toronto'))
errors = set()

def check(ok, message):
    if not ok:
        errors.add(message)

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.ids = set()

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        for name in ('href', 'src', 'poster'):
            if attrs.get(name):
                self.refs.append(attrs[name])

def local():
    pages = {}
    for path in Path('.').rglob('*.html'):
        if any(part.startswith('.') for part in path.parts):
            continue
        doc = Links()
        doc.feed(path.read_text())
        pages[path] = doc
    locations = [x.text for x in ElementTree.parse('sitemap.xml').iterfind('.//{*}loc')]
    check(len(locations)==len(set(locations)), 'Duplicate sitemap URL')
    pages[Path('index.html')].refs.extend(locations)
    listed = {url.rstrip('/') for url in locations}
    for path, doc in pages.items():
        if (ROOT + str(path).removesuffix('index.html')).rstrip('/') in listed:
            check(any(ref.startswith('mailto:asrb.inquiries@gmail.com?subject=ASRB%20bug') for ref in doc.refs), f'{path}: missing bug report link')
        base = ROOT + str(path)
        for ref in doc.refs:
            url = urlsplit(urljoin(base, ref))
            if url.hostname not in ('aartusscience.org','www.aartusscience.org'):
                continue
            target = Path(unquote(url.path).lstrip('/'))
            if target.is_dir():
                target /= 'index.html'
            if not target.is_file() and target.with_suffix('.html').is_file():
                target = target.with_suffix('.html')
            check(target.is_file(), f'{path}: missing {ref}')
            if url.fragment and target in pages:
                fragment = unquote(url.fragment)
                # Open Research routes use a section anchor and an optional brief ID in the fragment.
                if target == Path('open-research/index.html'):
                    deep_link = re.fullmatch(r'(idea|contacts|archive)\?brief=ASRB-(\d{3,6})', fragment)
                    if deep_link:
                        section, number = deep_link.groups()
                        check(any((m:=re.search(r'/research/asrb-(\d+)-',u)) and int(m[1])==int(number) for u in listed), f'{path}: unknown Open Research brief {ref}')
                        fragment = section
                check(fragment in pages[target].ids, f'{path}: unknown anchor {ref}')
    home = Path('index.html').read_text()
    check('href="/daily/"' in home, 'Daily Five link missing')
    check('Report a bug' in home, 'Report link missing')
    data = re.search(r'papers=(\[.*?\]),urls=(\[.*?\])',home,re.S)
    papers, urls = map(json.loads,data.groups())
    rows = re.findall(r'<a href="(/research/[^"]+)" class="row">(.*?)</a>',home,re.S)
    check(len(rows)==len(papers)==len(urls)==len(set(urls))>0,'Duplicate or missing archive entries')
    visible = {u.rstrip('/'):row for u,row in rows}
    check(set(visible)=={u.rstrip('/') for u in urls},'Archive rows differ from search index')
    ids, titles = set(), set()
    for paper, url in zip(papers,urls):
        title = re.sub(r'\W+', '',paper[1].casefold())
        number = int(re.search(r'asrb-(\d+)',url)[1])
        check(number not in ids and title not in titles, 'Duplicate brief: '+url)
        ids.add(number)
        titles.add(title)
        check((ROOT.rstrip('/')+url).rstrip('/') in listed,'Missing from sitemap: '+url)
        path = Path(url.strip('/'))/'index.html'
        if path not in pages:
            errors.add('Missing brief: '+url)
            continue
        try:
            stamp = date.fromisoformat(re.search(r'"datePublished"\s*:\s*"([^"]+)"',path.read_text())[1])
            check(stamp<=now.date(),'Future publication: '+url)
            row = unescape(visible.get(url.rstrip('/'),''))
            check(stamp.strftime('%-d %b %Y') in row or stamp.strftime('%d %b %Y') in row or stamp.isoformat() in row,'Archive date mismatch: '+url)
        except (ValueError,TypeError):
            errors.add('Missing or invalid publication date: '+url)
    print(f'Checked {len(pages)} HTML files and {len(papers)} briefs')

def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'ASRB-Health/1.0'}),timeout=15) as response:
                return response.read().decode()
        except Exception:
            if attempt==2:
                raise
            time.sleep(4)

def live():
    for url, marker in [(ROOT,'ASRB'),(ROOT+'open-research/','Share an idea')]:
        try:
            check(marker.lower() in fetch(url).lower(),'Unexpected page at '+url)
        except Exception as e:
            errors.add(f'{url}: {e}')
    if '--public-quiz' in sys.argv or __import__('os').getenv('GITHUB_EVENT_NAME') in ('schedule','workflow_dispatch'):
        try:
            check('Daily Five' in fetch(ROOT+'daily/'),'Daily Five page missing')
        except Exception as e:
            errors.add(f'Daily Five page: {e}')
    try:
        payload = json.loads(fetch(QUIZ+'api/daily'))
        print('Daily Five edition',payload.get('day'))
        items = payload.get('items',payload.get('questions',[]))
        check(isinstance(items,list) and len(items)==5,'Daily Five needs five questions')
        if now.hour>=5:
            check(payload.get('day',payload.get('date'))==now.date().isoformat(),'Daily Five edition missing for '+str(now.date()))
    except Exception as e:
        errors.add(f'Daily Five API: {e}')

if __name__=='__main__':
    live() if '--live' in sys.argv else local()
    for error in sorted(errors):
        print('::error::'+error.replace('\n',' '))
    sys.exit(bool(errors))
