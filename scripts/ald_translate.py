"""ALD independent translation. Only public repository text and public quiz GETs.
Run with --plan first; no model or network inference is invoked in planning.
Machine translations remain labeled, and nonvalidated entries retain English.
"""
from argparse import ArgumentParser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from datetime import datetime
import json, re, time, tempfile
from ald_install import install, public_pages

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/ald'
API='https://asrb.aartusscience.chatgpt.site/api/daily'
SKIP={'script','style','svg','canvas','pre','code','noscript','textarea'}
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
def norm(s): return ' '.join(s.split())
def readable(s):
    return bool(re.search('[A-Za-z]{2,}',s)) and 2<=len(s)<=3500 and not re.fullmatch(r'(?:ASRB[- ]?\d*[A-Z]?|https?://\S+|\S+@\S+|[A-Z]{2,8})',s)
class Extract(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.text=[]
    def add(self,s): 
        s=norm(s)
        if readable(s):self.text.append(s)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        skip=tag in SKIP or 'data-ald-skip' in a or any(k.startswith('data-ald-') and k.endswith('-only') for k in a)
        if tag not in VOID:self.stack.append((tag,skip))
        if not skip and not any(x[1] for x in self.stack):
            for name in ('placeholder','aria-label','title','alt'):
                if a.get(name):self.add(a[name])
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs);self.handle_endtag(tag)
    def handle_endtag(self,tag):
        tags=[x[0] for x in self.stack]
        if tag in tags:
            index=len(tags)-1-tags[::-1].index(tag);del self.stack[index:]
    def handle_data(self,d):
        if not any(x[1] for x in self.stack):self.add(d)

def load(path):return json.loads(path.read_text())
def extract(path):
    p=Extract();p.feed(path.read_text());return p.text
def read_quiz(query=''):
    # Anonymous, read-only request; never cookies, account tokens, progress or POST.
    req=Request(API+query,headers={'Accept':'application/json','User-Agent':'ASRB-ALD/1.0','Origin':'https://aartusscience.org'})
    with urlopen(req,timeout=18) as resp:
        if resp.status!=200:raise ValueError('quiz HTTP failure')
        return json.load(resp)

def quiz_strings(max_days):
    out=[]
    try:
        today=read_quiz()
        editions=[today]
        if max_days>1:
            archive=read_quiz('?archive')
            dates=sorted(set(d for d in archive.get('dates',[]) if isinstance(d,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',d)),reverse=True)
            for day in [d for d in dates if d!=today.get('day')][:max_days-1]:
                try:
                    payload=read_quiz('?'+urlencode({'day':day}))
                    if payload.get('day')==day:editions.append(payload)
                except Exception: print('Archive edition unavailable; leaving original English',day)
        for payload in editions:
            items=payload.get('items')
            if not isinstance(items,list) or len(items)!=5:continue
            for item in items:
                # Allowlist only. Never save, print or translate answer keys/explanations,
                # session identifiers, user/account data, or a scored response.
                if not isinstance(item,dict):continue
                opts=item.get('options')
                if not isinstance(opts,list) or len(opts)!=4 or not all(isinstance(x,str) for x in opts):continue
                for s in [item.get('topic'),item.get('question'),*opts]:
                    if isinstance(s,str) and readable(norm(s)):out.append(norm(s))
    except Exception as e:print('Public Daily Five GET unavailable; will retry a later run:',type(e).__name__)
    return out

def candidates(max_days,quiz_fixture=None):
    items=[]
    if quiz_fixture:
        j=load(Path(quiz_fixture))
        for q in j['items']:
            for s in [q['topic'],q['question'],*q['options']]:
                if readable(norm(s)):items.append(norm(s))
    else:items+=quiz_strings(max_days)
    # prioritize the daily game, homepage, and article body; then other activities.
    pages=[ROOT/'index.html',ROOT/'daily/index.html',*sorted((ROOT/'research').glob('*/index.html'),reverse=True)]
    pages += [p for p in public_pages(ROOT) if p not in pages]
    for p in pages:items+=extract(p)
    return list(dict.fromkeys(items))

def numbers(s):return re.findall(r'(?<![A-Za-z])[-+]?\d+(?:[.,]\d+)*',s)
def placeholders(s):return sorted(re.findall(r'\{[^{}]+\}|%[sd]|\$\{[^{}]+\}',s))
DE_FORMS={
 'black hole':r'schwarz\w*\s+l[oö]ch',
 'dark matter':r'dunkl\w*\s+materie',
 'dark energy':r'dunkl\w*\s+energie',
 'cosmic inflation':r'kosmisch\w*\s+inflation',
 'gravitational lensing':r'gravitationslins'
}
RU_FORMS={
 'black hole':r'ч[её]рн\w*\s+дыр', 'event horizon':r'горизонт\w*\s+событи',
 'dark matter':r'т[её]мн\w*\s+матери', 'dark energy':r'т[её]мн\w*\s+энерги',
 'neutron star':r'нейтрон\w*\s+зв[её]зд', 'Hawking radiation':r'излучени\w*\s+Хокинг',
 'cosmic inflation':r'космическ\w*\s+инфляци', 'antimatter':r'антиматери',
 'gravitational wave':r'гравитационн\w*\s+волн', 'gravitational lensing':r'гравитационн\w*\s+линзирован',
 'plate tectonics':r'тектоник\w*\s+плит', 'quantum mechanics':r'квантов\w*\s+механик',
 'sonic boom':r'звуков\w*\s+удар', 'supersonic':r'сверхзвуков',
 'turbulence':r'турбулент', 'plasma':r'плазм', 'speed of light':r'скорост\w*\s+света',
 'atomic clock':r'атомн\w*\s+час', 'microwave':r'микроволн', 'light-year':r'светов\w*\s+лет|светов\w*\s+год',
 'branchial heart':r'жаберн\w*\s+серд', 'antihydrogen':r'антиводород', 'asteroid':r'астероид'
}
LATIN_FORMS={
 'fr':{'black hole':r'trous? noirs?', 'neutron star':r'étoiles? à neutrons', 'gravitational wave':r'ondes? gravitationnelles?', 'event horizon':r'horizons? des événements', 'sonic boom':r'bangs? soniques?'},
 'es':{'black hole':r'agujeros? negros?', 'neutron star':r'estrellas? de neutrones', 'event horizon':r'horizontes? de sucesos', 'gravitational wave':r'ondas? gravitacionales?', 'sonic boom':r'estampidos? sónicos?'}
}
def number_values(s,language):
    # Normalize locale-specific decimal/grouping separators without changing values.
    from decimal import Decimal, InvalidOperation
    try:
        return sorted(Decimal(n.replace('.','').replace(',','.')) if language in ('de','ru','fr','es') else Decimal(n.replace(',','')) for n in numbers(s))
    except InvalidOperation:return None
def validate(src,output,glossary,language='zh'):
    val=output.strip()
    if not val or len(val)>max(80,len(src)*3):return False
    if language=='ru' and not re.search(r'[А-Яа-яЁё]',val):return False
    if language=='zh' and not re.search(r'[\u3400-\u9fff]',val):return False
    if language in ('de','fr','es'):
        if not re.search(r'[A-Za-zÀ-ÿ]',val) or re.search(r'[\u3400-\u9fff]',val):return False
        if norm(val).casefold()==norm(src).casefold() and len(src.split())>=4:return False
    if '<' in val or '>' in val or '```' in val or '[Source Text]' in val or '翻译任务' in val:return False
    if sorted(numbers(src))!=sorted(numbers(val)):
        if language not in ('de','ru','fr','es') or number_values(src,'en') is None or number_values(src,'en')!=number_values(val,language):return False
    if placeholders(src)!=placeholders(val):return False
    for en,z in glossary.items():
        # Terminology matching whole English words; singular/plural handled separately.
        if re.search(r'(?<![A-Za-z])'+re.escape(en)+r'(?:s)?(?![A-Za-z])',src,re.I):
            if language=='zh' and z not in val:return False
            if language=='de' and not re.search(DE_FORMS.get(en,re.escape(z)),val,re.I):return False
            if language=='ru' and not re.search(RU_FORMS.get(en,re.escape(z)),val,re.I):return False
            if language in ('fr','es') and not re.search(LATIN_FORMS[language].get(en,re.escape(z)),val,re.I):return False
    return True

MONTHS={m:i for i,m in enumerate(('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'),1)}
def format_date(src,language='zh'):
    m=re.fullmatch(r'(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})',src)
    if m and m[2] in MONTHS:
        if language=='de':
            months=('Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember')
            return f'{int(m[1])}. {months[MONTHS[m[2]]-1]} {m[3]}'
        if language=='ru':
            months=('января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря')
            return f'{int(m[1])} {months[MONTHS[m[2]]-1]} {m[3]}'
        if language=='fr':
            months=('janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre')
            return f'{int(m[1])} {months[MONTHS[m[2]]-1]} {m[3]}'
        if language=='es':
            months=('enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre')
            return f'{int(m[1])} de {months[MONTHS[m[2]]-1]} de {m[3]}'
        return f'{m[3]}年{MONTHS[m[2]]}月{int(m[1])}日'
    return None

def translate_one(llm,src,glossary,language='zh'):
    date=format_date(src,language)
    if date:return date
    refs=[f'{en} = {zh}' for en,zh in glossary.items() if re.search(r'(?<![A-Za-z])'+re.escape(en)+r'(?:s)?(?![A-Za-z])',src,re.I)]
    prompt='Translate the following English text into natural Simplified Chinese for a welcoming science website. Return ONLY the translation. Preserve scientific meaning, negation, uncertainty, names, formulas, and every number. Do not add information. Natural Chinese, not schoolwork.'
    if language=='de':prompt='Translate the following English text into natural, idiomatic German for a welcoming science website. Use du when directly addressing the reader. Output ONLY the translation. Preserve all scientific meaning, uncertainty, negation, units, formulas, names and numbers. Do not add or omit information. Avoid awkward literal translation.'
    if language=='ru':prompt='Translate the following English text into natural, fluent Russian for a welcoming science website. Address readers respectfully with вы when appropriate. Output ONLY the translation. Preserve the scientific meaning, uncertainty, negation, names, units, formulas and numbers exactly. Do not add or omit information.'
    if language=='fr':prompt='Translate the following English text into natural, neutral international French for a welcoming science website. Address the reader with vous. Return ONLY the translation. Preserve scientific meaning, negations, uncertainty, formulas, names, units and all numbers. Do not add or omit information.'
    if language=='es':prompt='Translate the following English text into natural, neutral international Spanish for a welcoming science website. Address the reader with tú. Return ONLY the translation. Preserve scientific meaning, negations, uncertainty, formulas, names, units and all numbers. Do not add or omit information.'
    if refs:prompt+=' Terminology: '+'; '.join(refs)+'.'
    prompt+='\n'+src
    result=llm.create_chat_completion(messages=[{'role':'user','content':prompt}],temperature=0.0,max_tokens=min(1536,max(100,len(src)*2)))
    c=result['choices'][0];val=c['message']['content'].strip()
    return val if c['finish_reason']=='stop' and validate(src,val,glossary,language) else None

def test_new_page(llm,glossary,language='zh'):
    # A genuinely new isolated article: no fixture or cache covers this sentence.
    # Never publishes the test page or its translation.
    with tempfile.TemporaryDirectory(prefix='ald-new-') as tmp:
        root=Path(tmp)
        page=root/'research'/'new-probe'/'index.html'
        page.parent.mkdir(parents=True)
        source='A neutron star can rotate hundreds of times each second.'
        page.write_text('<!doctype html><html lang="en"><head><title>New science page</title></head><body><h1>'+source+'</h1></body></html>')
        assert install(root)==[page] and not install(root)
        assert source in extract(page)
        val=translate_one(llm,source,glossary,language)
        assert val and ('中子星' in val if language=='zh' else 'neutronenstern' in val.casefold() if language=='de' else bool(re.search(RU_FORMS['neutron star'] if language=='ru' else LATIN_FORMS[language]['neutron star'],val,re.I))), 'New article model translation failed'
        assert source in page.read_text(), 'English original changed'
        print('ALD new-page test passed: newly added HTML receives controls; novel scientific text translated independently:',val,flush=True)

def main():
    p=ArgumentParser();p.add_argument('--language',choices=['zh','de','ru','fr','es'],default='zh');p.add_argument('--plan',action='store_true');p.add_argument('--model');p.add_argument('--limit',type=int,default=120);p.add_argument('--archive-days',type=int,default=4);p.add_argument('--quiz-fixture');p.add_argument('--plan-file',default='/tmp/ald-plan.json');p.add_argument('--threads',type=int,default=4);p.add_argument('--verify-new-page',action='store_true');a=p.parse_args()
    curated=load(ASSETS/f'curated-{a.language}.json'); data=load(ASSETS/f'generated-{a.language}.json')
    entries=data['entries'];glossary=load(ASSETS/('science-glossary.json' if a.language=='zh' else f'science-glossary-{a.language}.json'))
    if a.plan:
        todo=[s for s in candidates(a.archive_days,a.quiz_fixture) if s not in curated and s not in entries]
        Path(a.plan_file).write_text(json.dumps(todo,ensure_ascii=False))
        print(f'ALD {a.language}: {len(todo)} missing public strings; {len(entries)} machine translated; {len(curated)} curated')
        return
    if not a.model:raise SystemExit('--model is required for generation')
    from llama_cpp import Llama
    todo=load(Path(a.plan_file))
    # Rotate repeatedly rejected entries to the back. A changed source string receives a new key.
    rejected=set(data.get('retry',[]));todo=sorted(todo,key=lambda s:s in rejected)[:a.limit]
    if not todo and not a.verify_new_page:return
    llm=Llama(model_path=a.model,n_ctx=4096,n_threads=a.threads,n_threads_batch=a.threads,n_gpu_layers=0,verbose=False)
    if a.verify_new_page:test_new_page(llm,glossary,a.language)
    start=time.monotonic();good=0;bad=[]
    for src in todo:
        try:
            val=translate_one(llm,src,glossary,a.language)
            if val:
                entries[src]=val;rejected.discard(src);good+=1
            else:bad.append(src);rejected.add(src)
        except Exception as e:bad.append(src);rejected.add(src);print('Skipped one string:',type(e).__name__)
        if (good+len(bad))%20==0:print(f'ALD processed {good+len(bad)}: accepted {good}, held {len(bad)}',flush=True)
    data.update(version=1,entries=dict(sorted(entries.items())),retry=sorted(rejected))
    output=ASSETS/f'generated-{a.language}.json';temp=output.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');temp.replace(output)
    print(f'ALD {a.language} accepted {good}, held {len(bad)} for later review in {time.monotonic()-start:.1f}s. Total: {len(entries)}; remaining in this plan: {max(0,len(load(Path(a.plan_file)))-good)}')
if __name__=='__main__':main()
