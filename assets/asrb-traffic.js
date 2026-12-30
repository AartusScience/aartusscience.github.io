(()=> {
 const origin='https://aartusscience.org';
 if(location.origin!==origin)return;
 const key='asrb.analytics.exclude';
 const requestedOff=new URLSearchParams(location.search).get('asrb-traffic')==='off';
 function readExclusion(){
  try{return {off:localStorage.getItem(key)==='1',available:true};}
  catch{return {off:true,available:false};}
 }
 let saveFailed=false;
 function setExclusion(off){
  try{
   if(off)localStorage.setItem(key,'1');
   else localStorage.removeItem(key);
   const state=readExclusion();saveFailed=!state.available||state.off!==off;
  }catch{saveFailed=true;}
 }
 // An explicit opt-out request must never count, even when storage is unavailable.
 if(requestedOff)setExclusion(true);
 const automaticExclusion=()=>navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true||navigator.webdriver===true||
  /bot\b|bot\/|crawler|spider|slurp|headless|preview|facebookexternalhit|archive\.org|lighthouse|phantomjs/i.test(navigator.userAgent||'');
 const privacyPage=location.pathname==='/privacy/'||location.pathname==='/privacy'||location.pathname==='/privacy/index.html';
 if(privacyPage){
  // Keep the privacy/settings page entirely unmeasured.
  const offButton=document.getElementById('analytics-off'),onButton=document.getElementById('analytics-on');
  function show(){
   const state=readExclusion();
   const kind=!state.available?'unavailable':saveFailed?'failed':state.off?'off':automaticExclusion()?'automatic':'on';
   for(const value of ['unavailable','failed','off','automatic','on']){
    const el=document.getElementById('analytics-'+value+'-status');
    if(el)el.hidden=value!==kind;
   }
   if(offButton)offButton.disabled=!state.available||state.off;
   if(onButton)onButton.disabled=!state.available||!state.off;
   const controls=document.getElementById('analytics-controls');if(controls)controls.hidden=false;
   const fallback=document.getElementById('analytics-no-js');if(fallback)fallback.hidden=true;
  }
  if(offButton)offButton.addEventListener('click',()=>{setExclusion(true);show();});
  if(onButton)onButton.addEventListener('click',()=>{setExclusion(false);show();});
  // Remove the opt-out parameter on this unmeasured page so re-enabling survives a reload.
  if(requestedOff&&!saveFailed){try{const u=new URL(location.href);u.searchParams.delete('asrb-traffic');history.replaceState(history.state,'',u.pathname+u.search+u.hash);}catch{}}
  show();
  return;
 }
 let sent=false;
 function record(){
  if(sent||requestedOff||readExclusion().off||automaticExclusion()||document.visibilityState!=='visible'||document.prerendering)return;
  sent=true;
  // Send only the public page path; no cookies, query strings, referrers or visitor IDs.
  const url=new URL('https://aartusscience.goatcounter.com/count');
  url.searchParams.set('p',location.pathname);
  fetch(url.href,{method:'GET',mode:'no-cors',credentials:'omit',cache:'no-store',keepalive:true,referrerPolicy:'no-referrer'}).catch(()=>{});
 }
 document.addEventListener('visibilitychange',record);
 document.addEventListener('prerenderingchange',record);
 record();
})();
