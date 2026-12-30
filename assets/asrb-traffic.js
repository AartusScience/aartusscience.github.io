(()=> {
 const origin='https://aartusscience.org';
 if(location.origin!==origin)return;
 const key='asrb.analytics.exclude',maintenanceKey='asrb.analytics.maintenance';
 const params=new URLSearchParams(location.search);
 // Preserve the original visitor opt-out link and saved preference.
 const requestedOff=params.get('asrb-traffic')==='off';
 const maintenanceAction=params.get('asrb-maintenance');
 const privacyPage=location.pathname==='/privacy/'||location.pathname==='/privacy'||location.pathname==='/privacy/index.html';
 const maintenanceRequested=maintenanceAction==='on'||maintenanceAction==='off';
 function readExclusion(){
  try{return {off:localStorage.getItem(key)==='1',maintenance:localStorage.getItem(maintenanceKey)==='1',available:true};}
  catch{return {off:true,maintenance:true,available:false};}
 }
 function savePreference(storageKey,off){
  try{
   if(off)localStorage.setItem(storageKey,'1');
   else localStorage.removeItem(storageKey);
   return (localStorage.getItem(storageKey)==='1')===off;
  }catch{return false;}
 }
 let saveFailed=false,maintenanceFailed=false;
 function setExclusion(off){saveFailed=!savePreference(key,off);}
 // An explicit exclusion request must never count, even when storage is unavailable.
 if(requestedOff)setExclusion(true);
 // Maintenance mode is independent of the visitor's choice. Only the unmeasured
 // settings page can turn it off, and neither action changes the visitor key.
 if(maintenanceAction==='on'||(privacyPage&&maintenanceAction==='off')){
  maintenanceFailed=!savePreference(maintenanceKey,maintenanceAction==='on');
 }
 const automaticExclusion=()=>navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true||navigator.webdriver===true||
  /bot\b|bot\/|crawler|spider|slurp|headless|preview|facebookexternalhit|archive\.org|lighthouse|phantomjs/i.test(navigator.userAgent||'');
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
   for(const [id,visible] of [
    ['maintenance-active-status',state.available&&state.maintenance],
    ['maintenance-inactive-status',state.available&&!state.maintenance&&maintenanceAction==='off'&&!maintenanceFailed],
    ['maintenance-failed-status',maintenanceFailed]
   ]){
    const el=document.getElementById(id);if(el)el.hidden=!visible;
   }
   if(offButton)offButton.disabled=!state.available||state.off;
   if(onButton)onButton.disabled=!state.available||!state.off;
   const controls=document.getElementById('analytics-controls');if(controls)controls.hidden=false;
   const fallback=document.getElementById('analytics-no-js');if(fallback)fallback.hidden=true;
  }
  if(offButton)offButton.addEventListener('click',()=>{setExclusion(true);show();});
  if(onButton)onButton.addEventListener('click',()=>{setExclusion(false);show();});
  // Remove successfully applied commands so reloading cannot undo a later choice.
  if(requestedOff&&!saveFailed||maintenanceRequested&&!maintenanceFailed){
   try{
    const u=new URL(location.href);
    if(requestedOff&&!saveFailed)u.searchParams.delete('asrb-traffic');
    if(maintenanceRequested&&!maintenanceFailed)u.searchParams.delete('asrb-maintenance');
    history.replaceState(history.state,'',u.pathname+u.search+u.hash);
   }catch{}
  }
  show();
  return;
 }
 let sent=false;
 function record(){
  const state=readExclusion();
  if(sent||requestedOff||maintenanceRequested||state.off||state.maintenance||automaticExclusion()||document.visibilityState!=='visible'||document.prerendering)return;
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
