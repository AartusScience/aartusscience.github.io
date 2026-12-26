(()=> {
 const origin='https://aartusscience.org';
 if(location.origin!==origin||navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true||navigator.webdriver===true)return;
 let sent=false;
 function record(){
  if(sent||document.visibilityState!=='visible'||document.prerendering)return;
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
