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
        welcome = page.locator('#ald-welcome')
        assert welcome.is_visible() and welcome.evaluate("el => el.matches(':modal')")
        banner = page.locator('h1').first.bounding_box()
        if width == 390:
            page.mouse.click(4, 4)
        else:
            welcome.locator('.ald-later').click()
        assert welcome.is_hidden()
        assert page.locator('h1').first.bounding_box() == banner
        page.reload()
        assert welcome.is_hidden()
        page.locator('.ald-switch').click()
        assert welcome.is_visible()
        page.keyboard.press('Escape')
        assert welcome.is_hidden()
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
    # Exercise the candidate page at its production origin in a fresh guest context.
    page = browser.new_page(viewport={'width':390,'height':844})
    page.set_default_timeout(15000)
    quiz = 'https://aartusscience.org/daily/'
    api = 'https://asrb.aartusscience.chatgpt.site/api/daily'
    def serve(route):
        if route.request.url == quiz:
            route.fulfill(path='daily/index.html',content_type='text/html')
        elif route.request.url == api:
            route.continue_()
        else:
            route.abort()
    page.route('**/*',serve)
    page.on('console',lambda msg: print(msg.text[:220]) if 'CORS' in msg.text else None)
    page.goto(quiz)
    page.locator('.answer,#refresh').first.wait_for()
    if page.locator('.answer').count():
        assert page.locator('.answer').count()==4
        page.locator('.answer').first.click()
        page.locator('#next').wait_for()
        print('Daily Five guest question and answer passed')
    else:
        print('Waiting for the Toronto edition')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    browser.close()
server.shutdown()
