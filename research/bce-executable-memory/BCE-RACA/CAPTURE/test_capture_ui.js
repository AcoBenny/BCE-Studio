"use strict";
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
let clicked=false,removed=false,downloaded='',value='',notice='',revoked=false;
const a={click(){clicked=true;downloaded=this.download},remove(){removed=true}};
const n={set textContent(v){notice=v}};
const ctx={document:{querySelectorAll:()=>[],getElementById:()=>({addEventListener(){}}),createElement:()=>a,body:{appendChild(){}}},URL:{createObjectURL(b){value=b;return 'blob:local'},revokeObjectURL(){revoked=true}},Blob:class{constructor(v){this.parts=v}},setTimeout:f=>f(),console};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('reports.js','utf8'),ctx);ctx.downloadDiagnostic({text:'{"logs":{"stderr":"MISSING"}}'});assert(clicked&&removed&&revoked);assert.equal(downloaded,'BCE-startup-diagnostic.json');assert.equal(value.parts[0],'{"logs":{"stderr":"MISSING"}}');console.log('PASS: diagnostic file download without clipboard');
