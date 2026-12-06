import test from "node:test";
import assert from "node:assert/strict";
import {onRequest} from "./web-intelligence.js";
test("Pages proxy rejects unsupported actions",async()=>{
 const r=await onRequest({request:new Request("https://nexora.test/api/web-intelligence",{method:"POST",body:JSON.stringify({action:"execute"})}),env:{ATLAS_GATEWAY_TOKEN:"secret"}});
 assert.equal(r.status,400);
});
test("Pages proxy requires server-side gateway token",async()=>{
 const r=await onRequest({request:new Request("https://nexora.test/api/web-intelligence",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({action:"search",query:"test"})}),env:{}});
 assert.equal(r.status,503);
});
test("Pages proxy rejects oversized request bodies",async()=>{
 const r=await onRequest({request:new Request("https://nexora.test/api/web-intelligence",{method:"POST",body:JSON.stringify({action:"search",query:"x".repeat(17000)})}),env:{ATLAS_GATEWAY_TOKEN:"secret"}});
 assert.equal(r.status,413);
});
