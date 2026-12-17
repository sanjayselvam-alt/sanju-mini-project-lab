import {
  interpolate, evaluateAssertions, validateRequest, sanitizeUrl,
  createReportEntry, validateCollection
} from "./engine.mjs";

const $ = (selector) => document.querySelector(selector);
const state = { environment:{BASE_URL:"https://jsonplaceholder.typicode.com"}, collection:[], history:[], reportEntries:[], currentResult:null, running:false };
const DEMO_REQUEST = {
  name:"Get a post",method:"GET",url:"{{BASE_URL}}/posts/1",params:[],
  headers:[{key:"Accept",value:"application/json",enabled:true}],body:"",bodyType:"json",
  assertions:[
    {type:"status",operator:"equals",expected:"200"},
    {type:"responseTime",operator:"lessThan",expected:"3000"},
    {type:"jsonPath",path:"$.id",operator:"equals",expected:"1"}
  ]
};
function clone(value){return JSON.parse(JSON.stringify(value));}
function toast(message){
  const el=$("#toast");el.textContent=message;el.classList.add("show");
  clearTimeout(toast.timeout);toast.timeout=setTimeout(()=>el.classList.remove("show"),1900);
}
function node(tag,className,text){
  const el=document.createElement(tag);if(className)el.className=className;if(text!==undefined)el.textContent=text;return el;
}
function addRow(container,first,second,placeholderA,placeholderB,type){
  const row=node("div","data-row");
  const a=node("input");a.value=first||"";a.placeholder=placeholderA||"Key";a.setAttribute("aria-label",placeholderA||"Key");
  const b=node("input");b.value=second||"";b.placeholder=placeholderB||"Value";b.setAttribute("aria-label",placeholderB||"Value");
  if(type==="header"&&/authorization|token|secret|api[-_]?key/i.test(a.value))b.type="password";
  a.addEventListener("input",()=>{if(type==="header")b.type=/authorization|token|secret|api[-_]?key/i.test(a.value)?"password":"text";});
  const remove=node("button","remove-btn","×");remove.type="button";remove.setAttribute("aria-label","Remove row");remove.addEventListener("click",()=>row.remove());
  row.append(a,b,remove);container.append(row);return row;
}
function addAssertionRow(assertion={}){
  const row=node("div","assert-row");
  const type=node("select");type.setAttribute("aria-label","Assertion type");
  [["status","Status code"],["responseTime","Response time"],["bodyContains","Body contains"],["jsonPath","JSON path"],["header","Response header"]].forEach(([value,label])=>{const o=node("option","",label);o.value=value;type.append(o);});
  type.value=assertion.type||"status";
  const path=node("input","assert-path");path.placeholder="JSON path / header name";path.setAttribute("aria-label","JSON path or response header name");path.value=assertion.path||assertion.headerName||"";
  const operator=node("select");operator.setAttribute("aria-label","Assertion operator");
  [["equals","equals"],["notEquals","does not equal"],["contains","contains"],["exists","exists"],["lessThan","less than"],["greaterThan","greater than"]].forEach(([value,label])=>{const o=node("option","",label);o.value=value;operator.append(o);});
  operator.value=assertion.operator||(type.value==="responseTime"?"lessThan":"equals");
  const expected=node("input");expected.setAttribute("aria-label","Expected value");expected.placeholder=type.value==="responseTime"?"ms":"Expected";expected.value=assertion.expected??"200";
  const remove=node("button","remove-btn","×");remove.type="button";remove.setAttribute("aria-label","Remove assertion");remove.addEventListener("click",()=>row.remove());
  type.addEventListener("change",()=>{
    path.classList.toggle("hidden",type.value!=="jsonPath"&&type.value!=="header");
    expected.placeholder=type.value==="responseTime"?"ms":"Expected";
    if(type.value==="responseTime")operator.value="lessThan";
    if(type.value==="bodyContains")operator.value="contains";
  });
  if(type.value!=="jsonPath"&&type.value!=="header")path.classList.add("hidden");
  row.append(type,path,operator,expected,remove);$("#assertion-rows").append(row);return row;
}
function syncEnvironment(){
  const vars={};
  $("#environment-rows").querySelectorAll(".env-row").forEach((row)=>{
    const inputs=row.querySelectorAll("input");const key=inputs[0].value.trim();if(key)vars[key]=inputs[1].value;
  });
  state.environment=vars;$("#env-count").textContent=Object.keys(vars).length;
}
function addEnvRow(key,value){
  const row=node("div","env-row");
  const name=node("input");name.placeholder="VARIABLE";name.value=key||"";name.setAttribute("aria-label","Variable name");
  const val=node("input");val.placeholder="Value";val.value=value||"";val.type=/token|secret|password|key|auth/i.test(name.value)?"password":"text";val.setAttribute("aria-label","Variable value");
  name.addEventListener("input",()=>{val.type=/token|secret|password|key|auth/i.test(name.value)?"password":"text";syncEnvironment();});
  val.addEventListener("input",syncEnvironment);
  const remove=node("button","remove-btn","×");remove.type="button";remove.setAttribute("aria-label","Remove variable");remove.addEventListener("click",()=>{row.remove();syncEnvironment();});
  row.append(name,val,remove);$("#environment-rows").append(row);syncEnvironment();return row;
}
function readDataRows(selector){
  return [...$(selector).querySelectorAll(".data-row")].map((row)=>{
    const inputs=row.querySelectorAll("input");return {key:inputs[0].value.trim(),value:inputs[1].value,enabled:true};
  }).filter((item)=>item.key);
}
function readAssertions(){
  return [...$("#assertion-rows").querySelectorAll(".assert-row")].map((row)=>{
    const fields=row.querySelectorAll("select,input");const type=fields[0].value;const path=fields[1].value.trim();
    const item={type,operator:fields[2].value,expected:fields[3].value};
    if(type==="jsonPath")item.path=path;if(type==="header")item.headerName=path;return item;
  });
}
function readCurrentRequest(){
  return {name:$("#request-name").value.trim()||"Untitled request",method:$("#method").value,url:$("#request-url").value.trim(),
    params:readDataRows("#param-rows"),headers:readDataRows("#header-rows"),body:$("#request-body").value,
    bodyType:$("#body-type").value,assertions:readAssertions()};
}
function loadRequest(request){
  $("#request-name").value=request.name||"";$("#method").value=request.method||"GET";$("#request-url").value=request.url||"";
  $("#param-rows").replaceChildren();$("#header-rows").replaceChildren();$("#assertion-rows").replaceChildren();
  (request.params||[]).forEach((item)=>addRow($("#param-rows"),item.key,item.value,"Parameter","Value","param"));
  (request.headers||[]).forEach((item)=>addRow($("#header-rows"),item.key,item.value,"Header","Value","header"));
  $("#request-body").value=request.body||"";$("#body-type").value=request.bodyType||"json";
  (request.assertions||[]).forEach(addAssertionRow);syncBodyVisibility();
}
function syncBodyVisibility(){
  const disabled=$("#method").value==="GET"||$("#method").value==="HEAD";
  $("#request-body").disabled=disabled;$("#request-body").classList.toggle("disabled-field",disabled);
}
function renderCollection(){
  const list=$("#collection-list");list.replaceChildren();$("#collection-count").textContent=state.collection.length;
  if(!state.collection.length){list.append(node("div","collection-empty","No requests yet. Add the current request or load the demo collection."));return;}
  state.collection.forEach((request,index)=>{
    const card=node("div","collection-item"),head=node("div","collection-item-head");
    head.append(node("strong","",request.name||("Request "+(index+1))),node("span","method-tag",request.method||"GET"));
    const url=node("small","",request.url),actions=node("div","collection-item-actions");
    const load=node("button","","Load");load.type="button";load.addEventListener("click",()=>{loadRequest(request);toast("Request loaded into builder");});
    const run=node("button","","Run");run.type="button";run.addEventListener("click",async()=>{if(state.running)return;setBusy(true);try{displayResponse(await executeRequest(request));}finally{setBusy(false);}});
    const remove=node("button","","Remove");remove.type="button";remove.addEventListener("click",()=>{state.collection.splice(index,1);renderCollection();});
    actions.append(load,run,remove);card.append(head,url,actions);list.append(card);
  });
}
function setBusy(value){
  state.running=value;$("#send-request").disabled=value;$("#run-collection").disabled=value;
  $("#request-state").textContent=value?"RUNNING":"READY";$("#request-state").classList.toggle("running",value);
}
function responseHeaders(headers){
  const obj={};if(headers&&typeof headers.forEach==="function")headers.forEach((value,key)=>{obj[key.toLowerCase()]=value;});return obj;
}
async function readBody(response,limit=2*1024*1024){
  if(!response.body||!response.body.getReader){const text=await response.text();return {text:text.slice(0,limit),truncated:text.length>limit};}
  const reader=response.body.getReader(),decoder=new TextDecoder();let text="",size=0,truncated=false;
  while(true){const part=await reader.read();if(part.done)break;size+=part.value.byteLength;
    if(size>limit){const allowed=Math.max(0,part.value.byteLength-(size-limit));text+=decoder.decode(part.value.slice(0,allowed),{stream:true});truncated=true;await reader.cancel();break;}
    text+=decoder.decode(part.value,{stream:true});
  }
  text+=decoder.decode();return {text,truncated};
}
function buildUrl(request){
  const raw=interpolate(request.url,state.environment);let url;
  try{url=new URL(raw);}catch{throw new Error("Enter a valid absolute HTTP or HTTPS URL.");}
  (request.params||[]).filter((p)=>p.key).forEach((item)=>url.searchParams.set(interpolate(item.key,state.environment),interpolate(item.value,state.environment)));
  return url;
}
async function executeRequest(request){
  const started=performance.now();
  let data={status:null,statusText:"",ok:false,responseTimeMs:0,headers:{},bodyText:"",bodyJsonAvailable:false,bodyJson:null};
  try{
    const validated=validateRequest({...request,body:request.body||""});const url=buildUrl(request);const headers=new Headers();
    (request.headers||[]).filter((h)=>h.key&&h.enabled!==false).forEach((item)=>headers.set(interpolate(item.key,state.environment),interpolate(item.value,state.environment)));
    let body;
    if(!["GET","HEAD"].includes(validated.method)&&request.body){
      body=interpolate(request.body,state.environment);
      if(request.bodyType==="json"&&!headers.has("content-type"))headers.set("Content-Type","application/json");
      if(request.bodyType==="json"&&body.trim()){try{JSON.parse(body);}catch{throw new Error("Request body is not valid JSON. Fix the JSON or switch the body type to Text.");}}
    }
    const controller=new AbortController(),timeoutMs=Math.max(1000,Math.min(120000,Number($("#timeout").value)||15000));
    const timer=setTimeout(()=>controller.abort(),timeoutMs);
    try{
      const response=await fetch(url.toString(),{method:validated.method,headers,body,signal:controller.signal,mode:"cors",credentials:"omit",redirect:"follow",cache:"no-store"});
      clearTimeout(timer);const read=await readBody(response),elapsed=Number((performance.now()-started).toFixed(1)),h=responseHeaders(response.headers);
      let bodyJson=null,bodyJsonAvailable=false;
      if(read.text.trim()){try{bodyJson=JSON.parse(read.text);bodyJsonAvailable=true;}catch{}}
      data={status:response.status,statusText:response.statusText,ok:response.ok,responseTimeMs:elapsed,headers:h,bodyText:read.text,bodyJson,bodyJsonAvailable,truncated:read.truncated,finalUrl:response.url};
    }catch(error){clearTimeout(timer);if(error.name==="AbortError")throw new Error("Request timed out after "+timeoutMs+" ms.");throw error;}
  }catch(error){
    const elapsed=Number((performance.now()-started).toFixed(1));
    data={status:null,statusText:"Request failed",ok:false,responseTimeMs:elapsed,headers:{},bodyText:"",bodyJson:null,bodyJsonAvailable:false,error:error.message||String(error)};
    if(error instanceof TypeError||/fetch|network|cors/i.test(error.message||"")){
      data.error=(error.message||"Network request failed.")+" The browser may be blocking this request because the API does not allow this site through CORS. Try an API that enables CORS or use a local/server-side runner.";
    }
  }
  const assertions=evaluateAssertions(request.assertions||[],data);
  const result={request:clone(request),...data,assertions,passed:assertions.every((item)=>item.passed)&&data.status!==null};
  state.history.push({responseTimeMs:result.responseTimeMs,passed:result.passed,status:result.status});if(state.history.length>20)state.history.shift();
  state.reportEntries.push(createReportEntry(request,data,assertions));return result;
}
function displayResponse(result){
  state.currentResult=result;$("#response-empty").classList.add("hidden");$("#response-content").classList.remove("hidden");
  $("#response-error").classList.toggle("hidden",!result.error);$("#response-error").textContent=result.error||"";
  $("#response-status").textContent=result.status===null?"FAILED":String(result.status)+" "+result.statusText;
  $("#response-status").className="status-value "+(result.status!==null&&result.ok?"good":"bad");
  $("#response-time").textContent=result.responseTimeMs+" ms";
  const bytes=new TextEncoder().encode(result.bodyText||"").length;$("#response-size").textContent=bytes>1024?(bytes/1024).toFixed(1)+" KB":bytes+" B";
  let body=result.bodyText||"(empty response body)";if(result.bodyJsonAvailable)body=JSON.stringify(result.bodyJson,null,2);
  if(result.truncated)body+="\n\n[Response body truncated at 2 MB for browser safety.]";
  $("#response-body").textContent=body;$("#response-url").textContent=result.finalUrl?sanitizeUrl(result.finalUrl):"";
  $("#assertion-badge").textContent=result.assertions.length;
  const headerList=$("#response-headers");headerList.replaceChildren();
  Object.entries(result.headers||{}).forEach(([key,value])=>{const row=node("div","header-item");row.append(node("b","",key),node("span","",/authorization|cookie|token|secret|api[-_]?key/i.test(key)?"[REDACTED]":value));headerList.append(row);});
  if(!headerList.children.length)headerList.append(node("div","collection-empty","No response headers available."));
  const tests=$("#response-tests");tests.replaceChildren();if(!result.assertions.length)tests.append(node("div","collection-empty","No assertions configured."));
  result.assertions.forEach((item)=>{const row=node("div","test-result");row.append(node("strong",item.passed?"pass":"fail",item.passed?"PASS":"FAIL"),node("span","",item.message));tests.append(row);});
  $("#request-state").textContent=result.passed?"PASS":result.status===null?"ERROR":"CHECK";$("#request-state").className="state-pill "+(result.passed?"":"fail");updateAnalytics();
}
function showResponseTab(name){
  document.querySelectorAll("[data-response-tab]").forEach((tab)=>tab.classList.toggle("active",tab.dataset.responseTab===name));
  ["body","headers","tests"].forEach((part)=>$("#response-"+part+"-pane").classList.toggle("hidden",part!==name));
}
async function sendCurrent(){
  if(state.running)return;const request=readCurrentRequest();if(!request.url){toast("Enter an API URL first");return;}
  setBusy(true);try{const result=await executeRequest(request);displayResponse(result);toast(result.status===null?"Request failed":result.passed?"Request and assertions passed":"Response received — review assertions");}finally{setBusy(false);}
}
function updateAnalytics(){
  const history=state.history;$("#metric-runs").textContent=history.length;
  const successes=history.filter((item)=>item.passed).length;$("#metric-pass").textContent=history.length?Math.round(successes/history.length*100)+"%":"—";
  const timed=history.map((item)=>item.responseTimeMs).filter(Number.isFinite),avg=timed.length?timed.reduce((a,b)=>a+b,0)/timed.length:null;
  $("#metric-average").textContent=avg===null?"—":Math.round(avg)+" ms";$("#metric-fastest").textContent=timed.length?Math.round(Math.min(...timed))+" ms":"—";
  const chart=$("#latency-chart");chart.replaceChildren();if(!timed.length){chart.append(node("span","chart-empty","No runs yet"));return;}
  const max=Math.max(...timed,1);history.slice(-12).forEach((item)=>{const bar=node("div","bar");bar.style.height=Math.max(5,(item.responseTimeMs/max)*50)+"px";bar.style.background=item.passed?"linear-gradient(180deg,#79e1dc,#386c85)":"linear-gradient(180deg,#ff898d,#8e3c56)";bar.dataset.label=item.responseTimeMs+" ms";bar.title=item.responseTimeMs+" ms";chart.append(bar);});
}
function loadDemo(){
  state.environment.BASE_URL="https://jsonplaceholder.typicode.com";$("#environment-rows").replaceChildren();addEnvRow("BASE_URL",state.environment.BASE_URL);
  state.collection=[clone(DEMO_REQUEST)];loadRequest(DEMO_REQUEST);renderCollection();toast("Demo request loaded — press Send request");
}
function newRequest(){loadRequest({name:"",method:"GET",url:"",params:[],headers:[],body:"",bodyType:"json",assertions:[{type:"status",operator:"equals",expected:"200"}]});toast("Blank request ready");}
function download(filename,content,mime){
  const blob=new Blob([content],{type:mime||"application/json"}),url=URL.createObjectURL(blob),anchor=node("a");
  anchor.href=url;anchor.download=filename;anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function exportCollection(){
  const value={format:"sanju-api-workbench",version:1,name:"Sanju API collection",exportedAt:new Date().toISOString(),requests:state.collection.map((request)=>({
    ...request,url:request.url.replace(/([?&](?:api[_-]?key|token|secret|password|auth)=)[^&]*/ig,"$1{{REPLACE_ME}}"),
    headers:(request.headers||[]).map((item)=>({ ...item,value:/authorization|cookie|token|secret|api[-_]?key|x-auth/i.test(item.key||"")?"{{REPLACE_ME}}":item.value}))
  }))};
  download("api-workbench-collection.json",JSON.stringify(value,null,2));toast("Collection exported; review request bodies before sharing");
}
function exportReport(){
  const results=state.reportEntries;
  const report={format:"sanju-api-workbench-report",version:1,generatedAt:new Date().toISOString(),
    note:"Report excludes request and response bodies. Common credential headers and sensitive URL query values are redacted.",
    summary:{runs:results.length,passed:results.filter((item)=>item.ok&&item.assertions.every((test)=>test.passed)).length,
      failed:results.filter((item)=>!item.ok||!item.assertions.every((test)=>test.passed)).length},
    results};
  download("api-workbench-report.json",JSON.stringify(report,null,2));
}
function csvCell(value){return '"'+String(value??"").replace(/"/g,'""')+'"';}
function exportCsv(){
  const rows=[["timestamp","name","method","url","status","statusText","responseTimeMs","httpOk","assertionCount","assertionsPassed"]];
  state.reportEntries.forEach((entry)=>rows.push([entry.timestamp,entry.name,entry.method,entry.url,entry.status,entry.statusText,entry.responseTimeMs,entry.ok,entry.assertions.length,entry.assertions.filter((item)=>item.passed).length]));
  download("api-workbench-results.csv",rows.map((row)=>row.map(csvCell).join(",")).join("\n"),"text/csv");
}
function exportCurl(){
  const request=readCurrentRequest();
  try{
    const url=buildUrl(request),parts=["curl","-X",request.method];
    (request.headers||[]).filter((h)=>h.key).forEach((h)=>{const key=interpolate(h.key,state.environment),value=interpolate(h.value,state.environment);parts.push("-H","'"+(key+": "+value).replace(/'/g,"'\\''")+"'");});
    if(request.body&&!["GET","HEAD"].includes(request.method)){const body=interpolate(request.body,state.environment);parts.push("--data-raw","'"+body.replace(/'/g,"'\\''")+"'");}
    parts.push("'"+url.toString().replace(/'/g,"%27")+"'");
    navigator.clipboard.writeText(parts.join(" ")).then(()=>toast("cURL command copied")).catch(()=>toast("Clipboard access unavailable"));
  }catch(error){toast(error.message);}
}
async function runCollection(){
  if(state.running||!state.collection.length){toast("Add requests to the collection first");return;}
  setBusy(true);const results=[];
  try{
    for(let index=0;index<state.collection.length;index++){
      $("#request-state").textContent="RUN "+(index+1)+"/"+state.collection.length;
      const result=await executeRequest(state.collection[index]);results.push(result);displayResponse(result);
    }
    const passed=results.filter((item)=>item.passed).length,summary=node("div","test-result");
    summary.append(node("strong",passed===results.length?"pass":"fail",passed===results.length?"PASS":"FAIL"),node("span","","Collection result: "+passed+" passed, "+(results.length-passed)+" failed."));
    $("#response-tests").prepend(summary);showResponseTab("tests");toast("Collection finished: "+passed+"/"+results.length+" passed");
  }finally{setBusy(false);}
}
async function importCollection(file){
  try{
    if(file.size>1000000)throw new Error("Collection file is larger than 1 MB.");
    const data=JSON.parse(await file.text());validateCollection(data);
    state.collection=data.requests.map((request)=>({name:request.name||"Imported request",method:request.method||"GET",url:request.url,
      params:request.params||[],headers:request.headers||[],body:request.body||"",bodyType:request.bodyType||"json",assertions:request.assertions||[]}));
    renderCollection();toast("Imported "+state.collection.length+" requests");
  }catch(error){toast("Import failed: "+error.message);}finally{$("#import-collection").value="";}
}

$("#add-param").addEventListener("click",()=>addRow($("#param-rows"),"","","Parameter","Value","param"));
$("#add-header").addEventListener("click",()=>addRow($("#header-rows"),"","","Header","Value","header"));
$("#add-assertion").addEventListener("click",()=>addAssertionRow({type:"status",operator:"equals",expected:"200"}));
$("#add-env").addEventListener("click",()=>addEnvRow("",""));
$("#send-request").addEventListener("click",sendCurrent);
$("#save-request").addEventListener("click",()=>{
  const request=readCurrentRequest();if(!request.url){toast("Enter a URL before adding the request");return;}
  try{validateRequest(request);}catch(error){toast(error.message);return;}
  state.collection.push(clone(request));renderCollection();toast("Request added to collection");
});
$("#new-request").addEventListener("click",newRequest);
$("#load-demo").addEventListener("click",loadDemo);
$("#run-collection").addEventListener("click",runCollection);
$("#export-collection").addEventListener("click",exportCollection);
$("#export-report").addEventListener("click",exportReport);
$("#export-csv").addEventListener("click",exportCsv);
$("#copy-curl").addEventListener("click",exportCurl);
$("#copy-response").addEventListener("click",()=>{
  if(!state.currentResult)return;
  navigator.clipboard.writeText(state.currentResult.bodyText||"").then(()=>toast("Response body copied")).catch(()=>toast("Clipboard access unavailable"));
});
$("#import-collection").addEventListener("change",(event)=>{const file=event.target.files?.[0];if(file)importCollection(file);});
$("#method").addEventListener("change",syncBodyVisibility);
document.querySelectorAll("[data-response-tab]").forEach((tab)=>tab.addEventListener("click",()=>showResponseTab(tab.dataset.responseTab)));
$("#request-url").addEventListener("keydown",(event)=>{if(event.key==="Enter")sendCurrent();});
addEnvRow("BASE_URL","https://jsonplaceholder.typicode.com");
loadRequest(DEMO_REQUEST);renderCollection();updateAnalytics();
