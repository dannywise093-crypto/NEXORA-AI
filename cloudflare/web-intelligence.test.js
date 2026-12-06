import test from "node:test";
import assert from "node:assert/strict";
import { generateQueries, filterDomains, extractContent, extractLinks, verifyInformation, formatCitations, handleWebIntelligence } from "./web-intelligence.js";

test("query generator creates bounded distinct research queries",()=>{
 const q=generateQueries("NEXORA web intelligence",4);
 assert.equal(q.length,4); assert.equal(new Set(q).size,4); assert.match(q[0],/NEXORA/);
});
test("domain filters include and exclude host and subdomains",()=>{
 const rows=[{title:"A",url:"https://example.com/a"},{title:"B",url:"https://news.example.com"},{title:"C",url:"https://blocked.test"}];
 assert.deepEqual(filterDomains(rows,["example.com"],["news.example.com"]).map(x=>x.title),["A"]);
});
test("content extraction removes scripts and markup",()=>{
 assert.equal(extractContent("<h1>Hello</h1><script>secret()</script><p>World</p>"),"Hello World");
});
test("link extraction keeps only valid public HTTP links and deduplicates",()=>{
 const links=extractLinks('<a href="/a">A</a><a href="https://example.com/a">Duplicate</a><a href="javascript:alert(1)">bad</a>',"https://example.com");
 assert.equal(links.length,1); assert.equal(links[0].url,"https://example.com/a");
});
test("verification reports limited corroboration without claiming truth",()=>{
 const result=verifyInformation([{topic:"claim",url:"https://a.test"},{topic:"claim",url:"https://b.test"}]);
 assert.equal(result[0].corroboration,"limited_cross_source_support");
 assert.match(result[0].note,/not proof of truth/);
});
test("citation formatter emits numbered source URLs",()=>{
 assert.match(formatCitations([{title:"Example",url:"https://example.com"}]),/^\[1\] Example — https:\/\/example.com/);
});
test("intelligence API rejects missing bearer credentials",async()=>{
 const response=await handleWebIntelligence(new Request("https://nexora.test/api/web-intelligence",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({action:"search",query:"test"})}),{ATLAS_GATEWAY_TOKEN:"secret"});
 assert.equal(response.status,401);
});

test("status exposes the four requested engines",async()=>{
 const response=await handleWebIntelligence(new Request("https://nexora.test/api/web-intelligence/status",{headers:{authorization:"Bearer secret"}}),{ATLAS_GATEWAY_TOKEN:"secret"});
 assert.equal(response.status,200);
 const data=await response.json();
 assert.deepEqual(data.modules,["Search Engine","Browser Engine","Research Engine","Knowledge Engine"]);
});
