"""Unit checks for source extraction, data allowlisting, validation and terminology."""
import json, tempfile
from pathlib import Path
from ald_translate import Extract, validate, norm, candidates, ASSETS
p=Extract()
p.feed('<html><head><title>Page title</title><style>Ignore me</style></head><body><h1>Daily Five</h1><script>SECRET</script><p>Test &amp; learn</p><input placeholder="Search topics"><textarea>private draft</textarea><svg><text>not translated</text></svg></body></html>')
assert 'Daily Five' in p.text and 'Test & learn' in p.text and 'Search topics' in p.text
assert all(x not in p.text for x in ['SECRET','Ignore me','private draft','not translated'])
assert validate('299,792,458 m/s','299,792,458 米/秒',{})
assert not validate('299,792,458 m/s','299,792,459 米/秒',{})
assert not validate('Hello {name}','你好',{})
assert validate('Hello {name}','你好，{name}',{})
assert not validate('event horizon','事件边界',{'event horizon':'事件视界'})
assert validate('event horizon','事件视界',{'event horizon':'事件视界'})
assert not validate('Science','<b>科学</b>',{})
assert not validate('Science','Science',{})
print('ALD extraction and validation unit checks passed')

from ald_install import install, CSS, JS
from ald_translate import extract
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    dest=root/'research'/'brand-new'/'index.html'
    dest.parent.mkdir(parents=True)
    original='<!doctype html>\r\n<html lang="en"><head><title>New science</title></head><body><p>New scientific discovery test.</p></body></html>\r\n'
    dest.write_bytes(original.encode())
    assert install(root)==[dest]
    assert dest.read_bytes().decode().replace(CSS+JS,'')==original
    assert not install(root)
    assert 'New scientific discovery test.' in extract(dest)
print('ALD new-page automatic installation is exact and idempotent')

from ald_translate import format_date
assert format_date('24 Dec 2026')=='2026年12月24日'
assert format_date('invalid date') is None
assert not validate('cosmic inflation','通货膨胀',{'inflation':'暴胀'})
assert not validate('unseen mass','可见质量',{'unseen mass':'不可见'})

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    page=root/'minimal.html'
    source='<!doctype html><html lang=en><meta charset=utf-8><title>Science</title><style>body{color:black}</style><header>Welcome</header>'
    page.write_text(source)
    assert install(root)==[page] and not install(root)
    assert page.read_text().replace(CSS+JS,'')==source

assert validate('A black hole has an event horizon.','Ein Schwarzes Loch hat einen Ereignishorizont.',{'black hole':'Schwarzes Loch','event horizon':'Ereignishorizont'},'de')
assert not validate('A black hole has an event horizon.','Ein Stern hat eine Grenze.',{'black hole':'Schwarzes Loch'},'de')
assert not validate('The speed is 3.4 km/s.','Die Geschwindigkeit beträgt 4,4 km/s.',{},'de')
assert validate('The speed is 3.4 km/s.','Die Geschwindigkeit beträgt 3,4 km/s.',{},'de')
assert format_date('24 Dec 2026','de')=='24. Dezember 2026'
print('German translation validation and locale checks passed')

assert validate('A black hole has an event horizon.','У чёрной дыры есть горизонт событий.',{'black hole':'чёрная дыра','event horizon':'горизонт событий'},'ru')
assert not validate('A black hole has an event horizon.','Звезда имеет границу.',{'black hole':'чёрная дыра'},'ru')
assert not validate('Speed 3.4 km/s','Скорость 4,4 км/с',{},'ru')
assert validate('Speed 3.4 km/s','Скорость 3,4 км/с',{},'ru')
assert format_date('24 Dec 2026','ru')=='24 декабря 2026'
print('Russian translation validation and locale checks passed')

for language, phrase, invalid, expected_date in [
    ('fr','Un trou noir possède un horizon des événements.','Une étoile possède une limite.','24 décembre 2026'),
    ('es','Un agujero negro tiene un horizonte de sucesos.','Una estrella tiene un límite.','24 de diciembre de 2026')
]:
    glossary=json.loads((ASSETS/f'science-glossary-{language}.json').read_text())
    english='A black hole has an event horizon.'
    assert validate(english,phrase,glossary,language)
    assert not validate(english,invalid,glossary,language)
    assert not validate(english,english,glossary,language)
    assert not validate('Speed 3.4 km/s','4,4 km/s',{},language)
    assert validate('Speed 3.4 km/s','3,4 km/s',{},language)
    assert format_date('24 Dec 2026',language)==expected_date
    assert not validate('Hello {name}','Bonjour',{},language)
print('French and Spanish validation and locale checks passed')
