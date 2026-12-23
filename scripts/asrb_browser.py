"""Smoke-test the checked-out homepage without sending mail or touching production."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    for width in (390, 1366):
        page = browser.new_page(viewport={'width': width, 'height': 850})
        page.set_default_timeout(5000)
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        page.goto(base+'/')
        assert page.locator('#list .row').count() > 0
        page.locator('#term').fill('ASRB-006')
        page.locator('#term').press('Enter')
        assert page.locator('#list .row').count()==1
        assert 'asrb-006-' in page.locator('#list .row').get_attribute('href')
        assert page.locator('#list h3').is_visible()
        page.locator('#resetBriefs').click()
        page.locator('#order').select_option('old')
        assert 'asrb-001-' in page.locator('#list .row').first.get_attribute('href')
        page.locator('#filter').select_option('0')
        assert page.locator('#list .row').count() > 0
        page.locator('#dates summary').click()
        page.locator('#since').fill('2099-01-01')
        assert page.locator('#list .row').count()==0
        page.locator('#resetBriefs').click()
        assert page.locator('#list .row').count() > 0
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), f'Overflow at {width}px'
        report = page.get_by_role('link', name='Report a bug', exact=True)
        assert report.is_visible() and report.get_attribute('href').startswith('mailto:asrb.inquiries@gmail.com?')
        assert not errors, errors
        print('Homepage passed at',width,'px')
        page.close()
    browser.close()
server.shutdown()
