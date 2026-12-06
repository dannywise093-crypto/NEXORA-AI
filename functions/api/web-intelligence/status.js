const GATEWAY_URL = "https://atlas-model-gateway.dannywise093.workers.dev";
export async function onRequest({request,env}){
 if(request.method!=="GET")return new Response(JSON.stringify({error:"Method not allowed."}),{status:405,headers:{"Content-Type":"application/json","Allow":"GET"}});
 if(!env.ATLAS_GATEWAY_TOKEN)return new Response(JSON.stringify({error:"NEXORA gateway token is not configured."}),{status:503,headers:{"Content-Type":"application/json"}});
 try{
  const upstream=await fetch(GATEWAY_URL+"/api/web-intelligence/status",{headers:{Accept:"application/json",Authorization:"Bearer "+env.ATLAS_GATEWAY_TOKEN},signal:request.signal});
  return new Response(upstream.body,{status:upstream.status,headers:{"Content-Type":upstream.headers.get("Content-Type")||"application/json","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
 }catch{return new Response(JSON.stringify({error:"NEXORA Web Intelligence gateway could not be reached.",retryable:true}),{status:502,headers:{"Content-Type":"application/json"}});}
}
