/* Shared, reversible localization. English remains the source of truth.
   No visitor text, account data, or translation requests are sent to a model. */
(()=>{'use strict';
const key='asrb.language.v1', supported=['en','zh','de','ru','fr','es'], normalize=s=>String(s).replace(/\s+/gu,' ').trim();
let active='en', chosen='en', dictionary=Object.create(null), generated=Object.create(null), epoch=0, panel, langButton, notice, pending=false;
// Public research labels are six digits; URLs, storage, translations and option values retain their original keys.
const briefIdPattern=/\bASRB-\d{3,6}\b/;
const formatBriefIds=s=>String(s).replace(/\bASRB-(\d{3,6})\b/g,(_,id)=>'ASRB-'+id.padStart(6,'0'));
const dataPromises=new Map();
const languageTag=l=>l==='zh'?'zh-Hans':l;
const originalText=new WeakMap(), originalAttrs=new WeakMap();
const storage={get(){try{return localStorage.getItem(key)}catch{return null}},set(v){try{localStorage.setItem(key,v)}catch{}}};
const skip='script,style,svg,canvas,pre,code,noscript,textarea,[contenteditable],[data-ald-skip]';
const dynamicZh=[
 [/^(\d+) briefs$/,m=>m[1]+' 篇简报'],
 [/^(?:(\d+)–(\d+) of )?(\d+) research briefs?$/,m=>m[1]?m[1]+'–'+m[2]+' / 共 '+m[3]+' 篇研究简报':'共 '+m[3]+' 篇研究简报'],
 [/^Page (\d+) of (\d+)$/,m=>'第 '+m[1]+' / '+m[2]+' 页'],
 [/^(\d+) of 5 correct\. (Your points are saved\.|Guest round complete\.)$/,m=>'五问答对了 '+m[1]+' 问。'+(m[2]==='Your points are saved.'?'积分已保存。':'本次访客探索结束啦。')],
 [/^(\d+) of 5 correct$/,m=>'五问答对了 '+m[1]+' 问'],
 [/^(\d+) correct$/,m=>'答对 '+m[1]+' 问'],
 [/^(\d+) pts$/,m=>m[1]+' 积分'],
 [/^(\d+) \/ 100 points$/,m=>m[1]+' / 100 积分'],
 [/^(\d+[\d,]*) points to$/,m=>'距离下一称号还差 '+m[1]+' 积分'],
 [/^My profile · (.+)$/,m=>'我的探索记录 · '+lookup(m[1])],
 [/^More in (.+)$/,m=>'更多'+lookup(m[1])+'内容'],
 [/^Answer · (.+)$/,m=>'答案 · '+lookup(m[1])],
 [/^You chose (.+)$/,m=>'你的选择：'+lookup(m[1])],
 [/^(.+) ✓ Selected$/,m=>lookup(m[1])+' ✓ 已选择'],
 [/^Source · (.+)$/,m=>'来源 · '+m[1]],
 [/^((?:Practice · )?)(\d+) \/ 5 · (.+)$/,m=>(m[1]?'再次探索 · ':'')+m[2]+' / 5 · '+lookup(m[3])],
 [/^Play (\d{4}-\d\d-\d\d)$/,m=>'探索 '+m[1]+' 的五问'],
 [/^Progress toward (.+)$/,m=>'距离'+lookup(m[1])+'的进度'],
 [/^Revision (\d+) · (First publication|Updated) · AI-assisted summary, not peer reviewed\.$/,m=>'修订 '+m[1]+' · '+(m[2]==='First publication'?'首次发布':'已更新')+' · AI 辅助整理，未经同行评审。']
];
const dynamicDe=[
 [/^(\d+) briefs$/,m=>m[1]+' Forschungsbeiträge'],
 [/^(?:(\d+)–(\d+) of )?(\d+) research briefs?$/,m=>m[1]?m[1]+'–'+m[2]+' von '+m[3]+' Forschungsbeiträgen':m[3]+' Forschungsbeiträge'],
 [/^Page (\d+) of (\d+)$/,m=>'Seite '+m[1]+' von '+m[2]],
 [/^(\d+) of 5 correct\. (Your points are saved\.|Guest round complete\.)$/,m=>m[1]+' von 5 richtig. '+(m[2]==='Your points are saved.'?'Deine Punkte wurden gespeichert.':'Deine Runde als Gast ist beendet.')],
 [/^(\d+) of 5 correct$/,m=>m[1]+' von 5 richtig'],
 [/^(\d+) correct$/,m=>m[1]+' richtig'],
 [/^(\d+) pts$/,m=>m[1]+' Pkt.'],
 [/^(\d+) \/ 100 points$/,m=>m[1]+' / 100 Punkte'],
 [/^(\d+[\d,]*) points to$/,m=>'Noch '+m[1]+' Punkte bis'],
 [/^My profile · (.+)$/,m=>'Mein Profil · '+lookup(m[1])],
 [/^More in (.+)$/,m=>'Mehr zum Thema '+lookup(m[1])],
 [/^Answer · (.+)$/,m=>'Antwort · '+lookup(m[1])],
 [/^You chose (.+)$/,m=>'Deine Wahl: '+lookup(m[1])],
 [/^(.+) ✓ Selected$/,m=>lookup(m[1])+' ✓ Ausgewählt'],
 [/^Source · (.+)$/,m=>'Quelle · '+m[1]],
 [/^((?:Practice · )?)(\d+) \/ 5 · (.+)$/,m=>(m[1]?'Übung · ':'')+m[2]+' / 5 · '+lookup(m[3])],
 [/^Play (\d{4}-\d\d-\d\d)$/,m=>'Spielen: '+m[1]],
 [/^Progress toward (.+)$/,m=>'Fortschritt bis '+lookup(m[1])],
 [/^Revision (\d+) · (First publication|Updated) · AI-assisted summary, not peer reviewed\.$/,m=>'Version '+m[1]+' · '+(m[2]==='First publication'?'Erstveröffentlichung':'Aktualisiert')+' · KI-gestützte Zusammenfassung, nicht begutachtet.']
];
const dynamicRu=[
 [/^(\d+) briefs$/,m=>'Материалы: '+m[1]],
 [/^(?:(\d+)–(\d+) of )?(\d+) research briefs?$/,m=>m[1]?m[1]+'–'+m[2]+' из '+m[3]:'Материалы: '+m[3]],
 [/^Page (\d+) of (\d+)$/,m=>'Страница '+m[1]+' из '+m[2]],
 [/^(\d+) of 5 correct\. (Your points are saved\.|Guest round complete\.)$/,m=>m[1]+' из 5 — верно. '+(m[2]==='Your points are saved.'?'Баллы сохранены.':'Гостевой раунд завершён.')],
 [/^(\d+) of 5 correct$/,m=>m[1]+' из 5 — верно'],
 [/^(\d+) correct$/,m=>'Верных ответов: '+m[1]],
 [/^(\d+) pts$/,m=>m[1]+' б.'],
 [/^(\d+) \/ 100 points$/,m=>m[1]+' / 100 баллов'],
 [/^(\d+[\d,]*) points to$/,m=>'До следующего звания: '+m[1]+' б.'],
 [/^My profile · (.+)$/,m=>'Мой профиль · '+lookup(m[1])],
 [/^More in (.+)$/,m=>'Ещё по теме: '+lookup(m[1])],
 [/^Answer · (.+)$/,m=>'Ответ · '+lookup(m[1])],
 [/^You chose (.+)$/,m=>'Ваш выбор: '+lookup(m[1])],
 [/^(.+) ✓ Selected$/,m=>lookup(m[1])+' ✓ Выбрано'],
 [/^Source · (.+)$/,m=>'Источник · '+m[1]],
 [/^((?:Practice · )?)(\d+) \/ 5 · (.+)$/,m=>(m[1]?'Тренировка · ':'')+m[2]+' / 5 · '+lookup(m[3])],
 [/^Play (\d{4}-\d\d-\d\d)$/,m=>'Играть: '+m[1]],
 [/^Progress toward (.+)$/,m=>'Прогресс: '+lookup(m[1])],
 [/^Revision (\d+) · (First publication|Updated) · AI-assisted summary, not peer reviewed\.$/,m=>'Версия '+m[1]+' · '+(m[2]==='First publication'?'Первая публикация':'Обновлено')+' · Подготовлено с помощью ИИ, без рецензирования.']
];

const dynamicFr=[
 [/^(\d+) briefs$/,m=>m[1]+' fiches'],
 [/^(?:(\d+)–(\d+) of )?(\d+) research briefs?$/,m=>m[1]?m[1]+'–'+m[2]+' sur '+m[3]+' fiches de recherche':m[3]+' fiches de recherche'],
 [/^Page (\d+) of (\d+)$/,m=>'Page '+m[1]+' sur '+m[2]],
 [/^(\d+) of 5 correct\. (Your points are saved\.|Guest round complete\.)$/,m=>m[1]+' sur 5 correctes. '+(m[2]==='Your points are saved.'?'Vos points sont enregistrés.':'Partie en mode invité terminée.')],
 [/^(\d+) of 5 correct$/,m=>m[1]+' bonnes réponses sur 5'],
 [/^(\d+) correct$/,m=>m[1]+' bonnes réponses'],
 [/^(\d+) pts$/,m=>m[1]+' pts'],
 [/^(\d+) \/ 100 points$/,m=>m[1]+' / 100 points'],
 [/^(\d+[\d,]*) points to$/,m=>m[1]+' points avant'],
 [/^My profile · (.+)$/,m=>'Mon profil · '+lookup(m[1])],
 [/^More in (.+)$/,m=>'En savoir plus : '+lookup(m[1])],
 [/^Answer · (.+)$/,m=>'Réponse · '+lookup(m[1])],
 [/^You chose (.+)$/,m=>'Votre choix : '+lookup(m[1])],
 [/^(.+) ✓ Selected$/,m=>lookup(m[1])+' ✓ Sélectionné'],
 [/^Source · (.+)$/,m=>'Source · '+m[1]],
 [/^((?:Practice · )?)(\d+) \/ 5 · (.+)$/,m=>(m[1]?'Entraînement · ':'')+m[2]+' / 5 · '+lookup(m[3])],
 [/^Play (\d{4}-\d\d-\d\d)$/,m=>'Jouer : '+m[1]],
 [/^Progress toward (.+)$/,m=>'Progression vers '+lookup(m[1])],
 [/^Revision (\d+) · (First publication|Updated) · AI-assisted summary, not peer reviewed\.$/,m=>'Révision '+m[1]+' · '+(m[2]==='First publication'?'Première publication':'Mise à jour')+' · Résumé assisté par IA, non évalué par les pairs.']
];
const dynamicEs=[
 [/^(\d+) briefs$/,m=>m[1]+' fichas'],
 [/^(?:(\d+)–(\d+) of )?(\d+) research briefs?$/,m=>m[1]?m[1]+'–'+m[2]+' de '+m[3]+' fichas de investigación':m[3]+' fichas de investigación'],
 [/^Page (\d+) of (\d+)$/,m=>'Página '+m[1]+' de '+m[2]],
 [/^(\d+) of 5 correct\. (Your points are saved\.|Guest round complete\.)$/,m=>m[1]+' de 5 correctas. '+(m[2]==='Your points are saved.'?'Tus puntos se han guardado.':'Ronda de invitado completada.')],
 [/^(\d+) of 5 correct$/,m=>m[1]+' respuestas correctas de 5'],
 [/^(\d+) correct$/,m=>m[1]+' respuestas correctas'],
 [/^(\d+) pts$/,m=>m[1]+' pts'],
 [/^(\d+) \/ 100 points$/,m=>m[1]+' / 100 puntos'],
 [/^(\d+[\d,]*) points to$/,m=>m[1]+' puntos para llegar a'],
 [/^My profile · (.+)$/,m=>'Mi perfil · '+lookup(m[1])],
 [/^More in (.+)$/,m=>'Más sobre '+lookup(m[1])],
 [/^Answer · (.+)$/,m=>'Respuesta · '+lookup(m[1])],
 [/^You chose (.+)$/,m=>'Tu elección: '+lookup(m[1])],
 [/^(.+) ✓ Selected$/,m=>lookup(m[1])+' ✓ Seleccionado'],
 [/^Source · (.+)$/,m=>'Fuente · '+m[1]],
 [/^((?:Practice · )?)(\d+) \/ 5 · (.+)$/,m=>(m[1]?'Práctica · ':'')+m[2]+' / 5 · '+lookup(m[3])],
 [/^Play (\d{4}-\d\d-\d\d)$/,m=>'Jugar: '+m[1]],
 [/^Progress toward (.+)$/,m=>'Progreso hacia '+lookup(m[1])],
 [/^Revision (\d+) · (First publication|Updated) · AI-assisted summary, not peer reviewed\.$/,m=>'Revisión '+m[1]+' · '+(m[2]==='First publication'?'Primera publicación':'Actualizado')+' · Resumen asistido por IA, sin revisión por pares.']
];
function lookup(source){const k=normalize(source);if(Object.hasOwn(dictionary,k))return dictionary[k];if(Object.hasOwn(generated,k))return generated[k];for(const [re,fn] of (({ru:dynamicRu,de:dynamicDe,zh:dynamicZh,fr:dynamicFr,es:dynamicEs}[active]||[]))){const m=k.match(re);if(m)return fn(m)}return k;}
function translate(s){if(active==='en')return formatBriefIds(s);const k=normalize(s);if(!k)return s;const tr=lookup(k);return formatBriefIds(tr===k?s:s.replace(/^\s*([\s\S]*?)\s*$/u,()=>s.match(/^\s*/u)[0]+tr+s.match(/\s*$/u)[0]));}
const eligible=el=>el&&!el.closest(skip);
function applyText(node){
 if(active==='en'&&!originalText.has(node)&&!briefIdPattern.test(node.data))return;
 const p=node.parentElement;if(!eligible(p))return;
 let rec=originalText.get(node);if(!rec||node.data!==rec.last){rec={source:node.data,last:node.data};originalText.set(node,rec);}
 // Options without a value derive their submission value from their text. Preserve it.
 if(p.tagName==='OPTION'&&!p.hasAttribute('value')&&translate(rec.source)!==rec.source)p.value=p.text;
 const result=translate(rec.source);rec.last=result;if(node.data!==result)node.data=result;
}
function applyAttrs(el){
 if(!eligible(el))return;let rec=originalAttrs.get(el);if(!rec&&active==='en'&&!['placeholder','aria-label','title','alt'].some(name=>briefIdPattern.test(el.getAttribute(name)||'')))return;if(!rec){rec={};originalAttrs.set(el,rec)}
 for(const name of ['placeholder','aria-label','title','alt']){
  if(!el.hasAttribute(name))continue;const v=el.getAttribute(name);
  let x=rec[name];if(!x||x.last!==v)x=rec[name]={source:v,last:v};
  const next=translate(x.source);x.last=next;if(v!==next)el.setAttribute(name,next);
 }
}
function walk(root){if(root.nodeType===Node.TEXT_NODE){applyText(root);return;}if(root.nodeType!==Node.ELEMENT_NODE||!eligible(root))return;
 applyAttrs(root);const walker=document.createTreeWalker(root,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,{acceptNode(n){if(n.nodeType===Node.ELEMENT_NODE&&n.matches(skip))return NodeFilter.FILTER_REJECT;return NodeFilter.FILTER_ACCEPT;}});
 for(let n; n=walker.nextNode();)n.nodeType===Node.TEXT_NODE?applyText(n):applyAttrs(n);
}
function refresh(){if(document.body)walk(document.body);const t=document.querySelector('title');if(t?.firstChild)applyText(t.firstChild);document.documentElement.lang=languageTag(active);}
async function getData(lang){
 if(!dataPromises.has(lang))dataPromises.set(lang,Promise.all([
  fetch('/assets/ald/curated-'+lang+'.json',{credentials:'same-origin'}).then(r=>{if(!r.ok)throw Error('dictionary');return r.json()}),
  fetch('/assets/ald/generated-'+lang+'.json',{credentials:'same-origin'}).then(r=>r.ok?r.json():{}).catch(()=>({}))
 ]).then(([a,b])=>({curated:a,generated:b.entries||{}})).catch(e=>{dataPromises.delete(lang);throw e}));
 return dataPromises.get(lang);
}
const msg={
 en:{heading:'Hello, curious explorer!',intro:'Curiosity speaks every language. Which one feels like home to you?',go:'Let’s explore!',later:'Maybe later',hint:'You can always change your language later.',close:'Close language selection',button:'Language',loading:'Loading language…',failed:'Could not load the language. Please try again. English remains available.'},
 zh:{heading:'你好，充满好奇心的探索者！',intro:'好奇心没有语言的界限。你想用哪种语言开启探索之旅呢？',go:'一起去探索吧！',later:'稍后再选',hint:'随时都可以切换语言哦。',close:'关闭语言选择',button:'语言',loading:'正在加载语言…',failed:'中文暂时无法加载，请稍后再试。你仍然可以使用英文。'},
 de:{heading:'Hallo, neugierige Entdecker!',intro:'Neugier kennt keine Sprachgrenzen. In welcher Sprache möchtest du auf Entdeckungsreise gehen?',go:'Los geht’s!',later:'Vielleicht später',hint:'Du kannst die Sprache jederzeit wechseln.',close:'Sprachauswahl schließen',button:'Sprache',loading:'Sprache wird geladen…',failed:'Deutsch konnte nicht geladen werden. Bitte versuche es erneut. Englisch bleibt verfügbar.'},
 ru:{heading:'Привет, любознательные исследователи!',intro:'Любознательность не знает языковых границ. На каком языке вам удобнее исследовать мир?',go:'Начнём!',later:'Может быть, позже',hint:'Язык можно изменить в любое время.',close:'Закрыть выбор языка',button:'Язык',loading:'Загрузка языка…',failed:'Не удалось загрузить русский язык. Попробуйте ещё раз. Английский по-прежнему доступен.'},
 fr:{heading:'Bonjour, esprits curieux !',intro:'La curiosité parle toutes les langues. Dans laquelle souhaitez-vous explorer le monde ?',go:'C’est parti !',later:'Peut-être plus tard',hint:'Vous pouvez changer de langue à tout moment.',close:'Fermer le choix de la langue',button:'Langue',loading:'Chargement de la langue…',failed:'Impossible de charger le français. Réessayez. L’anglais reste disponible.'},
 es:{heading:'¡Hola, exploradores curiosos!',intro:'La curiosidad habla todos los idiomas. ¿En cuál te gustaría explorar el mundo?',go:'¡A explorar!',later:'Quizá más tarde',hint:'Puedes cambiar el idioma en cualquier momento.',close:'Cerrar la selección de idioma',button:'Idioma',loading:'Cargando idioma…',failed:'No se pudo cargar el español. Inténtalo de nuevo. El inglés sigue disponible.'}
};
function make(tag,text,cls){const el=document.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el;}
function renderPanel(){
 const l=msg[chosen];panel.querySelector('h2').textContent=l.heading;panel.querySelector('.ald-intro').textContent=l.intro;
 panel.querySelector('.ald-go').textContent=l.go;panel.querySelector('.ald-later').textContent=l.later;panel.querySelector('.ald-hint').textContent=l.hint;
 panel.querySelector('.ald-close').setAttribute('aria-label',l.close);
 panel.querySelectorAll('[data-language]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.language===chosen))});
 panel.lang=languageTag(chosen);
}
function updateControl(){
 document.querySelectorAll('[data-ald-zh-only]').forEach(el=>el.hidden=active!=='zh');
 document.querySelectorAll('[data-ald-de-only]').forEach(el=>el.hidden=active!=='de');
 document.querySelectorAll('[data-ald-ru-only]').forEach(el=>el.hidden=active!=='ru');
 langButton.querySelector('span').textContent=msg[active].button;
 langButton.setAttribute('aria-label',msg[active].button+' / Language / 语言 / Deutsch / Русский / Français / Español');
 notice.hidden=active==='en';notice.lang=languageTag(active);
 const daily=location.pathname.replace(/\/$/,'')==='/daily';
 if(active==='zh')notice.textContent='简体中文 · ALD（Aartus Linguistic Directorate，ASRB 的语言部门）辅助翻译部分内容，可能尚未校订；未完成的内容保留英文。科学原文可随时通过语言按钮查看。'+(daily?' 每日五问的解析暂时可能保留英文。':'');
 if(active==='de')notice.textContent='Deutsch · ALD (Aartus Linguistic Directorate, die Sprachabteilung von ASRB) übersetzt die Inhalte automatisch. Manche Übersetzungen sind noch nicht redaktionell geprüft; noch nicht übersetzte Inhalte bleiben auf Englisch. Du kannst jederzeit zum Original wechseln.'+(daily?' Auch Erklärungen zum Quiz können noch auf Englisch erscheinen.':'');
 if(active==='fr')notice.textContent='Français · ALD (Aartus Linguistic Directorate, service linguistique d’ASRB) traduit automatiquement les contenus. Certaines traductions n’ont pas encore été vérifiées ; les contenus non traduits restent en anglais. Vous pouvez revenir à l’original à tout moment.'+(daily?' Les explications du quiz peuvent aussi rester en anglais.':'');
 if(active==='es')notice.textContent='Español · ALD (Aartus Linguistic Directorate, departamento lingüístico de ASRB) traduce automáticamente el contenido. Algunas traducciones aún no se han revisado; el contenido sin traducir permanece en inglés. Puedes volver al original en cualquier momento.'+(daily?' Las explicaciones del cuestionario también pueden aparecer en inglés.':'');
 if(active==='ru')notice.textContent='Русский · ALD (Aartus Linguistic Directorate, языковое подразделение ASRB) автоматически переводит материалы. Некоторые переводы ещё не проверены редакцией; непереведённые материалы остаются на английском. Вы всегда можете вернуться к оригиналу.'+(daily?' Объяснения к викторине также могут быть на английском.':'');
}
function closePanel(remember=true,focus=false){
 if(remember&&panel.open){epoch++;panel.querySelector('.ald-status').textContent=''}
 if(panel.open)panel.close();
 document.documentElement.classList.remove('ald-reserve-scrollbar');
 panel.hidden=true;
 langButton.setAttribute('aria-expanded','false');
 if(remember&&!supported.includes(storage.get()))storage.set('dismissed');
 if(focus)langButton.focus({preventScroll:true});
}
function openPanel(){
 chosen=active;renderPanel();panel.hidden=false;
 if(innerWidth>document.documentElement.clientWidth)document.documentElement.classList.add('ald-reserve-scrollbar');
 panel.showModal();
 langButton.setAttribute('aria-expanded','true');
 panel.querySelector('[data-language="'+chosen+'"]').focus({preventScroll:true});
}
async function changeLanguage(lang,{persist=true,hide=true}={}){
 if(!supported.includes(lang))return;const token=++epoch;const status=panel.querySelector('.ald-status');
 let data; if(lang!=='en'){status.textContent=msg[lang].loading;try{data=await getData(lang)}catch{if(token===epoch)status.textContent=msg[lang].failed;return;}}
 if(token!==epoch)return; if(data){dictionary=data.curated;generated=data.generated;} active=lang;status.textContent='';if(persist)storage.set(lang);refresh();updateControl();if(hide)closePanel(false,true);
 dispatchEvent(new CustomEvent('ald:languagechange',{detail:{language:active}}));
}
function init(){
 // A review date is evidence of an actual recorded check, never inferred from publication.
 if(/^\/research\/asrb-\d+[^/]+\/?$/.test(location.pathname)){
  const sources=document.querySelector("main article .note");
  if(sources){
   if(!sources.querySelector("[data-asrb-review]")){
    const status=make("p","Last reviewed: no separate source check recorded.");status.dataset.asrbReview="pending";sources.append(status);
   }
   const link=make("a","Corrections and source reviews");link.href="/corrections/";const row=make("p");row.append(link);sources.append(row);
  }
 }
 const nav=document.querySelector('#primary')||document.querySelector('header nav');const header=document.querySelector('header');
 langButton=make('button','','ald-switch');langButton.type='button';langButton.dataset.aldSkip='';
 langButton.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg><span>Language</span>';
 langButton.setAttribute('aria-expanded','false');langButton.setAttribute('aria-controls','ald-welcome');
 if(nav)nav.append(langButton);else{const wrap=make('div','','ald-standalone');wrap.dataset.aldSkip='';wrap.append(langButton);header?header.after(wrap):document.body.prepend(wrap)}
 panel=make('dialog','','ald-panel');panel.id='ald-welcome';panel.dataset.aldSkip='';panel.hidden=true;langButton.setAttribute('aria-haspopup','dialog');panel.setAttribute('aria-labelledby','ald-title');
 panel.innerHTML='<button class="ald-close" type="button">×</button><h2 id="ald-title"></h2><p class="ald-intro"></p><div class="ald-choices" role="group" aria-label="Language / 语言 / Deutsch / Русский / Français / Español"><button type="button" data-language="en" lang="en">English</button><button type="button" data-language="zh" lang="zh-Hans">简体中文</button><button type="button" data-language="de" lang="de">Deutsch</button><button type="button" data-language="ru" lang="ru">Русский</button><button type="button" data-language="fr" lang="fr">Français</button><button type="button" data-language="es" lang="es">Español</button></div><div class="ald-actions"><button type="button" class="ald-go"></button><button type="button" class="ald-later"></button></div><p class="ald-hint"></p><p class="ald-status" role="status"></p>';
 if(header)header.after(panel);else document.body.prepend(panel);
 notice=make('aside','','ald-translation-note');notice.dataset.aldSkip='';notice.hidden=true;
 panel.after(notice);
 langButton.onclick=()=>panel.hidden?openPanel():closePanel(true,true);
 panel.querySelector('.ald-close').onclick=panel.querySelector('.ald-later').onclick=()=>closePanel(true,true);
 panel.querySelectorAll('[data-language]').forEach(b=>b.onclick=()=>{chosen=b.dataset.language;renderPanel()});
 panel.querySelector('.ald-go').onclick=()=>changeLanguage(chosen);
 panel.addEventListener('cancel',e=>{e.preventDefault();closePanel(true,true)});
 function outside(e){
  const r=panel.getBoundingClientRect();
  return e.target===panel&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom);
 }
 let backdropPress=false;
 panel.addEventListener('pointerdown',e=>{backdropPress=outside(e)});
 panel.addEventListener('click',e=>{if(backdropPress&&outside(e))closePanel(true,true);backdropPress=false});
 refresh();updateControl();const saved=storage.get();
 if(supported.includes(saved)&&saved!=='en')changeLanguage(saved,{persist:false,hide:false});
 else if(saved!=='en'&&saved!=='dismissed'){
  storage.set('dismissed');
  if(storage.get()==='dismissed')openPanel();
 }
 const observer=new MutationObserver(records=>{
  for(const r of records){
   if(r.type==='characterData')applyText(r.target);
   else if(r.type==='attributes')applyAttrs(r.target);
   else for(const n of r.addedNodes)walk(n);
  }
 });
 observer.observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['placeholder','aria-label','title','alt']});
 addEventListener('storage',e=>{if(e.key===key&&supported.includes(e.newValue)&&e.newValue!==active)changeLanguage(e.newValue,{persist:false,hide:false})});
}
window.ALD={get active(){return active},t:translate,normalize,formatBriefIds};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
