'use strict';
const $=id=>document.getElementById(id);
const briefKey=value=>{const m=String(value||'').match(/^ASRB-(\d{3,6})$/i);return m?'ASRB-'+String(Number(m[1])).padStart(3,'0'):null};
const publicBriefId=value=>{const key=briefKey(value);return key?'ASRB-'+key.slice(5).padStart(6,'0'):value};
function route(){
 const [section,query='']=location.hash.slice(1).split('?');
 const key=['archive','contacts'].includes(section)?section:'idea';
 const legacy=new URLSearchParams(location.search).get('brief');
 return {key,brief:briefKey(new URLSearchParams(query).get('brief')||legacy)};
}
function show(){
 const {key,brief}=route();
 if(Object.hasOwn(briefs,brief)&&Array.from($('brief').options).some(o=>o.value===brief)){$('brief').value=brief;$('field').value=briefs[brief][1]}

 document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==key);
 document.querySelectorAll('nav a').forEach(a=>a.hash==='#'+key?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 window.scrollTo(0,0);
}
const fields=[...new Set(Object.values(briefs).map(b=>b[1]))];
for(const [key,[title]] of Object.entries(briefs))$('brief').add(new Option(key+' · '+title,key));
fields.forEach(f=>$('field').add(new Option(f)));
const offices=[
['Canadian Space Agency','Use Public enquiries for Canadian missions, satellites and space programs.','https://www.asc-csa.gc.ca/eng/contact.asp','Public enquiries',['Aerospace Engineering','Earth Sciences','Astrophysics']],
['NASA','Ask about aerospace or space research. Keep it to 250 characters and omit links.','https://www.nasa.gov/forms/submit-a-question-for-nasa/','Ask NASA',['Aerospace Engineering','Earth Sciences','Astrophysics','Computational Simulations']],
['US Geological Survey','Ask a science question about earthquakes, volcanoes, geology or water data.','https://answers.usgs.gov/','Ask USGS',['Earth Sciences','Computational Simulations']],
['Perimeter Institute','General inquiries about theoretical physics programs in Waterloo. Call +1 519-569-7600.','https://perimeterinstitute.ca/contact-us','Office details',['Theoretical Physics','Cosmology','Astrophysics']],
['CERN','For general inquiries about particle physics programs, email cern.reception@cern.ch.','https://home.cern/contact/','Contact CERN',['Theoretical Physics','Cosmology','Computational Simulations']],
['Galaxy Zoo · Tidal Tales','Help classify galaxy images from Euclid. This is a public research project.','https://science.nasa.gov/citizen-science/tidal-tales/','Join the project',['Astrophysics','Cosmology','Computational Simulations']]
];
function el(parent,tag,t){const x=document.createElement(tag);x.textContent=t;parent.append(x);return x}
function directory(){
 $('directory').replaceChildren();
 for(const [name,desc,url,label,tags] of offices){
 if($('field').selectedIndex&&typeof tags[0]==='string'&&!tags.includes($('field').value))continue;
 const a=el($('directory'),'article','');el(a,'h3',name);el(a,'p',desc);el(a,'a',label+' ↗').href=url;
 if(name==='CERN')el(a,'a',' · Email reception').href='mailto:cern.reception@cern.ch';
 if(name.startsWith('Perimeter'))el(a,'a',' · Call office').href='tel:+15195697600';
 }}
$('field').onchange=directory;
function syncRoute(){show();directory()}
addEventListener('hashchange',syncRoute);syncRoute();
function mail(title,body){
 $('subject').textContent=title;$('body').value=body;$('notice').textContent='';
 const url='mailto:asrb.inquiries@gmail.com?subject='+encodeURIComponent(title)+'&body='+encodeURIComponent(body);
 $('compose').href=url;$('compose').hidden=url.length>1900;
 $('compose').style.display=url.length>1900?'none':'';
 if(url.length>1900)$('notice').textContent='Long draft. Copy the text into your email app.';
 $('preview').showModal();
}
$('close').onclick=()=>$('preview').close();
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('body').value);$('notice').textContent='Copied.'}catch{$('body').select();$('notice').textContent='Use your device’s Copy command.'}};
const f=$('proposal');
f.onsubmit=e=>{
 e.preventDefault();const data=Object.fromEntries(new FormData(f));
 mail('ASRB idea · '+data.Title,Object.entries(data).map(([k,v])=>k+' — '+(k==='brief'?publicBriefId(v):v)).join('\n\n'));
};
const storage='asrb.idea.v1';
function historyList(){
 const list=$('versions');list.replaceChildren();
 try{
 const drafts=JSON.parse(localStorage.getItem(storage)||'[]');
 drafts.forEach(({time,data},i)=>{
 let b=el(list,'button','Restore · '+data.Title+' · '+time);b.type='button';
 b.onclick=()=>{for(const [k,v] of Object.entries(data))$('proposal').elements.namedItem(k).value=v;$('status').textContent='Draft restored.'};
 });
 if(drafts.length){const b=el(list,'button','Delete saved drafts');b.type='button';b.onclick=()=>{if(confirm('Remove all saved idea drafts from this browser?')){localStorage.removeItem(storage);historyList();$('status').textContent='Saved drafts deleted.'}}}
 }catch{$('status').textContent='Draft storage unavailable.'}
}
historyList();
$('save').onclick=()=>{
 const data=Object.fromEntries(new FormData($('proposal')));
 if(!data.Title.trim()){$('status').textContent='Give your draft a title first.';return}
 try{const a=JSON.parse(localStorage.getItem(storage)||'[]');a.unshift({time:new Date().toLocaleString(),data});localStorage.setItem(storage,JSON.stringify(a));historyList();$('status').textContent='Saved in this browser only.'}
 catch{$('status').textContent='Could not save. Copy your text before leaving.'}
};
async function archive(){
 try{
 const res=await fetch('archive.json',{cache:'no-cache'});if(!res.ok)throw Error();
 const rows=await res.json();
 function draw(){
 $('entries').replaceChildren();
 const matches=rows.filter(r=>JSON.stringify(r).toLowerCase().includes($('filter').value.trim().toLowerCase()));
 $('count').textContent=matches.filter(r=>!r.example).length+' published ideas matching this search. '+(matches.some(r=>r.example)?'An illustrative example appears below.':'');
 for(const row of matches){
 const a=el($('entries'),'article','');
 el(a,'div',(row.example?'Worked example · ':'')+row.id+' · '+row.topic+' · '+row.status).className='tag';
 el(a,'h3',row.title);
 row.revisions.forEach(({date,idea,test,evidence},i)=>{
 const d=el(a,'details','');d.open=i===row.revisions.length-1;
 el(d,'summary','Version '+(i+1)+' · '+date);el(d,'p',idea);el(d,'p',test);if(evidence)el(d,'p',evidence)
 });
 el(a,'b',row.example?'Example discussion':'Discussion');
 row.comments.forEach(c=>el(a,'p',c));
 if(!row.example){
 const d=el(a,'details','');el(d,'summary','Respond or suggest a revision');
 const label=el(d,'label','Your reasoning and supporting evidence');const t=el(label,'textarea','');t.maxLength=1000;
 el(d,'p','By submitting you allow ASRB to publish this response anonymously after moderation. Omit personal details.');
 el(d,'button','Preview response').onclick=()=>{if(t.value.trim())mail('ASRB response · '+row.id,t.value+'\n\nMay publish anonymously after moderation.');else t.focus()};
 }else el(a,'a','Try your own question →').href='#idea';
 }}
 $('filter').oninput=draw;draw();
 }catch{$('count').textContent='The archive could not load. Refresh to try again.'}
}
archive();
