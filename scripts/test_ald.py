"""Isolated browser test; all quiz/account requests are mocked, never POST to production."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import re
import os
from urllib.parse import urlparse

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
def fixture(picks=''):
 items=[{'id':str(i),'topic':'Everyday physics','question':'Which force keeps a planet in orbit?','options':['Friction','Gravity','Magnetism','Buoyancy']} for i in range(5)]
 for i in range(len(picks)):
  items[i].update(answer=1,why='Gravity keeps the planet in orbit.',url='https://science.nasa.gov/')
 return {'day':'2026-12-24','today':'2026-12-24','google':None,'deviceTag':'test','signed':False,'picks':picks,'hits':picks.count('1'),'stats':None,'items':items}
def route(r):
 u=r.request.url
 if u.startswith(base+'/'):
  if u.endswith('/assets/ald/generated-zh.json'):
   data=json.loads(Path('assets/ald/generated-zh.json').read_text())
   # Test data only; never written into production dictionary.
   data['entries'].update({'Which force keeps a planet in orbit?':'什么力让行星保持在轨道上？','Friction':'摩擦力','Gravity':'引力','Magnetism':'磁性','Buoyancy':'浮力'})
   r.fulfill(json=data)
  elif u.endswith('/assets/ald/generated-de.json'):
   data=json.loads(Path('assets/ald/generated-de.json').read_text())
   data['entries'].update({'Which force keeps a planet in orbit?':'Welche Kraft hält einen Planeten auf seiner Umlaufbahn?','Friction':'Reibung','Gravity':'Gravitation','Magnetism':'Magnetismus','Buoyancy':'Auftrieb'})
   r.fulfill(json=data)
  elif u.endswith('/assets/ald/generated-ru.json'):
   data=json.loads(Path('assets/ald/generated-ru.json').read_text())
   data['entries'].update({'Which force keeps a planet in orbit?':'Какая сила удерживает планету на орбите?','Friction':'Трение','Gravity':'Гравитация','Magnetism':'Магнетизм','Buoyancy':'Выталкивающая сила'})
   r.fulfill(json=data)
  elif u.endswith('/assets/ald/generated-fr.json'):
   data=json.loads(Path('assets/ald/generated-fr.json').read_text())
   data['entries'].update({'Which force keeps a planet in orbit?':'Quelle force maintient une planète en orbite ?','Friction':'Frottement','Gravity':'Gravité','Magnetism':'Magnétisme','Buoyancy':'Poussée d’Archimède'})
   r.fulfill(json=data)
  elif u.endswith('/assets/ald/generated-es.json'):
   data=json.loads(Path('assets/ald/generated-es.json').read_text())
   data['entries'].update({'Which force keeps a planet in orbit?':'¿Qué fuerza mantiene un planeta en órbita?','Friction':'Fricción','Gravity':'Gravedad','Magnetism':'Magnetismo','Buoyancy':'Flotabilidad'})
   r.fulfill(json=data)
  else:r.continue_()
 elif 'chatgpt.site/api/daily' in u:
  if '?archive' in u:r.fulfill(json={'dates':['2026-12-24','2026-12-23']},headers={'Access-Control-Allow-Origin':base,'Access-Control-Allow-Credentials':'true'})
  elif r.request.method=='OPTIONS':r.fulfill(status=204,headers={'Access-Control-Allow-Origin':base,'Access-Control-Allow-Credentials':'true','Access-Control-Allow-Headers':'content-type','Access-Control-Allow-Methods':'GET,POST,OPTIONS'})
  elif r.request.method=='POST':
   data=r.request.post_data_json
   out=fixture(data.get('previous','')+str(data['choice']))
   r.fulfill(json=out,headers={'Access-Control-Allow-Origin':base,'Access-Control-Allow-Credentials':'true'})
  else:r.fulfill(json=fixture(),headers={'Access-Control-Allow-Origin':base,'Access-Control-Allow-Credentials':'true'})
 else:r.abort()
with sync_playwright() as pw:
 browser=pw.chromium.launch(**({'executable_path':os.environ['ALD_CHROME']} if os.environ.get('ALD_CHROME') else {}),args=['--no-sandbox'])
 for width in [390,1366]:
  page=browser.new_page(viewport={'width':width,'height':844});page.route('**/*',route)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/')
  assert page.locator('#ald-welcome').is_visible()
  page.get_by_role('button',name='Русский',exact=True).click()
  page.get_by_role('button',name='Начнём!').click()
  page.wait_for_function("window.ALD?.active === 'ru'")
  # Search now begins on the homepage and opens the dedicated research archive.
  page.locator('#term').fill('черные дыры')
  page.locator('#term').press('Enter')
  page.wait_for_url('**/research/?q=*')
  page.wait_for_function("window.ALD?.active === 'ru' && document.getElementById('archive').getAttribute('aria-busy') === 'false'")
  assert page.locator('#divisions h2').is_visible()
  assert page.locator('#divisions h2').inner_text()=='Исследуйте по темам'
  page.locator('#q').fill('черные дыры')
  assert page.locator('#list .row').count()>0
  assert 'чёрные дыры' in page.locator('#list .row').first.inner_text().lower()
  page.locator('#resetBriefs').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('.ald-switch').click()
  page.get_by_role('button',name='Deutsch',exact=True).click()
  page.get_by_role('button',name='Los geht’s!').click()
  page.wait_for_function("document.documentElement.lang==='de'")
  assert page.locator('#divisions h2').inner_text()=='Nach Themen stöbern'
  page.locator('#q').fill('Schwarze Löcher')
  assert page.locator('#list .row').count()>0
  assert 'Schwarz' in page.locator('#list .row').first.inner_text()
  page.locator('#resetBriefs').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('.ald-switch').click()
  page.get_by_role('button',name='简体中文',exact=True).click()
  page.get_by_role('button',name='一起去探索吧！').click()
  page.wait_for_function("document.documentElement.lang==='zh-Hans'")
  assert page.locator('#ald-welcome').is_hidden()
  assert page.locator('#divisions h2').inner_text()=='按主题探索'
  page.locator('#q').fill('黑洞')
  assert page.locator('#list .row').count()>0
  assert '黑洞' in page.locator('#list .row').first.inner_text()
  page.locator('#resetBriefs').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.goto(base+'/daily/')
  page.wait_for_function("document.documentElement.lang==='zh-Hans'")
  assert page.locator('h1').inner_text()=='每日五问'
  assert page.locator('[data-ald-zh-only]').is_visible()
  page.locator('.answer').first.wait_for()
  page.wait_for_function("document.querySelector('#play h2')?.textContent.includes('什么力')")
  assert page.locator('.answer').count()==4
  assert '引力' in page.locator('.answer').nth(1).inner_text()
  page.locator('.answer').nth(1).click()
  page.locator('#next').wait_for()
  assert '答对啦' in page.locator('.review strong').inner_text()
  page.locator('#next').click()
  assert page.locator('#next').count()==0
  page.locator('.ald-switch').click()
  page.get_by_role('button',name='Deutsch',exact=True).click()
  page.get_by_role('button',name='Los geht’s!').click()
  page.wait_for_function("document.documentElement.lang==='de'")
  assert page.locator('h1').inner_text()=='Fünf Fragen am Tag'
  assert page.locator('[data-ald-de-only]').is_visible()
  assert page.locator('[data-ald-zh-only]').is_hidden()
  assert 'Welche Kraft' in page.locator('#play h2').inner_text()
  assert page.locator('.answer').count()==4
  assert 'Gravitation' in page.locator('.answer').nth(1).inner_text()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.reload()
  page.wait_for_function("document.documentElement.lang==='de'")
  assert page.locator('h1').inner_text()=='Fünf Fragen am Tag'
  page.locator('.ald-switch').click()
  page.get_by_role('button',name='Русский',exact=True).click()
  page.get_by_role('button',name='Начнём!').click()
  page.wait_for_function("document.documentElement.lang==='ru'")
  assert page.locator('h1').inner_text()=='Пять вопросов дня'
  assert page.locator('[data-ald-ru-only]').is_visible()
  assert page.locator('[data-ald-zh-only]').is_hidden()
  assert page.locator('[data-ald-de-only]').is_hidden()
  assert 'Какая сила' in page.locator('#play h2').inner_text()
  assert page.locator('.answer').count()==4
  assert 'Гравитация' in page.locator('.answer').nth(1).inner_text()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('.ald-switch').click()
  page.get_by_role('button',name='English',exact=True).click()
  page.get_by_role('button',name='Let’s explore!').click()
  page.wait_for_function("document.documentElement.lang==='en'")
  assert page.locator('h1').inner_text()=='Daily Five'
  assert page.locator('[data-ald-zh-only]').is_hidden()
  assert page.locator('[data-ald-de-only]').is_hidden()
  assert page.locator('[data-ald-ru-only]').is_hidden()
  assert 'Which force' in page.locator('#play h2').inner_text()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.goto(base+'/research/asrb-001-why-do-scientists-infer-dark-matter/')
  assert page.locator('#ald-welcome').is_hidden()
  assert page.locator('h1').inner_text()=='Why do scientists infer dark matter?'
  assert 'ASRB-000001' in page.locator('main > small').first.inner_text()
  assert not errors,errors
  page.close()
  print('ALD mobile/desktop flow passed:',width)
 # Every public page must support the selected language, including the new Founding Values page.
 from ald_install import public_pages
 paths=public_pages(Path.cwd())
 for width in (390,1366):
  page=browser.new_page(viewport={'width':width,'height':844});page.route('**/*',route)
  page.goto(base+'/');page.evaluate("localStorage.setItem('asrb.language.v1','zh')")
  for path in paths:
   route_path='/'+str(path.relative_to(Path.cwd()))
   page.goto(base+route_path,wait_until='domcontentloaded')
   page.wait_for_function("document.documentElement.lang==='zh-Hans'",timeout=10000)
   assert page.locator('.ald-switch').count()==1,route_path
   assert page.locator('.ald-translation-note').is_visible(),route_path
   if re.search(r'/research/asrb-\d+-',route_path):
    number=re.search(r'/research/asrb-(\d+)-',route_path).group(1).zfill(6)
    assert 'ASRB-'+number in page.locator('main > small').first.inner_text(),route_path
   if route_path=='/values/index.html':
    assert page.locator('h1').inner_text()=='ASRB — 创立理念'
    assert page.locator('table tbody tr').count()==19
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.close();print('ALD full-site language availability passed:',width,len(paths),'pages')
 page=browser.new_page(viewport={'width':390,'height':844});page.route('**/*',route)
 page.goto(base+'/');page.evaluate("localStorage.setItem('asrb.language.v1','de')")
 for path in paths:
  route_path='/'+str(path.relative_to(Path.cwd()))
  page.goto(base+route_path,wait_until='domcontentloaded')
  page.wait_for_function("document.documentElement.lang==='de'",timeout=10000)
  assert page.locator('.ald-switch').count()==1,route_path
  assert page.locator('.ald-translation-note').is_visible(),route_path
  assert 'Deutsch' in page.locator('.ald-translation-note').inner_text()
  if route_path=='/values/index.html':assert page.locator('h1').inner_text()=='ASRB — Gründungswerte'
 page.close();print('ALD German page availability passed:',len(paths),'pages')
 page=browser.new_page(viewport={'width':390,'height':844});page.route('**/*',route)
 page.goto(base+'/');page.evaluate("localStorage.setItem('asrb.language.v1','ru')")
 for path in paths:
  route_path='/'+str(path.relative_to(Path.cwd()))
  page.goto(base+route_path,wait_until='domcontentloaded')
  page.wait_for_function("document.documentElement.lang==='ru'",timeout=10000)
  assert page.locator('.ald-switch').count()==1,route_path
  assert page.locator('.ald-translation-note').is_visible(),route_path
  assert 'Русский' in page.locator('.ald-translation-note').inner_text()
  if route_path=='/values/index.html':assert page.locator('h1').inner_text()=='ASRB — Основополагающие ценности'
 page.close();print('ALD Russian page availability passed:',len(paths),'pages')
 for lang,label,go,heading,search,query_result,quiz,question,gravity,values in [
  ('fr','Français','C’est parti !','Explorer par thème','trous noirs','trou','Cinq questions du jour','Quelle force','Gravité','ASRB — Valeurs fondatrices'),
  ('es','Español','¡A explorar!','Explorar por tema','agujeros negros','agujero','Cinco preguntas del día','¿Qué fuerza','Gravedad','ASRB — Valores fundacionales')
 ]:
  for width in (390,1366):
   page=browser.new_page(viewport={'width':width,'height':844});page.route('**/*',route)
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(base+'/')
   assert page.locator('[data-language]').count()==6
   page.get_by_role('button',name=label,exact=True).click()
   page.get_by_role('button',name=go).click()
   page.wait_for_function("window.ALD?.active === "+json.dumps(lang))
   assert page.evaluate("localStorage.getItem('asrb.language.v1')")==lang
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   assert page.locator('.ald-translation-note').is_visible()
   page.locator('#term').fill(search);page.locator('#term').press('Enter')
   page.wait_for_url('**/research/?q=*')
   page.wait_for_function("window.ALD?.active === "+json.dumps(lang)+" && document.getElementById('archive').getAttribute('aria-busy') === 'false'")
   assert page.locator('#divisions h2').inner_text()==heading
   page.locator('#q').fill(search)
   assert page.locator('#list .row').count()>0
   assert query_result in page.locator('#list .row').first.inner_text().lower()
   page.locator('#resetBriefs').click()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.goto(base+'/daily/')
   page.wait_for_function("document.documentElement.lang==="+json.dumps(lang))
   assert page.locator('h1').inner_text()==quiz
   page.locator('.answer').first.wait_for()
   page.wait_for_function("document.querySelector('#play h2')?.textContent.includes("+json.dumps(question)+")")
   assert page.locator('.answer').count()==4
   assert gravity in page.locator('.answer').nth(1).inner_text()
   page.locator('.answer').nth(1).click()
   page.locator('#next').wait_for()
   page.locator('#next').click()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.reload()
   page.wait_for_function("document.documentElement.lang==="+json.dumps(lang))
   assert page.locator('h1').inner_text()==quiz
   page.goto(base+'/values/')
   page.wait_for_function("document.documentElement.lang==="+json.dumps(lang))
   assert page.locator('h1').inner_text()==values
   assert page.locator('table tbody tr').count()==19
   page.locator('.ald-switch').click()
   page.get_by_role('button',name='English',exact=True).click()
   page.get_by_role('button',name='Let’s explore!').click()
   page.wait_for_function("document.documentElement.lang==='en'")
   assert page.locator('h1').inner_text()=='ASRB — Founding Values'
   assert not errors,errors
   page.close()
   print('ALD French/Spanish flow passed:',lang,width,flush=True)
  page=browser.new_page(viewport={'width':390,'height':844});page.route('**/*',route)
  page.goto(base+'/');page.evaluate("(lang)=>localStorage.setItem('asrb.language.v1',lang)",lang)
  for path in paths:
   route_path='/'+str(path.relative_to(Path.cwd()))
   page.goto(base+route_path,wait_until='domcontentloaded')
   page.wait_for_function("document.documentElement.lang==="+json.dumps(lang),timeout=10000)
   assert page.locator('.ald-switch').count()==1,route_path
   assert page.locator('.ald-translation-note').is_visible(),route_path
  page.close();print('ALD page availability passed:',lang,len(paths),'pages',flush=True)
 page=browser.new_page();page.route('**/*',route);page.goto(base+'/')
 page.get_by_role('button',name='Maybe later').click();page.reload();assert page.locator('#ald-welcome').is_hidden()
 assert page.evaluate('localStorage.getItem("asrb.language.v1")')=='dismissed'
 page.close();browser.close()
server.shutdown()
print('ALD tests passed without any live quiz writes.')
