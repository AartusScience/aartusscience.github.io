'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const code=fs.readFileSync('assets/asrb-traffic.js','utf8');
const key='asrb.analytics.exclude',maintenanceKey='asrb.analytics.maintenance',origin='https://aartusscience.org';
function run({store=new Map(),url=origin+'/research/',nav={},visibility='visible',prerendering=false,blocked=false,writeBlocked=false}={}){
 const requests=[],listeners={},elements={},location=new URL(url),history={state:null,replaceState(_s,_t,path){history.replaced=path;}};
 const document={visibilityState:visibility,prerendering,addEventListener(n,f){listeners[n]=f;},getElementById(id){return elements[id]??=( {hidden:true,disabled:false,addEventListener(n,f){this[n]=f;}} );}};
 const localStorage={getItem(k){if(blocked)throw Error('blocked');return store.get(k)??null;},setItem(k,v){if(blocked||writeBlocked)throw Error('blocked');store.set(k,v);},removeItem(k){if(blocked||writeBlocked)throw Error('blocked');store.delete(k);}};
 vm.runInNewContext(code,{location,navigator:nav,document,localStorage,history,URL,URLSearchParams,fetch(url,options){requests.push({url,options});return Promise.resolve();}});
 return {requests,listeners,document,elements,history,store};
}
let r=run();assert.equal(r.requests.length,1);assert.equal(r.requests[0].url,'https://aartusscience.goatcounter.com/count?p=%2Fresearch%2F');assert.equal(r.requests[0].options.credentials,'omit');assert.equal(r.requests[0].options.referrerPolicy,'no-referrer');
r.listeners.visibilitychange();assert.equal(r.requests.length,1);
for(const nav of [{webdriver:true},{doNotTrack:'1'},{globalPrivacyControl:true},...['Googlebot','bingbot','GPTBot','HeadlessChrome','Twitterbot','facebookexternalhit','Chrome-Lighthouse','Crawler'].map(userAgent=>({userAgent}))])assert.equal(run({nav}).requests.length,0,JSON.stringify(nav));
assert.equal(run({url:'http://localhost:8080/'}).requests.length,0);
assert.equal(run({blocked:true}).requests.length,0);
assert.equal(run({visibility:'hidden'}).requests.length,0);
r=run({visibility:'hidden'});r.document.visibilityState='visible';r.listeners.visibilitychange();assert.equal(r.requests.length,1);
r=run({prerendering:true});assert.equal(r.requests.length,0);r.document.prerendering=false;r.listeners.prerenderingchange();assert.equal(r.requests.length,1);
const store=new Map();
r=run({store,url:origin+'/?asrb-traffic=off#archive'});assert.equal(r.requests.length,0);assert.equal(store.get(key),'1');
assert.equal(run({store,url:origin+'/research/'}).requests.length,0);
assert.equal(run({store:new Map(),url:origin+'/?asrb-traffic=off',writeBlocked:true}).requests.length,0);
r=run({store,url:origin+'/privacy/'});assert.equal(r.requests.length,0);assert.equal(r.elements['analytics-off-status'].hidden,false);assert.equal(r.elements['analytics-off'].disabled,true);
r.elements['analytics-on'].click();assert.equal(store.has(key),false);assert.equal(r.elements['analytics-on-status'].hidden,false);assert.equal(run({store}).requests.length,1);
r.elements['analytics-off'].click();assert.equal(store.get(key),'1');assert.equal(r.elements['analytics-off-status'].hidden,false);assert.equal(run({store}).requests.length,0);
r=run({store:new Map(),url:origin+'/privacy/?asrb-traffic=off#traffic-exclusion'});assert.equal(r.requests.length,0);assert.equal(r.elements['analytics-off-status'].hidden,false);assert.equal(r.history.replaced,'/privacy/#traffic-exclusion');assert.equal(r.store.get(key),'1');
r=run({url:origin+'/privacy/?asrb-traffic=off',writeBlocked:true});assert.equal(r.elements['analytics-failed-status'].hidden,false);assert.equal(r.history.replaced,undefined);assert.equal(r.requests.length,0);
r=run({url:origin+'/privacy/',blocked:true});assert.equal(r.elements['analytics-unavailable-status'].hidden,false);
r=run({url:origin+'/privacy/',nav:{doNotTrack:'1'}});assert.equal(r.elements['analytics-automatic-status'].hidden,false);assert.equal(r.requests.length,0);
r=run({visibility:'hidden',store:new Map()});r.store.set(key,'1');r.document.visibilityState='visible';r.listeners.visibilitychange();assert.equal(r.requests.length,0);
assert.equal(run({url:origin+'/research/?any=ignored#ignored'}).requests[0].url,'https://aartusscience.goatcounter.com/count?p=%2Fresearch%2F');

// Maintenance exclusion is independent of visitor opt-out, including legacy browsers.
for(const visitorOff of [false,true]){
 const store=new Map(visitorOff?[[key,'1']]:[]);
 r=run({store,url:origin+'/privacy/?asrb-maintenance=on&keep=value#traffic-exclusion'});
 assert.equal(r.requests.length,0);
 assert.equal(r.history.replaced,'/privacy/?keep=value#traffic-exclusion');
 assert.equal(r.elements['maintenance-active-status'].hidden,false);
 assert.equal(store.get(maintenanceKey),'1');
 assert.equal(store.has(key),visitorOff);
 assert.equal(run({store}).requests.length,0);
 r=run({store,url:origin+'/privacy/'});
 assert.equal(r.elements['maintenance-active-status'].hidden,false);
 assert.equal(r.elements['analytics-off-status'].hidden,!visitorOff);
 // Ordinary controls must never change maintenance status.
 r.elements['analytics-on'].click();
 assert.equal(store.has(key),false);
 assert.equal(store.get(maintenanceKey),'1');
 assert.equal(run({store}).requests.length,0);
 r.elements['analytics-off'].click();
 assert.equal(store.get(key),'1');
 assert.equal(store.get(maintenanceKey),'1');
 assert.equal(run({store}).requests.length,0);
 if(!visitorOff)r.elements['analytics-on'].click();
 r=run({store,url:origin+'/privacy/?asrb-maintenance=off'});
 assert.equal(r.requests.length,0);
 assert.equal(r.history.replaced,'/privacy/');
 assert.equal(r.elements['maintenance-inactive-status'].hidden,false);
 assert.equal(store.has(maintenanceKey),false);
 assert.equal(store.has(key),visitorOff);
 assert.equal(run({store}).requests.length,visitorOff?0:1);
}
r=run({url:origin+'/research/?asrb-maintenance=on#example'});
assert.equal(r.requests.length,0);assert.equal(r.store.get(maintenanceKey),'1');assert.equal(r.store.has(key),false);
assert.equal(run({store:r.store,url:origin+'/research/?asrb-maintenance=off'}).requests.length,0);
assert.equal(r.store.get(maintenanceKey),'1'); // Only privacy can disable maintenance.
assert.equal(run({url:origin+'/research/?asrb-maintenance=on',writeBlocked:true}).requests.length,0);
assert.equal(run({url:origin+'/research/?asrb-maintenance=on',blocked:true}).requests.length,0);
r=run({url:origin+'/privacy/?asrb-maintenance=on',writeBlocked:true});
assert.equal(r.elements['maintenance-failed-status'].hidden,false);
assert.equal(r.history.replaced,undefined);
assert.equal(r.requests.length,0);
r=run({url:origin+'/privacy/?asrb-maintenance=off',store:new Map([[maintenanceKey,'1'],[key,'1']]),writeBlocked:true});
assert.equal(r.elements['maintenance-failed-status'].hidden,false);
assert.equal(r.elements['maintenance-active-status'].hidden,false);
assert.equal(r.history.replaced,undefined);assert.equal(r.store.get(key),'1');
r=run({url:origin+'/privacy/?asrb-maintenance=on&asrb-traffic=off'});
assert.equal(r.store.get(maintenanceKey),'1');assert.equal(r.store.get(key),'1');assert.equal(r.history.replaced,'/privacy/');
r=run({url:origin+'/privacy/?asrb-maintenance=on',blocked:true});
assert.equal(r.elements['analytics-unavailable-status'].hidden,false);
assert.equal(r.elements['maintenance-failed-status'].hidden,false);
for(const nav of [{doNotTrack:'1'},{globalPrivacyControl:true},{webdriver:true}]){
 const store=new Map([[maintenanceKey,'1']]);
 r=run({store,url:origin+'/privacy/?asrb-maintenance=off',nav});
 assert.equal(r.requests.length,0);assert.equal(r.elements['analytics-automatic-status'].hidden,false);
 assert.equal(run({store,nav}).requests.length,0);
}
r=run({visibility:'hidden'});r.store.set(maintenanceKey,'1');r.document.visibilityState='visible';r.listeners.visibilitychange();assert.equal(r.requests.length,0);
for(const path of ['/privacy','/privacy/','/privacy/index.html'])assert.equal(run({url:origin+path}).requests.length,0);
const privacyHtml=fs.readFileSync('privacy/index.html','utf8');
for(const id of ['maintenance-active-status','maintenance-inactive-status','maintenance-failed-status'])assert.ok(privacyHtml.includes('id="'+id+'" hidden'));
console.log('Visitor and maintenance exclusion independence, persistence, privacy controls, bot checks, and legitimate request tests passed (no network requests).');

