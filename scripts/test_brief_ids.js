/* Verify the presentation layer and ID normalization without changing source keys. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context={window:{},document:{readyState:'loading',addEventListener(){}}};
vm.createContext(context);
vm.runInContext(fs.readFileSync('assets/ald/ald.js','utf8'),context);
vm.runInContext(fs.readFileSync('assets/asrb-search.js','utf8'),context);
const {ALD,ASRBSearch:S}=context.window;
for(const [input,expected] of [
 ['ASRB-042','ASRB-000042'],
 ['Read ASRB-001 and ASRB-030','Read ASRB-000001 and ASRB-000030'],
 ['ASRB-1000','ASRB-001000'],
 ['ASRB-000042','ASRB-000042'],
 ['ASRB-999999','ASRB-999999'],
 ['ASRB-EX-001','ASRB-EX-001'],
 ['/research/asrb-042-what-can-a-bell-test-tell-us-about-entangled-photons/','/research/asrb-042-what-can-a-bell-test-tell-us-about-entangled-photons/']
])assert.equal(ALD.t(input),expected);
for(const code of ['ASRB-042','ASRB-000042','042','000042','asrb 42']){
 const q=S.query(code);
 assert.equal(q.id,'042');
 assert.equal(S.score(S.prepare({id:'042',title:'Bell test'}),q),1000);
 assert.equal(S.score(S.prepare({id:'000042',title:'Bell test'}),q),1000);
 assert.equal(S.score(S.prepare({id:'041',title:'Winglets'}),q),-1);
}
assert.equal(S.query('2026').id,null);
assert.equal(S.query('ASRB-001000').id,'1000');
assert.equal(S.query('ASRB-999999').id,'999999');
console.log('Six-digit display, old/new search aliases, unchanged URLs and future ID capacity passed');
