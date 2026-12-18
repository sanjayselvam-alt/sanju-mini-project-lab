import init, { analyze_logs } from "../assets/rust/sanju_mini_lab_core.js";

await init();

(() => {
 const $=id=>document.getElementById(id);let file=null,report=null;
 $("file").addEventListener("change",()=>{file=$("file").files[0]||null;$("filename").textContent=file?file.name+" · "+(file.size/1024).toFixed(1)+" KB":"No file selected.";$("analyze").disabled=!file;});
 $("sample").addEventListener("click",()=>{const sample="2026-12-18T10:00:00Z INFO application started\n2026-12-18T10:00:01Z ERROR database connection timeout\n2026-12-18T10:00:02Z WARN retry scheduled\n{\"timestamp\":\"2026-12-18T10:00:03Z\",\"level\":\"error\",\"message\":\"database connection timeout\"}\nnot a structured log record\n";file=new File([sample],"sample.log",{type:"text/plain"});$("filename").textContent="sample.log · built-in example";$("analyze").disabled=false;});
 function analyze(text,name,top){return JSON.parse(analyze_logs(text,name,top));}
 function metric(label,value){const div=document.createElement("article");div.className="metric";const span=document.createElement("span");span.textContent=label;const strong=document.createElement("strong");strong.textContent=value;div.append(span,strong);return div;}
 function addList(id,items,format){const box=$(id);box.replaceChildren();if(!items.length){const p=document.createElement("p");p.className="empty";p.textContent="None";box.append(p);return;}items.forEach(item=>{const p=document.createElement("p");p.textContent=format(item);box.append(p);});}
 $("analyze").addEventListener("click",async()=>{if(!file)return;if(file.size>5*1024*1024){alert("This demo accepts files up to 5 MB.");return;}try{const text=await file.text();report=analyze(text,file.name,Number($("top").value));report.generated_at=new Date().toISOString();$("results").classList.remove("hidden");$("summary").textContent=`${report.parsed_lines} parsed · ${report.unparsed_lines} unparsed · ${report.blank_lines} blank lines`;$("stats").replaceChildren(metric("TOTAL LINES",report.total_lines),metric("PARSED",report.parsed_lines),metric("UNPARSED",report.unparsed_lines),metric("BLANK",report.blank_lines));addList("errors",report.top_errors,x=>x.count+" × "+x.message);addList("unparsed",report.unparsed_samples,x=>"Line "+x.line+": "+x.text);$("results").scrollIntoView({behavior:"smooth",block:"start"});}catch(error){alert("Log analysis failed: "+(error.message||String(error)));}});
 $("download").addEventListener("click",()=>{if(!report)return;const blob=new Blob([JSON.stringify(report,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="loglens-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);});
})();
