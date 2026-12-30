(() => {
  "use strict";
  const API = "/api/v1";
  const tokenKey = "leadflow_access_token";
  let token = sessionStorage.getItem(tokenKey) || "";
  let currentUser = null;
  let currentView = "dashboard";
  let companies = [];
  let contacts = [];
  let deals = [];
  let tasks = [];
  let members = [];
  let authMode = "login";

  const $ = (selector, root=document) => root.querySelector(selector);
  const $$ = (selector, root=document) => Array.from(root.querySelectorAll(selector));
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  })[ch]);
  const money = (value, currency="INR") => {
    try { return new Intl.NumberFormat("en-IN",{style:"currency",currency,maximumFractionDigits:0}).format(Number(value)||0); }
    catch { return String(value ?? "0"); }
  };
  const dateText = value => value ? new Date(value).toLocaleDateString() : "Not scheduled";
  const initials = value => String(value||"?").split(/\s+/).slice(0,2).map(x=>x[0]||"").join("").toUpperCase();
  const message = (text, good=false) => {
    const node=$("#authMessage");
    if(node){node.textContent=text||"";node.classList.toggle("good",good);}
  };

  async function request(path, options={}) {
    const headers = new Headers(options.headers || {});
    if (!(options.body instanceof FormData) && options.body) headers.set("Content-Type","application/json");
    if(token) headers.set("Authorization","Bearer "+token);
    const response = await fetch(API+path,{...options,headers});
    const contentType=response.headers.get("content-type")||"";
    const payload=contentType.includes("application/json")?await response.json():await response.text();
    if(!response.ok){
      const detail=payload && payload.detail ? payload.detail : "Request failed ("+response.status+").";
      if(response.status===401 && token){logout("Your session expired. Please sign in again.");}
      throw new Error(typeof detail==="string"?detail:"The request could not be completed.");
    }
    return payload;
  }

  function showAuth(mode="login", info="") {
    authMode=mode;
    $("#authShell").classList.remove("hidden");
    $("#appShell").classList.add("hidden");
    const registering=mode==="register";
    $("#authTitle").textContent=registering?"Create your workspace":"Welcome back";
    $("#authSubtitle").textContent=registering?"Set up your organization and first admin account.":"Sign in to your workspace to continue.";
    $("#authSubmit").textContent=registering?"Create workspace":"Sign in";
    $("#organizationField").classList.toggle("hidden",!registering);
    $("#fullNameField").classList.toggle("hidden",!registering);
    $("#authSwitchText").textContent=registering?"Already have an account?":"New to LeadFlow?";
    $("#authSwitch").textContent=registering?"Sign in":"Create workspace";
    $("#password").autocomplete=registering?"new-password":"current-password";
    message(info);
  }

  function logout(info="") {
    token="";
    currentUser=null;
    sessionStorage.removeItem(tokenKey);
    showAuth("login",info);
  }

  async function enterWorkspace() {
    currentUser=await request("/auth/me");
    $("#authShell").classList.add("hidden");
    $("#appShell").classList.remove("hidden");
    $("#workspaceName").textContent=currentUser.organization_name;
    $("#userName").textContent=currentUser.full_name;
    $("#userRole").textContent=currentUser.role;
    $("#userAvatar").textContent=initials(currentUser.full_name);
    $("#topAvatar").textContent=initials(currentUser.full_name);
    const auditNav=$('.nav button[data-view="audit"]');
    if(auditNav)auditNav.classList.toggle("hidden",!["admin","manager"].includes(currentUser.role));
    await loadView("dashboard");
  }

  async function boot() {
    $("#authSwitch").addEventListener("click",()=>showAuth(authMode==="login"?"register":"login"));
    $("#authForm").addEventListener("submit",submitAuth);
    $("#signout").addEventListener("click",()=>logout());
    $$(".nav button").forEach(button=>button.addEventListener("click",()=>loadView(button.dataset.view)));
    $("#viewRoot").addEventListener("click",handleViewClick);
    $("#viewRoot").addEventListener("submit",handleViewSubmit);
    $("#modalRoot").addEventListener("submit",handleModalSubmit);
    $("#modalRoot").addEventListener("click",e=>{if(e.target.id==="modalRoot"||e.target.closest("[data-close]"))closeModal();});
    if(token){
      try { await enterWorkspace(); return; }
      catch { logout("Please sign in to continue."); return; }
    }
    showAuth("login");
  }

  async function submitAuth(event) {
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    const payload={email:String(form.get("email")||"").trim().toLowerCase(),password:String(form.get("password")||"")};
    if(authMode==="register"){
      payload.organization_name=String(form.get("organization_name")||"").trim();
      payload.full_name=String(form.get("full_name")||"").trim();
    }
    $("#authSubmit").disabled=true;
    try{
      const result=await request(authMode==="register"?"/auth/register":"/auth/login",{method:"POST",body:JSON.stringify(payload)});
      token=result.access_token;
      sessionStorage.setItem(tokenKey,token);
      await enterWorkspace();
    }catch(error){message(error.message);}
    finally{$("#authSubmit").disabled=false;}
  }

  function pageHead(title,subtitle,action=""){
    return '<div class="page-head"><div><h1>'+esc(title)+'</h1><p>'+esc(subtitle)+'</p></div>'+action+'</div>';
  }
  function metric(label,value,note){
    return '<div class="metric"><div class="metric-label">'+esc(label)+'</div><strong>'+esc(value)+'</strong><small>'+esc(note||"")+'</small></div>';
  }
  function empty(text){
    return '<div class="empty">'+esc(text)+'</div>';
  }
  function table(headers,rows){
    if(!rows.length)return empty("No records yet. Use the action above to add your first record.");
    return '<div class="table-wrap"><table class="data"><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.join("")+'</tbody></table></div>';
  }
  function person(name,email){
    return '<div class="person"><span class="initial">'+esc(initials(name))+'</span><span><b>'+esc(name)+'</b><small>'+esc(email||"")+'</small></span></div>';
  }
  function statusPill(value){
    const cls=String(value||"").toLowerCase().replace(/[^a-z]+/g,"-");
    return '<span class="pill '+esc(cls)+'">'+esc(value)+'</span>';
  }
  function setViewTitle(view){
    const labels={dashboard:"Overview",contacts:"Contacts",companies:"Companies",deals:"Deals",tasks:"Tasks",team:"Team",audit:"Audit log",gmail:"Gmail",financial:"Financials"};
    $("#crumb").textContent=labels[view]||view;
    $("#topTitle").textContent=view==="dashboard"?"Sales overview":labels[view]||view;
    $$(".nav button").forEach(b=>b.classList.toggle("active",b.dataset.view===view));
  }

  async function loadView(view){
    currentView=view;
    setViewTitle(view);
    const root=$("#viewRoot");
    root.innerHTML='<div class="panel">'+empty("Loading workspace data…")+'</div>';
    try{
      if(view==="dashboard")await renderDashboard(root);
      if(view==="contacts")await renderContacts(root);
      if(view==="companies")await renderCompanies(root);
      if(view==="deals")await renderDeals(root);
      if(view==="tasks")await renderTasks(root);
      if(view==="team")await renderTeam(root);
      if(view==="audit")await renderAudit(root);
      if(view==="gmail")await renderGmail(root);
      if(view==="financial")await renderFinancial(root);
    }catch(error){root.innerHTML='<div class="panel">'+empty(error.message)+'</div>';}
  }

  async function loadCore(){
    const results=await Promise.all([
      request("/companies?limit=200"),
      request("/contacts?limit=200"),
      request("/deals?limit=300"),
      request("/tasks?include_completed=true&limit=300")
    ]);
    [companies,contacts,deals,tasks]=results;
  }

  async function renderDashboard(root){
    await loadCore();
    const report=await request("/analytics/financial");
    const open=deals.filter(d=>!["Won","Lost"].includes(d.stage));
    const actions=tasks.filter(t=>!t.completed_at).sort((a,b)=>(a.due_at||"9999").localeCompare(b.due_at||"9999")).slice(0,5);
    const stageNames=["New","Qualified","Proposal","Won","Lost"];
    const bars=stageNames.map(stage=>{
      const amount=deals.filter(d=>d.stage===stage).reduce((sum,d)=>sum+Number(d.amount||0),0);
      const max=Math.max(1,...stageNames.map(s=>deals.filter(d=>d.stage===s).reduce((sum,d)=>sum+Number(d.amount||0),0)));
      return '<div class="bar-row"><b>'+stage+'</b><div class="track"><div class="fill" style="width:'+(amount/max*100)+'%"></div></div><span>'+deals.filter(d=>d.stage===stage).length+'</span></div>';
    }).join("");
    const recent=contacts.slice(0,5).map(c=>'<tr><td>'+person(c.name,c.email)+'</td><td>'+esc(c.status)+'</td><td>'+esc(c.lead_score)+'/100</td></tr>');
    root.innerHTML=pageHead("Good work starts with clarity.","Your sales workspace, updated from PostgreSQL.",'<button class="btn primary" data-add="deal">＋ Create deal</button>')
      +'<div class="cards">'+metric("Contacts",contacts.length,"Workspace contacts")+metric("Open deals",open.length,"Active opportunities")+metric("Open pipeline",money(report.open_pipeline,report.currency),"Unweighted deal value")+metric("Won revenue",money(report.won_revenue,report.currency),"Closed-won CRM deals")+'</div>'
      +'<div class="grid2"><section class="panel"><div class="panel-head"><div><h2>Pipeline by stage</h2><small>Open and won deal amounts</small></div><button class="btn small" data-view-jump="deals">View deals →</button></div><div class="bar-list">'+bars+'</div></section>'
      +'<section class="panel"><div class="panel-head"><div><h2>Next actions</h2><small>Tasks assigned in this workspace</small></div><button class="btn small" data-view-jump="tasks">All tasks →</button></div>'
      +(actions.length?actions.map(t=>'<div class="task-row"><div class="task-main"><b>'+esc(t.title)+'</b><small>Due '+esc(dateText(t.due_at))+'</small></div>'+statusPill("Open")+'</div>').join(""):empty("No open tasks."))+'</section></div>'
      +'<section class="panel" style="margin-top:15px"><div class="panel-head"><div><h2>Recent contacts</h2><small>Latest contact records</small></div><button class="btn small" data-view-jump="contacts">All contacts →</button></div>'
      +table(["Contact","Status","Lead score"],recent)+'</section>';
  }

  async function renderContacts(root){
    await loadCore();
    const rows=contacts.map(c=>'<tr><td>'+person(c.name,c.email)+'</td><td>'+esc(c.company_id?companyName(c.company_id):"—")+'</td><td>'+statusPill(c.status)+'</td><td>'+esc(c.lead_score)+'/100</td><td><button class="btn small" data-edit-contact="'+esc(c.id)+'">Edit</button> <button class="btn small" data-timeline="'+esc(c.id)+'">Timeline</button> <button class="btn small" data-log-activity="'+esc(c.id)+'">Log activity</button> <button class="btn small" data-archive="contact" data-id="'+esc(c.id)+'">Archive</button></td></tr>');
    root.innerHTML=pageHead("Contacts","Manage people, qualification and engagement.",'<button class="btn primary" data-add="contact">＋ Add contact</button>')
      +'<div class="toolbar"><input class="search" id="contactSearch" placeholder="Search contacts by name or email"></div><section class="panel" id="contactTable">'+table(["Contact","Company","Status","Lead score","Activity"],rows)+'</section>';
  }
  function companyName(id){const c=companies.find(x=>x.id===id);return c?c.name:"—";}

  async function renderCompanies(root){
    companies=await request("/companies?limit=200");
    const rows=companies.map(c=>'<tr><td><b>'+esc(c.name)+'</b></td><td>'+esc(c.industry||"—")+'</td><td>'+esc(c.domain||"—")+'</td><td>'+esc(c.website||"—")+'</td><td><button class="btn small" data-edit-company="'+esc(c.id)+'">Edit</button> <button class="btn small" data-archive="company" data-id="'+esc(c.id)+'">Archive</button></td></tr>');
    root.innerHTML=pageHead("Companies","Organize accounts and associate contacts with businesses.",'<button class="btn primary" data-add="company">＋ Add company</button>')
      +'<section class="panel">'+table(["Company","Industry","Domain","Website","Actions"],rows)+'</section>';
  }

  async function renderDeals(root){
    await loadCore();
    const stages=["New","Qualified","Proposal","Won","Lost"];
    const columns=stages.map(stage=>{
      const subset=deals.filter(d=>d.stage===stage);
      return '<div class="stage"><div class="stage-head"><span>'+stage+'</span><small>'+subset.length+' · '+money(subset.reduce((sum,d)=>sum+Number(d.amount||0),0),"INR")+'</small></div>'
       +subset.map(d=>'<article class="deal-card"><b>'+esc(d.name)+'</b><small>'+esc(companyName(d.company_id))+' · '+esc(contactName(d.contact_id))+'</small><strong>'+money(d.amount,d.currency)+'</strong><div style="margin-top:8px"><select class="stage-change" data-deal="'+esc(d.id)+'" aria-label="Change deal stage">'+stages.map(s=>'<option '+(s===d.stage?"selected":"")+'>'+s+'</option>').join("")+'</select></div><small>Close: '+esc(dateText(d.expected_close_date))+'</small><div style="display:flex;gap:6px;margin-top:8px"><button class="btn small" data-edit-deal="'+esc(d.id)+'">Edit</button><button class="btn small" data-archive="deal" data-id="'+esc(d.id)+'">Archive</button></div></article>').join("")+ '</div>';
    }).join("");
    root.innerHTML=pageHead("Deals pipeline","Track opportunities from discovery to close.",'<button class="btn primary" data-add="deal">＋ Create deal</button>')
     +'<div class="cards">'+metric("All deals",deals.length,"Open, won and lost")+metric("Pipeline",money(deals.filter(d=>!["Won","Lost"].includes(d.stage)).reduce((s,d)=>s+Number(d.amount||0),0)),"Open opportunity value")+metric("Won deals",deals.filter(d=>d.stage==="Won").length,"Closed wins")+metric("Lost deals",deals.filter(d=>d.stage==="Lost").length,"Closed lost")+'</div>'
     +'<div class="pipeline">'+columns+'</div>';
  }
  function contactName(id){const c=contacts.find(x=>x.id===id);return c?c.name:"Unassigned";}

  async function renderTasks(root){
    tasks=await request("/tasks?include_completed=true&limit=300");
    const rows=tasks.map(t=>'<div class="task-row"><input type="checkbox" data-complete="'+esc(t.id)+'" '+(t.completed_at?"checked":"")+' aria-label="Toggle task completion"><div class="task-main"><b>'+esc(t.title)+'</b><small>Due '+esc(dateText(t.due_at))+' · '+esc(contactName(t.contact_id))+'</small></div>'+statusPill(t.completed_at?"Done":"Open")+'<button class="btn small" data-edit-task="'+esc(t.id)+'">Edit</button><button class="btn small" data-archive="task" data-id="'+esc(t.id)+'">Archive</button></div>');
    root.innerHTML=pageHead("Tasks & follow-ups","Keep follow-through visible across your team.",'<button class="btn primary" data-add="task">＋ Add task</button>')
      +'<section class="panel">'+(rows.length?rows.join(""):empty("No tasks yet."))+'</section>';
  }

  async function renderTeam(root){
    members=await request("/team/members");
    const memberControls=currentUser.role==="admin";
    const rows=members.map(m=>'<div class="member-row">'+person(m.full_name,m.email)+'<span style="margin-left:auto;display:flex;gap:7px;align-items:center">'+(memberControls?'<select data-member-role="'+esc(m.user_id)+'" aria-label="Member role"><option value="admin" '+(m.role==="admin"?"selected":"")+'>Admin</option><option value="manager" '+(m.role==="manager"?"selected":"")+'>Manager</option><option value="sales" '+(m.role==="sales"?"selected":"")+'>Sales</option><option value="viewer" '+(m.role==="viewer"?"selected":"")+'>Viewer</option></select><button class="btn small" data-member-save="'+esc(m.user_id)+'">Save role</button><button class="btn small" data-member-remove="'+esc(m.user_id)+'">Remove</button>':statusPill(m.role))+'</span></div>').join("");
    root.innerHTML=pageHead("Team","Workspace membership and role-based access.",memberControls?'<button class="btn primary" data-add="member">＋ Add existing user</button>':"")
      +'<section class="panel"><div class="notice">Only an admin can add a user, and the user must already have an account in this CRM installation. Viewer access is read-only.</div>'+(rows||empty("No members found."))+'</section>';
  }

  async function renderGmail(root){
    const status=await request("/integrations/gmail/status");
    root.innerHTML=pageHead("Gmail integration","Optional read-only mailbox metadata. LeadFlow never sends email.",'<button class="btn primary" data-gmail-connect>Connect Gmail</button>')
      +'<section class="panel"><div class="panel-head"><div><h2>Connection status</h2><small>Google OAuth · gmail.readonly scope</small></div>'+statusPill(status.connected?"Connected":"Not connected")+'</div>'
      +'<p class="muted">'+(status.connected?"Connected mailbox: "+esc(status.email):"Connect a Google account after configuring OAuth client credentials and the token-encryption key on the API server.")+'</p>'
      +'<div class="notice">This integration reads message metadata and snippets only. It cannot send, modify, archive or delete email.</div>'
      +(status.connected?'<button class="btn" data-gmail-refresh>Refresh message metadata</button><div id="gmailMessages"></div>':"")+'</section>';
  }


  async function renderAudit(root){
    const events=await request("/audit/events?limit=150");
    const rows=events.map(item=>'<tr><td>'+esc(new Date(item.created_at).toLocaleString())+'</td><td>'+esc(item.action.replaceAll("_"," "))+'</td><td>'+esc(item.entity_type)+'</td><td>'+esc(item.entity_id)+'</td><td>'+esc(item.actor_user_id||"System")+'</td></tr>');
    root.innerHTML=pageHead("Audit log","Workspace-level history of record, role and archive changes.")
      +'<section class="panel"><div class="notice">Audit records are append-only from the CRM API. Access is limited to workspace admins and managers.</div>'
      +table(["Time","Action","Record type","Record ID","Actor"],rows)+'</section>';
  }

  async function renderFinancial(root){
    const [summary,forecast]=await Promise.all([request("/analytics/financial"),request("/analytics/forecast")]);
    const rows=forecast.months.map(m=>'<tr><td>'+esc(m.month)+'</td><td>'+esc(m.deal_count)+'</td><td>'+money(m.open_amount,forecast.currency)+'</td><td>'+money(m.weighted_amount,forecast.currency)+'</td></tr>');
    root.innerHTML=pageHead("Financial overview","Revenue and forecasting based only on CRM deal records.")
      +'<div class="cards">'+metric("Won revenue",money(summary.won_revenue,summary.currency),"Closed-won deal value")+metric("Open pipeline",money(summary.open_pipeline,summary.currency),"Unweighted value")+metric("Weighted forecast",money(summary.weighted_forecast,summary.currency),"Probability-weighted estimate")+metric("Open deals",summary.open_deals,"Won deals: "+summary.won_deals)+'</div>'
      +'<section class="panel"><div class="panel-head"><div><h2>Forecast by expected close month</h2><small>Stage probabilities applied to open deals</small></div></div>'
      +table(["Month","Deals","Open amount","Weighted amount"],rows)
      +'<div class="notice">'+esc(summary.methodology)+'</div></section>'
      +'<p class="muted" style="font-size:11px">This is not a bank feed, accounting ledger, audited revenue statement or financial advice. No Bank Marketing Intelligence data is connected.</p>';
  }

  async function openEditForm(kind, recordId){
    await loadCore();
    const record=(kind==="company"?companies:contacts).find(item=>item.id===recordId);
    if(!record)throw new Error("Record not found in the current workspace.");
    let fields="";
    if(kind==="company"){
      fields='<div class="field"><label>Name</label><input name="name" required maxlength="180" value="'+esc(record.name)+'"></div>'+
        '<div class="field"><label>Industry</label><input name="industry" maxlength="120" value="'+esc(record.industry||"")+'"></div>'+
        '<div class="field"><label>Domain</label><input name="domain" maxlength="180" value="'+esc(record.domain||"")+'"></div>'+
        '<div class="field"><label>Website</label><input name="website" type="url" value="'+esc(record.website||"")+'"></div>'+
        '<div class="field full"><label>Phone</label><input name="phone" value="'+esc(record.phone||"")+'"></div>';
    }else{
      fields='<div class="field"><label>Full name</label><input name="name" required maxlength="160" value="'+esc(record.name)+'"></div>'+
        '<div class="field"><label>Email</label><input name="email" type="email" value="'+esc(record.email||"")+'"></div>'+
        '<div class="field"><label>Company</label><select name="company_id">'+selectOptions(companies,"No company")+'</select></div>'+
        '<div class="field"><label>Phone</label><input name="phone" value="'+esc(record.phone||"")+'"></div>'+
        '<div class="field"><label>Job title</label><input name="job_title" value="'+esc(record.job_title||"")+'"></div>'+
        '<div class="field"><label>Status</label><select name="status"><option>New</option><option>Qualified</option><option>Customer</option><option>Disqualified</option></select></div>'+
        '<div class="field full"><label>Lead source</label><select name="lead_source"><option value="">Not specified</option><option>Inbound</option><option>Referral</option><option>Website</option><option>Event</option><option>Outbound</option><option>Partner</option></select></div>';
    }
    const title=kind==="company"?"Edit company":"Edit contact";
    showModal(title,"Update this record in the current workspace.",'<form id="recordForm" data-edit-kind="'+kind+'" data-record-id="'+esc(recordId)+'"><div class="form-grid">'+fields+'</div><div class="form-error" id="formError"></div><div class="modal-actions"><button class="btn" type="button" data-close>Cancel</button><button class="btn primary" type="submit">Save changes</button></div></form>');
    const form=$("#recordForm");
    if(kind==="contact"){
      form.elements.company_id.value=record.company_id||"";
      form.elements.status.value=record.status;
      form.elements.lead_source.value=record.lead_source||"";
    }
  }


  async function openEditDealForm(recordId){
    await loadCore();
    const deal=deals.find(item=>item.id===recordId);
    if(!deal)throw new Error("Deal not found.");
    const fields='<div class="field full"><label>Deal name</label><input name="name" required maxlength="180" value="'+esc(deal.name)+'"></div>'+
      '<div class="field"><label>Company</label><select name="company_id">'+selectOptions(companies,"No company")+'</select></div>'+
      '<div class="field"><label>Primary contact</label><select name="contact_id">'+selectOptions(contacts,"Unassigned")+'</select></div>'+
      '<div class="field"><label>Amount ('+esc(deal.currency)+')</label><input name="amount" type="number" min="0" step="0.01" value="'+esc(deal.amount)+'" required></div>'+
      '<div class="field"><label>Stage</label><select name="stage"><option>New</option><option>Qualified</option><option>Proposal</option><option>Won</option><option>Lost</option></select></div>'+
      '<div class="field"><label>Probability (%)</label><input name="probability" type="number" min="0" max="100" value="'+esc(deal.probability)+'"></div>'+
      '<div class="field"><label>Expected close</label><input name="expected_close_date" type="date" value="'+esc(deal.expected_close_date||"")+'"></div>';
    showModal("Edit deal","Update the opportunity and sales forecast.",'<form id="recordForm" data-edit-kind="deal" data-record-id="'+esc(recordId)+'"><div class="form-grid">'+fields+'</div><div class="form-error" id="formError"></div><div class="modal-actions"><button class="btn" type="button" data-close>Cancel</button><button class="btn primary" type="submit">Save changes</button></div></form>');
    const form=$("#recordForm");
    form.elements.company_id.value=deal.company_id||"";
    form.elements.contact_id.value=deal.contact_id||"";
  }

  async function openEditTaskForm(recordId){
    await loadCore();
    if(!members.length)members=await request("/team/members");
    const task=tasks.find(item=>item.id===recordId);
    if(!task)throw new Error("Task not found.");
    const assignees=members.map(m=>({id:m.user_id,name:m.full_name}));
    const fields='<div class="field full"><label>Task title</label><input name="title" required maxlength="200" value="'+esc(task.title)+'"></div>'+
      '<div class="field"><label>Contact</label><select name="contact_id">'+selectOptions(contacts,"Unassigned")+'</select></div>'+
      '<div class="field"><label>Deal</label><select name="deal_id">'+selectOptions(deals,"Unassigned")+'</select></div>'+
      '<div class="field"><label>Assignee</label><select name="assigned_user_id">'+selectOptions(assignees,"Current user")+'</select></div>'+
      '<div class="field"><label>Due date</label><input name="due_at" type="date" value="'+esc(task.due_at?task.due_at.slice(0,10):"")+'"></div>'+
      '<div class="field"><label>Status</label><select name="completed"><option value="false" '+(!task.completed_at?"selected":"")+'>Open</option><option value="true" '+(task.completed_at?"selected":"")+'>Completed</option></select></div>';
    showModal("Edit task","Update owner, customer links, due date and status.",'<form id="recordForm" data-edit-kind="task" data-record-id="'+esc(recordId)+'"><div class="form-grid">'+fields+'</div><div class="form-error" id="formError"></div><div class="modal-actions"><button class="btn" type="button" data-close>Cancel</button><button class="btn primary" type="submit">Save changes</button></div></form>');
    const form=$("#recordForm");
    form.elements.contact_id.value=task.contact_id||"";
    form.elements.deal_id.value=task.deal_id||"";
    form.elements.assigned_user_id.value=task.assigned_user_id||"";
  }

  async function openTimeline(contactId){
    const contact=contacts.find(c=>c.id===contactId);
    const events=await request("/contacts/"+contactId+"/timeline");
    const list=events.map(a=>'<div class="timeline-row"><div class="task-main"><b>'+esc(a.subject)+'</b><small>'+esc(a.kind)+' · '+esc(new Date(a.occurred_at).toLocaleString())+'</small>'+(a.body?'<p class="muted">'+esc(a.body)+'</p>':"")+'</div></div>').join("");
    showModal("Activity timeline","Customer history for "+(contact?contact.name:"contact"),'<div class="timeline-list">'+(list||empty("No timeline activity recorded."))+'</div>');
  }

  function showModal(title,subtitle,body){
    $("#modalRoot").innerHTML='<div class="modal-backdrop" id="modalBackdrop"><section class="modal"><h2>'+esc(title)+'</h2><p>'+esc(subtitle)+'</p>'+body+'<div class="modal-actions"><button class="btn" data-close>Close</button></div></section></div>';
  }
  function closeModal(){$("#modalRoot").innerHTML="";}

  function selectOptions(items,placeholder){
    return '<option value="">'+esc(placeholder)+'</option>'+items.map(item=>'<option value="'+esc(item.id)+'">'+esc(item.name)+'</option>').join("");
  }

  async function openForm(kind, context={}){
    if(["contact","deal","task","activity"].includes(kind))await loadCore();
    if(kind==="task" && !members.length)members=await request("/team/members");
    const fields={
      company:
        '<div class="field"><label>Name</label><input name="name" required maxlength="180"></div>'+
        '<div class="field"><label>Industry</label><input name="industry" maxlength="120"></div>'+
        '<div class="field"><label>Domain</label><input name="domain" maxlength="180"></div>'+
        '<div class="field"><label>Website</label><input name="website" type="url"></div>'+
        '<div class="field full"><label>Phone</label><input name="phone"></div>',
      contact:
        '<div class="field"><label>Full name</label><input name="name" required maxlength="160"></div>'+
        '<div class="field"><label>Email</label><input name="email" type="email"></div>'+
        '<div class="field"><label>Company</label><select name="company_id">'+selectOptions(companies,"No company")+'</select></div>'+
        '<div class="field"><label>Phone</label><input name="phone"></div>'+
        '<div class="field"><label>Job title</label><input name="job_title"></div>'+
        '<div class="field"><label>Status</label><select name="status"><option>New</option><option>Qualified</option><option>Customer</option><option>Disqualified</option></select></div>'+
        '<div class="field full"><label>Lead source</label><select name="lead_source"><option value="">Not specified</option><option>Inbound</option><option>Referral</option><option>Website</option><option>Event</option><option>Outbound</option><option>Partner</option></select></div>',
      deal:
        '<div class="field full"><label>Deal name</label><input name="name" required maxlength="180"></div>'+
        '<div class="field"><label>Company</label><select name="company_id">'+selectOptions(companies,"No company")+'</select></div>'+
        '<div class="field"><label>Primary contact</label><select name="contact_id">'+selectOptions(contacts,"Unassigned")+'</select></div>'+
        '<div class="field"><label>Amount (INR)</label><input name="amount" type="number" min="0" step="0.01" value="0" required></div>'+
        '<div class="field"><label>Stage</label><select name="stage"><option>New</option><option>Qualified</option><option>Proposal</option><option>Won</option><option>Lost</option></select></div>'+
        '<div class="field"><label>Probability (%) optional</label><input name="probability" type="number" min="0" max="100" placeholder="Use stage default"></div>'+
        '<div class="field"><label>Expected close</label><input name="expected_close_date" type="date"></div>',
      task:
        '<div class="field full"><label>Task title</label><input name="title" required maxlength="200"></div>'+
        '<div class="field"><label>Contact</label><select name="contact_id">'+selectOptions(contacts,"Unassigned")+'</select></div>'+
        '<div class="field"><label>Deal</label><select name="deal_id">'+selectOptions(deals,"Unassigned")+'</select></div>'+
        '<div class="field"><label>Assignee</label><select name="assigned_user_id">'+selectOptions(members.map(m=>({id:m.user_id,name:m.full_name})),"Current user")+'</select></div>'+
        '<div class="field"><label>Due date</label><input name="due_at" type="date"></div>',
      activity:
        '<input type="hidden" name="contact_id" value="'+esc(context.contactId||"")+'">'+
        '<div class="field"><label>Activity type</label><select name="kind"><option>note</option><option>call</option><option>meeting</option><option>email</option></select></div>'+
        '<div class="field"><label>Subject</label><input name="subject" required maxlength="200"></div>'+
        '<div class="field full"><label>Details</label><textarea name="body" rows="4" maxlength="10000" placeholder="Add a note about this interaction"></textarea></div>',
      member:
        '<div class="field full"><label>Existing account email</label><input name="email" type="email" required></div>'+
        '<div class="field full"><label>Role</label><select name="role"><option value="sales">Sales</option><option value="manager">Manager</option><option value="viewer">Viewer</option></select></div>'
    };
    const labels={company:"Add company",contact:"Add contact",deal:"Create deal",task:"Add task",activity:"Log activity",member:"Add team member"};
    showModal(labels[kind],"This record will be saved to the authenticated workspace database.",'<form id="recordForm"><div class="form-grid">'+fields[kind]+'</div><div class="form-error" id="formError"></div><div class="modal-actions"><button class="btn" type="button" data-close>Cancel</button><button class="btn primary" type="submit">Save</button></div></form>');
  }

  async function handleModalSubmit(event){
    if(event.target.id!=="recordForm")return;
    event.preventDefault();
    const editKind=event.target.dataset.editKind||"";
    const editId=event.target.dataset.recordId||"";
    const kind=editKind||currentModalKind();
    const data=Object.fromEntries(new FormData(event.target).entries());
    const basePath={company:"/companies",contact:"/contacts",deal:"/deals",task:"/tasks",activity:"/activities",member:"/team/members"}[kind];
    const path=basePath+(editKind?"/"+editId:"");
    try{
      if(kind==="deal"){
        data.amount=Number(data.amount||0);
        data.currency="INR";
        if(data.probability==="")delete data.probability;else data.probability=Number(data.probability);
        if(!data.company_id)delete data.company_id;
        if(!data.contact_id)delete data.contact_id;
        if(!data.expected_close_date)delete data.expected_close_date;
      }
      if(kind==="contact"){
        if(data.email===""){if(editKind)data.email=null;else delete data.email;}
        if(!data.company_id)data.company_id=null;
      }
      if(kind==="task"){
        if(!data.contact_id)data.contact_id=null;
        if(!data.deal_id)data.deal_id=null;
        if(!data.assigned_user_id)data.assigned_user_id=null;
        if(data.due_at)data.due_at=new Date(data.due_at+"T23:59:00").toISOString();else data.due_at=null;
        if(data.completed!==undefined)data.completed=data.completed==="true";
      }
      if(kind==="company" && !data.website){if(editKind)data.website=null;else delete data.website;}
      if(kind==="activity" && !data.body)delete data.body;
      if(kind==="deal" && editKind){
        if(!data.company_id)data.company_id=null;
        if(!data.contact_id)data.contact_id=null;
        if(!data.expected_close_date)data.expected_close_date=null;
      }
      await request(path,{method:editKind?"PATCH":"POST",body:JSON.stringify(data)});
      closeModal();
      await loadView(currentView);
    }catch(error){$("#formError").textContent=error.message;}
  }

  function currentModalKind(){
    const title=$("#modalRoot .modal h2")?.textContent||"";
    if(title==="Add company"||title==="Edit company")return "company";
    if(title==="Add contact"||title==="Edit contact")return "contact";
    if(title==="Create deal"||title==="Edit deal")return "deal";
    if(title==="Add task"||title==="Edit task")return "task";
    if(title==="Log activity")return "activity";
    if(title==="Add team member")return "member";
    return "";
  }

  async function handleViewSubmit(event){
    if(event.target.id==="contactSearchForm")event.preventDefault();
  }

  async function handleViewClick(event){
    const add=event.target.closest("[data-add]");
    if(add){await openForm(add.dataset.add);return;}
    const jump=event.target.closest("[data-view-jump]");
    if(jump){await loadView(jump.dataset.viewJump);return;}
    const editContact=event.target.closest("[data-edit-contact]");
    if(editContact){await openEditForm("contact",editContact.dataset.editContact);return;}
    const editCompany=event.target.closest("[data-edit-company]");
    if(editCompany){await openEditForm("company",editCompany.dataset.editCompany);return;}
    const editDeal=event.target.closest("[data-edit-deal]");
    if(editDeal){await openEditDealForm(editDeal.dataset.editDeal);return;}
    const editTask=event.target.closest("[data-edit-task]");
    if(editTask){await openEditTaskForm(editTask.dataset.editTask);return;}
    const archive=event.target.closest("[data-archive]");
    if(archive){
      const labels={company:"company",contact:"contact",deal:"deal",task:"task"};
      const paths={company:"companies",contact:"contacts",deal:"deals",task:"tasks"};
      if(!window.confirm("Archive this "+labels[archive.dataset.archive]+"? It will be hidden from active views but not hard-deleted."))return;
      try{await request("/"+paths[archive.dataset.archive]+"/"+archive.dataset.id,{method:"DELETE"});await loadView(currentView);}
      catch(error){alert(error.message);}
      return;
    }
    const memberSave=event.target.closest("[data-member-save]");
    if(memberSave){
      const role=$('[data-member-role="'+memberSave.dataset.memberSave+'"]');
      try{await request("/team/members/"+memberSave.dataset.memberSave,{method:"PATCH",body:JSON.stringify({role:role.value})});await loadView("team");}
      catch(error){alert(error.message);}
      return;
    }
    const memberRemove=event.target.closest("[data-member-remove]");
    if(memberRemove){
      if(!window.confirm("Remove this user from the workspace?"))return;
      try{await request("/team/members/"+memberRemove.dataset.memberRemove,{method:"DELETE"});await loadView("team");}
      catch(error){alert(error.message);}
      return;
    }
    const timeline=event.target.closest("[data-timeline]");
    if(timeline){await openTimeline(timeline.dataset.timeline);return;}
    const logActivity=event.target.closest("[data-log-activity]");
    if(logActivity){await openForm("activity",{contactId:logActivity.dataset.logActivity});return;}
    const complete=event.target.closest("[data-complete]");
    if(complete){complete.disabled=true;try{await request("/tasks/"+complete.dataset.complete+"/complete",{method:"PATCH"});await loadView("tasks");}catch(error){alert(error.message);}return;}
    if(event.target.closest("[data-gmail-connect]")){
      try{const result=await request("/integrations/gmail/connect");window.open(result.authorization_url,"_blank","noopener,noreferrer");}
      catch(error){alert(error.message);}
      return;
    }
    if(event.target.closest("[data-gmail-refresh]")){
      const area=$("#gmailMessages");
      try{
        const result=await request("/integrations/gmail/messages?limit=20");
        area.innerHTML=result.messages.map(m=>'<div class="email-row"><div class="task-main"><b>'+esc(m.subject)+'</b><small>'+esc(m.from)+' · '+esc(m.date)+'</small><small>'+esc(m.snippet)+'</small></div></div>').join("")||empty("No messages returned.");
      }catch(error){area.innerHTML=empty(error.message);}
      return;
    }
  }

  $("#viewRoot").addEventListener("input",event=>{
    if(event.target.id==="contactSearch"){
      const query=event.target.value.toLowerCase();
      const rows=contacts.filter(c=>(c.name+" "+(c.email||"")).toLowerCase().includes(query)).map(c=>'<tr><td>'+person(c.name,c.email)+'</td><td>'+esc(companyName(c.company_id))+'</td><td>'+statusPill(c.status)+'</td><td>'+esc(c.lead_score)+'/100</td><td><button class="btn small" data-edit-contact="'+esc(c.id)+'">Edit</button> <button class="btn small" data-timeline="'+esc(c.id)+'">Timeline</button> <button class="btn small" data-log-activity="'+esc(c.id)+'">Log activity</button> <button class="btn small" data-archive="contact" data-id="'+esc(c.id)+'">Archive</button></td></tr>');
      $("#contactTable").innerHTML=table(["Contact","Company","Status","Lead score","Activity"],rows);
    }
  });

  $("#viewRoot").addEventListener("change",async event=>{
    const completion=event.target.closest("[data-complete]");
    if(completion){
      try{await request("/tasks/"+completion.dataset.complete,{method:"PATCH",body:JSON.stringify({completed:completion.checked})});await loadView("tasks");}
      catch(error){alert(error.message);await loadView("tasks");}
      return;
    }
    const stage=event.target.closest("[data-deal]");
    if(stage){
      try{
        await request("/deals/"+stage.dataset.deal,{method:"PATCH",body:JSON.stringify({stage:stage.value})});
        await loadView("deals");
      }catch(error){alert(error.message);await loadView("deals");}
    }
  });

  window.addEventListener("load",boot);
})();
