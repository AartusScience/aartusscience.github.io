(()=> {
 const mainOrigin='https://aartusscience.org';
 const quizOrigin='https://asrb.aartusscience.chatgpt.site';
 if(location.origin!==mainOrigin&&location.origin!==quizOrigin)return;
 if(navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true)return;
 let sent=false;
 function record(){
 if(sent||document.visibilityState!=='visible'||document.prerendering)return;
 sent=true;
 let visit=false;
 const day=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 // Tab-scoped marker only; no ID, cookie or persistent storage.
 if(location.origin===mainOrigin){
 try{const key='asrb.visit.day';if(sessionStorage.getItem(key)!==day){sessionStorage.setItem(key,day);visit=true}}catch{}
 } // separate quiz origin counts views only
 fetch('https://asrb.aartusscience.chatgpt.site/api/traffic',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify({path:location.pathname,visit}),credentials:'omit',keepalive:true,referrerPolicy:'no-referrer'}).catch(()=>{});
 }
 if(document.visibilityState==='visible')record();else document.addEventListener('visibilitychange',record);
})();
