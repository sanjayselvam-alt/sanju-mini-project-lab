import init, { audit_csv } from "../assets/rust/sanju_mini_lab_core.js";

await init();

(() => {
 const $=id=>document.getElementById(id); let file=null,report=null;
 $("file").addEventListener("change",()=>{file=$("file").files[0]||null;$("filename").textContent=file?file.name+" · "+(file.size/1024).toFixed(1)+" KB":"No file selected.";$("audit").disabled=!file;});
 $("sample").addEventListener("click",()=>{file=new File(["id,name,email,status\n1001,Ada Lovelace,ada@example.com,active\n1002,Grace Hopper,grace@example.com,active\n1003,Alan Turing,,review\n1003,Alan Turing,,review\n"],"sample.csv",{type:"text/csv"});$("filename").textContent="sample.csv · built-in example";$("audit").disabled=false;});
 function audit(text,name,required){return JSON.parse(audit_csv(text,name,JSON.stringify(required)));}
 function addList(container,title,items,format){const section=document.createElement("section");const h=document.createElement("h3");h.textContent=title+" ("+items.length+")";section.append(h);if(!items.length){const p=document.createElement("p");p.className="empty";p.textContent="None found";section.append(p);}else{const ul=document.createElement("ul");for(const item of items.slice(0,100)){const li=document.createElement("li");li.textContent=format(item);ul.append(li);}section.append(ul);}container.append(section);}
 $("audit").addEventListener("click",async()=>{if(!file)return;if(file.size>5*1024*1024){alert("This demo accepts files up to 5 MB.");return;}
 try{
   const text=await file.text();const required=$("required").value.split(",").map(v=>v.trim()).filter(Boolean);report=audit(text,file.name,required);report.generated_at=new Date().toISOString();$("results").classList.remove("hidden");$("summary").textContent=report.ok?"PASS — no configured quality issues found.":`REVIEW — ${report.issues} issue group(s) found across ${report.record_count} records.`;$("findings").replaceChildren();
   addList($("findings"),"Missing required columns",report.missing_required_columns,x=>x);addList($("findings"),"Duplicate headers",report.duplicate_headers,x=>x);addList($("findings"),"Rows with blank cells",report.blank_rows,x=>`Line ${x.line}: ${x.columns.join(", ")}`);addList($("findings"),"Duplicate rows",report.duplicate_rows,x=>`Line ${x.line} duplicates line ${x.first_seen_line}`);addList($("findings"),"Malformed rows",report.malformed_rows,x=>`Line ${x.line}: expected ${x.expected} fields, found ${x.actual}`);$("results").scrollIntoView({behavior:"smooth",block:"start"});
 }catch(error){alert("CSV audit failed: "+(error.message||String(error)));}});
 $("download").addEventListener("click",()=>{if(!report)return;const blob=new Blob([JSON.stringify(report,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="csv-sentinel-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);});
})();
