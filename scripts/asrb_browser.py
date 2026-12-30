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
        assert page.locator('#home-categories').is_visible()
        assert page.locator('#archive-source').is_hidden()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.locator('#term').fill('ASRB-006')
        page.locator('#term').press('Enter')
        page.wait_for_url('**/research/?q=*')
        page.wait_for_function("document.getElementById('archive').getAttribute('aria-busy') === 'false'")
        assert page.locator('#list .row').count()==1
        assert 'asrb-006-' in page.locator('#list .row').get_attribute('href')
        assert 'ASRB-000006' in page.locator('#list .row').text_content()
        page.locator('#q').fill('ASRB-000006')
        assert page.locator('#list .row').count()==1
        assert 'asrb-006-' in page.locator('#list .row').get_attribute('href')
        page.locator('#q').fill('000006')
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
        for anchor, target in (('archive','/research/#archive'), ('divisions','/research/#divisions'), ('about','/about/')):
            page.goto(base+'/#'+anchor)
            page.wait_for_url(base+target)
        print('Homepage and legacy navigation passed at',width,'px')
        page.close()
    # Search concepts in all six languages on every search page. All requests stay local.
    for lang, query in [('en', 'aviation'), ('zh', '航空'), ('de', 'Luftfahrt'), ('ru', 'авиация'), ('fr', 'aviation'), ('es', 'aviación')]:
        page = browser.new_page(viewport={'width': 390 if lang in ('zh', 'ru') else 1366, 'height': 850})
        page.set_default_timeout(10000)
        page.add_init_script(f"localStorage.setItem('asrb.language.v1', '{lang}')")
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        for path in ('/', '/frontier/', '/mysteries/'):
            page.goto(base+path)
            page.wait_for_function(f"window.ALD?.active === '{lang}'")
            if path == '/':
                page.locator('#term').fill(query)
                page.locator('#term').press('Enter')
                page.wait_for_url('**/research/?q=*')
                page.wait_for_function(f"window.ALD?.active === '{lang}' && document.getElementById('archive').getAttribute('aria-busy') === 'false'")
                results = page.locator('#list .row')
                search = page.locator('#q')
                division = page.locator('#filter')
            else:
                search = page.locator('input[type=search]')
                search.fill(query)
                results = page.locator('.entry:not([hidden])')
                division = page.locator('#division')
            links = results.evaluate_all("els => els.map(e => e.matches('a') ? e.getAttribute('href') : e.querySelector('h2 a').getAttribute('href'))")
            assert all(any('asrb-'+id+'-' in link for link in links) for id in ('016','017','019','026','041')), (lang, path, links)
            assert not any('asrb-032-' in link for link in links), (lang, path, links)
            search.fill('ASRB-006')
            assert results.count() == 1, (lang, path, 'article ID')
            search.fill('ASRB-000006')
            assert results.count() == 1, (lang, path, 'six-digit article ID')
            search.fill('000006')
            assert results.count() == 1, (lang, path, 'bare six-digit article ID')
            search.fill('black hloe')
            assert results.count() >= 3, (lang, path, 'typo')
            search.fill(query)
            division.select_option('3')
            assert results.count() == 4, (lang, path, 'division filter')
            division.select_option('')
            search.fill('zzqxunrelated')
            assert results.count() == 0, (lang, path, 'no results')
            search.fill('')
            assert results.count() > 3, (lang, path, 'clear')
            assert not errors, errors
            print('Multilingual search passed:', lang, path)
        # The editorial links and actual recorded review status work in every language.
        page.goto(base+'/')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('main a[href="/start/"]').is_visible()
        page.goto(base+'/start/')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('main a[href="/trails/"]').is_visible()
        page.goto(base+'/corrections/')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('main h1').inner_text() == {'en':'Updates & Corrections','zh':"更新与更正",'de':"Updates und Korrekturen",'ru':"Обновления и исправления",'fr':'Mises à jour et corrections','es':'Actualizaciones y correcciones'}[lang]
        # The chronological update history also contains this date; check the actual source review.
        assert page.locator('main article time[datetime="2026-12-26"]').count() == 1
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.locator('main article a[href^="/research/"]').click()
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('[data-asrb-review="2026-12-26"]').is_visible()
        assert page.locator('article a[href="/corrections/"]').is_visible()
        page.goto(base+'/research/asrb-001-why-do-scientists-infer-dark-matter/')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('[data-asrb-review="pending"]').is_visible()
        assert 'ASRB-000001' in page.locator('main > small').first.inner_text()
        assert page.locator('article a[href="/open-research/#idea?brief=ASRB-001"]').is_visible()
        # Both public and legacy ID formats resolve to the same unchanged internal proposal key.
        for brief in ('ASRB-001','ASRB-000001'):
            page.goto(base+'/open-research/#idea?brief='+brief)
            page.wait_for_function(f"window.ALD?.active === '{lang}'")
            assert page.locator('#brief').input_value() == 'ASRB-001'
            assert 'ASRB-000001' in page.locator('#brief option:checked').text_content()
        page.goto(base+'/open-research/?brief=ASRB-000042#idea')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        assert page.locator('#brief').input_value() == 'ASRB-042'
        assert 'ASRB-000042' in page.locator('#brief option:checked').text_content()
        if lang == 'ru':
            page.goto(base+'/founder/')
            page.wait_for_function("window.ALD?.active === 'ru'")
            assert page.get_by_role('cell', name='Физика', exact=True).is_visible()
            assert 'Я Аартус' in page.locator('article p').first.inner_text()
        assert not errors, errors
        page.goto(base+'/tools/')
        page.wait_for_function(f"window.ALD?.active === '{lang}'")
        page.locator('a[href="/tools/geodesic-explorer/"]').click()
        page.wait_for_function(f"window.ALD?.active === '{lang}' && !!window.ASRBGeodesic")
        assert page.locator('main h1').inner_text() == {'en':'Geodesic Explorer','zh':'测地线探索器','de':'Geodäten-Explorer','ru':'Исследование геодезических линий','fr':'Explorateur géodésique','es':'Explorador geodésico'}[lang]
        assert page.locator('#great-distance').inner_text() != '—'
        assert page.locator('#rhumb-distance').inner_text() != '—'
        dist = page.evaluate("ASRBGeodesic.calculate([35.6762,139.6503],[40.7128,-74.006]).great")
        assert abs(dist-10851.73)<0.1
        assert page.locator('#route-canvas').is_visible()
        page.locator('#route-canvas').focus()
        page.keyboard.press('ArrowLeft')
        page.locator('#map-mode').click()
        assert page.locator('#map-mode').get_attribute('aria-pressed') == 'true'
        page.locator('#swap').click()
        assert page.locator('#from-city').input_value() == '1'
        page.locator('#from-city').select_option('0')
        assert page.locator('#great-distance').inner_text() == '—'
        assert page.locator('#route-status').is_visible()
        page.locator('#example').click()
        assert page.locator('#great-distance').inner_text() != '—'
        page.locator('#from-lat').fill('0')
        page.locator('#from-lon').fill('0')
        page.locator('#to-lat').fill('0')
        page.locator('#to-lon').fill('90')
        page.locator('#route-form button[type=submit]').click()
        assert page.locator('#great-distance').inner_text() == page.locator('#rhumb-distance').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        assert not errors, errors
        print('Geodesic Explorer passed:', lang)
        page.close()
    # Each interactive science model has direct references; evidence references inherit the linked brief.
    page = browser.new_page(viewport={'width':390,'height':850})
    page.add_init_script("localStorage.setItem('asrb.language.v1', 'en')")
    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base+'/') else r.abort())
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(base+'/simulations/')
    for buttons, container, total in (('#experiments button','#lab-sources',5),('#cases button','#case-sources',4)):
        assert page.locator(buttons).count() == total
        for i in range(total):
            page.locator(buttons).nth(i).click()
            assert page.locator(container+' a[href^="https://"]').count() >= 1
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.goto(base+'/progress/')
    assert page.locator('.pair .milestone-sources').count() == 6
    assert page.locator('.pair .milestone-sources').evaluate_all("els => els.every(e => e.querySelector('a[href^=https]'))")
    page.goto(base+'/mysteries/')
    cards=page.locator('.entry')
    assert cards.count() > 0 and page.locator('.entry .evidence-sources').count() == cards.count()
    for card in (cards.first, cards.last):
        card.locator('.evidence-sources summary').click()
        card.locator('.evidence-sources a[href^="https://"]').first.wait_for()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert not errors, errors
    print('Scientific references passed for all nine models, six milestones and the evidence catalogue')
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
    # Isolate archive navigation from production and exercise different saved scores.
    # Responses deliberately carry stale aggregate hits to verify edition-specific scoring.
    from urllib.parse import urlsplit, parse_qs
    import json
    mock = browser.new_page(viewport={'width':390,'height':844})
    mock.set_default_timeout(10000)
    editions = {'2026-12-24': (0, '00000', 0), '2026-12-25': (1, '00000', 5), '2026-12-26': (0, '00111', 5)}
    requests = []
    def mock_archive(route):
        url = urlsplit(route.request.url)
        if url.netloc == 'aartusscience.org' and url.path == '/daily/':
            route.fulfill(path='daily/index.html',content_type='text/html')
        elif url.netloc == 'asrb.aartusscience.chatgpt.site' and url.path == '/api/daily':
            requests.append(route.request.method)
            headers = {'Access-Control-Allow-Origin':'https://aartusscience.org','Access-Control-Allow-Credentials':'true'}
            if url.query == 'archive':
                payload = {'dates':['2026-12-25','2026-12-24']}
            else:
                day = parse_qs(url.query).get('day',['2026-12-26'])[0]
                answer,picks,stale = editions[day]
                items = [{'question':f'{day} question {i+1}','options':['A','B','C','D'],'answer':answer,'topic':'Science','why':'Explanation','url':'https://example.org/'} for i in range(5)]
                payload = {'day':day,'items':items,'picks':picks,'hits':stale,'signed':True,'deviceTag':'mock','stats':{'correct':35,'total':50,'days':10,'streak':4,'best':5}}
            route.fulfill(status=200,headers=headers,content_type='application/json',body=json.dumps(payload))
        else:
            route.abort()
    mock.route('**/*',mock_archive)
    def assert_edition(day,score):
        mock.get_by_role('heading',name=f'{score} / 100 points',exact=True).wait_for()
        assert day in mock.locator('#preview').inner_text()
        assert f'{score}/100 points' in mock.locator('#preview').inner_text()
        assert mock.locator('#profile').get_by_text('700',exact=True).is_visible()
        assert mock.locator('#play details summary').first.inner_text() == f'{day} question 1'
        assert mock.locator('#edition').is_visible() == (day != '2026-12-26')
    def open_archive(day):
        mock.locator('#past summary').click()
        mock.get_by_role('button',name=f'Play {day}',exact=True).click()
        mock.wait_for_url(f'{quiz}?day={day}')
    mock.goto(quiz)
    assert_edition('2026-12-26',40)
    open_archive('2026-12-24')
    assert_edition('2026-12-24',100)
    open_archive('2026-12-25')
    assert_edition('2026-12-25',0)
    mock.reload()
    assert_edition('2026-12-25',0)
    mock.locator('#backToday').click()
    mock.wait_for_url(quiz)
    assert_edition('2026-12-26',40)
    assert all(method == 'GET' for method in requests), requests
    print('Archive dates, saved results, refresh and return to today passed without posting answers')
    mock.close()
    browser.close()
server.shutdown()
