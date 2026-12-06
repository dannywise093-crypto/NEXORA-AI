const GATEWAY_URL = "https://atlas-model-gateway.dannywise093.workers.dev";
const WINDOW_MS = 60_000;
const MAX_REQUESTS = 8;
const buckets = new Map();

function json(body,status=200){return new Response(JSON.stringify(body),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});}
function limited(request){
 const ip=request.headers.get("CF-Connecting-IP")||"unknown"; const now=Date.now(); const bucket=buckets.get(ip);
 if(!bucket||now-bucket.start>=WINDOW_MS){buckets.set(ip,{start:now,count:1});return false;}
 if(bucket.count>=MAX_REQUESTS)return true; bucket.count++; return false;
}
export async function onRequest({request,env}){
 if(request.method!=="POST")return json({error:"Method not allowed."},405);
 if(!env.ATLAS_GATEWAY_TOKEN)return json({error:"NEXORA gateway token is not configured in Pages Functions."},503);
 if(limited(request))return json({error:"Web intelligence request limit reached. Please wait and retry."},429);
 const raw=await request.text(); if(new TextEncoder().encode(raw).byteLength>16*1024)return json({error:"Request body is too large."},413);
 let body;try{body=JSON.parse(raw);}catch{return json({error:"A valid JSON body is required."},400);}
 if(!body||typeof body!=="object"||Array.isArray(body)||!["search","open","read","research","citations"].includes(body.action))return json({error:"Choose a supported web intelligence action."},400);
 try{
  const upstream=await fetch(GATEWAY_URL+"/api/web-intelligence",{method:"POST",headers:{Accept:"application/json",Authorization:"Bearer "+env.ATLAS_GATEWAY_TOKEN,"Content-Type":"application/json"},body:JSON.stringify(body),signal:request.signal});
  return new Response(upstream.body,{status:upstream.status,headers:{"Content-Type":upstream.headers.get("Content-Type")||"application/json","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
 }catch{return json({error:"NEXORA Web Intelligence gateway could not be reached. Please retry.",retryable:true},502);}
}
