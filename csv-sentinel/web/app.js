(() => {
 const $=id=>document.getElementById(id); let file=null,report=null;
 $("file").addEventListener("change",()=>{file=$("file").files[0]||null;$("filename").textContent=file?file.name+" · "+(file.size/1024).toFixed(1)+" KB":"No file selected.";$("audit").disabled=!file;});
 $("sample").addEventListener("click",()=>{file=new File(["id,name,email,status\n1001,Ada Lovelace,ada@example.com,active\n1002,Grace Hopper,grace@example.com,active\n1003,Alan Turing,,review\n1003,Alan Turing,,review\n"],"sample.csv",{type:"text/csv"});$("filename").textContent="sample.csv · built-in example";$("audit").disabled=false;});
 function parseCsv(text){
   const rows=[];let row=[],field="",quoted=false,line=1,startLine=1;
   for(let i=0;i<text.length;i++){const ch=text[i];
     if(quoted){if(ch==='"'&&text[i+1]==='"'){field+='"';i++;}else if(ch==='"'){quoted=false;}else{field+=ch;if(ch==="\n")line++;}continue;}
     if(ch==='"'){if(field.length)throw new Error("Unexpected quote at line "+line);quoted=true;}
     else if(ch===","){row.push(field);field="";}
     else if(ch==="\n"||ch==="\r"){if(ch==="\r"&&text[i+1]==="\n")i++;row.push(field);if(row.some(v=>v.trim()))rows.push({cells:row,line:startLine});row=[];field="";line++;startLine=line;}
     else field+=ch;
   }
   if(quoted)throw new Error("Unclosed quoted field beginning near line "+startLine);
   row.push(field);if(row.some(v=>v.trim()))rows.push({cells:row,line:startLine});
   return rows;
 }
 function audit(text,name,required){
   const records=parseCsv(text.replace(/^\uFEFF/,""));
   if(!records.length)throw new Error("The file is empty.");
   const headers=records[0].cells.map(v=>v.trim());const counts={};headers.forEach(h=>counts[h]=(counts[h]||0)+1);
   const duplicateHeaders=Object.keys(counts).filter(h=>h&&counts[h]>1);
   const missing=required.filter(h=>!headers.includes(h));
   const blank=[],duplicates=[],malformed=[],seen=new Map();let recordCount=0;
   for(const record of records.slice(1)){const cells=record.cells;recordCount++;
     if(cells.length!==headers.length){malformed.push({line:record.line,expected:headers.length,actual:cells.length});continue;}
     const empty=cells.map((v,i)=>!v.trim()?headers[i]||"column_"+(i+1):null).filter(Boolean);
     if(empty.length)blank.push({line:record.line,columns:empty});
     const key=JSON.stringify(cells.map(v=>v.trim().toLocaleLowerCase()));
     if(seen.has(key))duplicates.push({line:record.line,first_seen_line:seen.get(key)});else seen.set(key,record.line);
   }
   const issues=blank.length+duplicates.length+malformed.length+missing.length+duplicateHeaders.length;
   return {file:name,generated_at:new Date().toISOString(),headers,record_count:recordCount,issues,ok:issues===0,
     missing_required_columns:missing,duplicate_headers:duplicateHeaders,blank_rows:blank,duplicate_rows:duplicates,malformed_rows:malformed};
 }
 function addList(container,title,items,format){const section=document.createElement("section");const h=document.createElement("h3");h.textContent=title+" ("+items.length+")";section.append(h);if(!items.length){const p=document.createElement("p");p.className="empty";p.textContent="None found";section.append(p);}else{const ul=document.createElement("ul");for(const item of items.slice(0,100)){const li=document.createElement("li");li.textContent=format(item);ul.append(li);}section.append(ul);}container.append(section);}
 $("audit").addEventListener("click",async()=>{if(!file)return;if(file.size>5*1024*1024){alert("This demo accepts files up to 5 MB.");return;}
 try{const text=await file.text();const required=$("required").value.split(",").map(v=>v.trim()).filter(Boolean);report=audit(text,file.name,required);$("results").classList.remove("hidden");$("summary").textContent=report.ok?"PASS — no configured quality issues found.":`REVIEW — ${report.issues} issue group(s) found across ${report.record_count} records.`;$("findings").replaceChildren();
 addList($("findings"),"Missing required columns",report.missing_required_columns,x=>x);addList($("findings"),"Duplicate headers",report.duplicate_headers,x=>x);addList($("findings"),"Rows with blank cells",report.blank_rows,x=>`Line ${x.line}: ${x.columns.join(", ")}`);addList($("findings"),"Duplicate rows",report.duplicate_rows,x=>`Line ${x.line} duplicates line ${x.first_seen_line}`);addList($("findings"),"Malformed rows",report.malformed_rows,x=>`Line ${x.line}: expected ${x.expected} fields, found ${x.actual}`);$("results").scrollIntoView({behavior:"smooth",block:"start"});
 }catch(error){alert("CSV audit failed: "+error.message);}});
 $("download").addEventListener("click",()=>{if(!report)return;const blob=new Blob([JSON.stringify(report,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="csv-sentinel-report.json";a.click();URL.revokeObjectURL(a.href);});
})();