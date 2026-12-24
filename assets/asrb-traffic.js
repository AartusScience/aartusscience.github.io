(()=> {
 if(navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true)return;
 let sent=false;
 function record(){
 if(sent||document.visibilityState!=='visible'||document.prerendering)return;
 sent=true;
 let visit=false;
 const day=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 // Tab-scoped marker only; no ID, cookie or persistent storage.
 try{const key='asrb.visit.day';visit=sessionStorage.getItem(key)!==day;sessionStorage.setItem(key,day)}catch{}
 if(location.origin!=='https://aartusscience.org')visit=false; // quiz page reached from separate origin; count views without double-counting visits
 fetch('https://asrb.aartusscience.chatgpt.site/api/traffic',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify({path:location.pathname,visit}),credentials:'omit',keepalive:true,referrerPolicy:'no-referrer'}).catch(()=>{});
 }
 if(document.visibilityState==='visible')record();else document.addEventListener('visibilitychange',record);
})();
