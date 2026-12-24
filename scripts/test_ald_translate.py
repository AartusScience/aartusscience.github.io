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
