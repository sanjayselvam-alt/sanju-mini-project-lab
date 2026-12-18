(() => {
  const $ = (id) => document.getElementById(id);
  const urls = $("urls"), run = $("run"), results = $("results"), rows = $("rows");
  let latest = [];
  const addCell = (tr, value, cls="") => { const td=document.createElement("td"); td.textContent=String(value); if(cls) td.className=cls; tr.append(td); };
  async function check(raw, timeoutSeconds) {
    const started=performance.now();
    try {
      const url=new URL(raw);
      if (!["http:","https:"].includes(url.protocol)) throw new Error("Only HTTP and HTTPS URLs are allowed.");
      if (url.username || url.password) throw new Error("URLs containing embedded credentials are not allowed.");
      const controller=new AbortController();
      const timer=setTimeout(()=>controller.abort(),timeoutSeconds*1000);
      try {
        const response=await fetch(url.href,{method:"GET",mode:"cors",credentials:"omit",cache:"no-store",redirect:"follow",signal:controller.signal,headers:{"Accept":"*/*"}});
        if (response.body) response.body.cancel().catch(()=>{});
        return {url:url.href,ok:response.status>=200&&response.status<400,status:response.status,elapsed_ms:+(performance.now()-started).toFixed(1),message:response.statusText||"HTTP response"};
      } finally { clearTimeout(timer); }
    } catch (error) {
      const message=error.name==="AbortError"?"Timed out":error.message==="Failed to fetch"?"Network error or browser CORS restriction":error.message;
      return {url:raw,ok:false,status:null,elapsed_ms:+(performance.now()-started).toFixed(1),message};
    }
  }
  run.addEventListener("click", async () => {
    const items=[...new Set(urls.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean))];
    if(!items.length){alert("Enter at least one endpoint.");return;}
    if(items.length>10){alert("Please check no more than 10 endpoints per run.");return;}
    run.disabled=true; run.textContent="Checking…"; results.classList.remove("hidden"); rows.replaceChildren(); $("summary").textContent="Requests are running in your browser…";
    latest=await Promise.all(items.map(url=>check(url,Number($("timeout").value))));
    let healthy=0;
    for(const item of latest){ if(item.ok) healthy++; const tr=document.createElement("tr"); addCell(tr,item.url); addCell(tr,item.status??"—"); addCell(tr,item.elapsed_ms+" ms"); addCell(tr,item.ok?"Healthy":item.message,item.ok?"good":"bad"); rows.append(tr); }
    $("summary").textContent=`${healthy} of ${latest.length} endpoints returned a 2xx/3xx response.`;
    $("download").disabled=false; run.disabled=false; run.textContent="Run checks";
  });
  $("sample").addEventListener("click",()=>{urls.value="https://example.com\nhttps://httpbin.org/status/200";});
  $("download").addEventListener("click",()=>{const blob=new Blob([JSON.stringify({generated_at:new Date().toISOString(),checks:latest},null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="api-pulse-report.json";a.click();URL.revokeObjectURL(a.href);});
})();