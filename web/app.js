"use strict";
const $=id=>document.getElementById(id);
const element=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n;};
const append=(n,...nodes)=>{nodes.forEach(x=>n.append(x));return n;};
const safeLink=(url,label)=>{try{const u=new URL(url);if(!["http:","https:"].includes(u.protocol)||u.username||u.password)return element("span","meta","Link unavailable");const a=element("a","",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}catch{return element("span","meta","Link unavailable");}};
const examples={"AI/Data":"Fictional final-year AI student. Python, SQL, pandas, machine learning, NLP and computer vision projects. Seeking junior data science or an internship.","Robotics/Automation":"Fictional robotics graduate. ROS2, C++, Python, embedded systems, mobile navigation, sensors and control systems. Seeking a graduate engineering role.","Business":"Fictional business graduate. Excel, Power BI, financial analysis, marketing coursework and presentations. Seeking an entry-level business role."};
let lastReport=null;
function number(v){return typeof v==="number"&&Number.isFinite(v)?v.toFixed(3):"—";}
function text(v){return v===null||v===undefined||v===""?"Not reported":String(v);}
function clear(n){n.replaceChildren();}
function notice(msg){return element("div","notice",msg);}
function setTab(tab){document.querySelectorAll("[data-tab]").forEach(b=>{b.classList.toggle("active",b.dataset.tab===tab);b.setAttribute("aria-selected",String(b.dataset.tab===tab));});document.querySelectorAll(".tab-content").forEach(p=>p.hidden=p.id!==tab);}
document.querySelectorAll("[data-tab]").forEach(b=>b.addEventListener("click",()=>setTab(b.dataset.tab)));
$("example").addEventListener("click",()=>{$("file").value="";$("profile").value=examples[$("field").value]||examples["AI/Data"];});
$("file").addEventListener("change",()=>{if($("file").files.length)$("profile").value="";});
$("profile").addEventListener("input",()=>{if($("profile").value.trim())$("file").value="";});
$("worldwide").addEventListener("change",()=>{
 document.querySelectorAll('input[name="country"]:not(#worldwide)').forEach(c=>{c.disabled=$("worldwide").checked;});
 if($("worldwide").checked)$("other-countries").open=false;
});
function renderJob(j){
 const card=element("article","job"), head=element("div","job-head"), name=element("div");
 append(name,element("h4","",j.title),element("div","meta",[j.company,j.location].filter(Boolean).join(" · ")||"Company/location not reported"));
 const score=element("div","score");append(score,element("strong","",number(j.similarity)),element("span","",j.fit_label||"Unclassified"));
 append(head,name,score);append(card,head);
 const foot=element("div","job-footer");append(foot,element("span","tag",j.source),element("span","tag",j.location_status==="uncertain"?"Location unclear":j.location_status==="global_remote"?"Global remote signal":j.location_status==="worldwide_destination"?"Worldwide destination — eligibility unverified":"Requested location signal"));
 if(j.entry_level_signal)append(foot,element("span","tag","Entry signal: "+(j.entry_level_basis||"detected")));
 append(foot,element("span","tag",typeof j.posted_age_days==="number"?"Posted "+j.posted_age_days+"d ago":"Posting age unknown"),safeLink(j.job_url,"View original listing ↗"));
 const apply=element("button","secondary","Prepare application");apply.type="button";apply.addEventListener("click",()=>prepareApplication(j));
 append(foot,apply);
 append(card,foot,element("p","meta","Snapshot only · Confirm current availability, eligibility and qualifications on the original listing."));
 return card;
}
function renderJobs(r){
 const p=$("jobs");clear(p);append(p,element("h3","","Direct opportunities"));
 if(!r.direct_jobs.length)append(p,notice("No direct opportunities satisfy the currently selected field, location, posting age, keyword and experience filters. Try Worldwide, Any field, a broader posting age or disabling Entry-level only, then rerun; no match is invented."));
 r.direct_jobs.forEach(j=>append(p,renderJob(j)));
 append(p,element("h3","","Other opportunities"),element("p","muted","Alternatives are separate from direct field matches. Review role relevance and requirements."));
 if(!r.alternative_jobs.length)append(p,element("p","muted","No alternatives within the current filters."));
 r.alternative_jobs.forEach(j=>append(p,renderJob(j)));
}
function renderCareer(r){
 const p=$("career");clear(p);append(p,element("h3","","Retrieved career evidence"),element("p","muted","ESCO and O*NET occupation records, not individual vacancy requirements."));
 r.career_evidence.forEach(h=>{const c=element("article","evidence");append(c,element("h4","",h.title),element("div","meta",h.source+" · "+String(h.section).replaceAll("_"," ")+" · relevance "+number(h.score)),element("p","",h.evidence),safeLink(h.source_url,"View occupational source ↗"));append(p,c);});
 if(!r.career_evidence.length)append(p,notice("No evidence retrieved."));
}
function renderSkills(r){
 const p=$("skills");clear(p);append(p,element("h3","","Occupational skill review"),element("p","muted","Literal phrase matching: not mentioned does not mean you lack that skill."));
 const skills=r.occupational_skill_review||[];
 if(!skills.length)append(p,notice("No comparable skill phrases were retrieved."));
 for(const [title,items] of [["Mentioned in profile",skills.filter(x=>x.found_in_profile)],["Not found in profile text",skills.filter(x=>!x.found_in_profile)]]){
 const c=element("section","skill-group");append(c,element("h4","",title));if(!items.length)append(c,element("p","muted","None."));
 for(const s of items){const row=element("div","skill-row");append(row,element("strong","",s.skill),safeLink(s.source_url,"Source ↗"),element("div","meta",s.occupation));append(c,row);}append(p,c);}
 append(p,element("h3","","Suggested next actions"));
 r.next_actions.forEach(a=>{const c=element("div","evidence");append(c,element("strong","",a.action),element("p","",a.title||a.skill),safeLink(a.url||a.source_url,"Open reference ↗"));append(p,c);});
}
function renderTrace(r){
 const p=$("trace");clear(p);append(p,element("h3","","Execution trace"),element("p","muted",r.trace.length+" steps · "+text(r.device)+" · "+text(r.seconds)+" seconds"));
 r.trace.forEach(s=>{const row=element("article","trace-step"),body=element("div");append(body,element("strong","",s.tool.replaceAll("_"," ")),element("p","",s.decision));if(s.sources){s.sources.forEach(src=>append(body,element("p","",src.source+" · "+src.mode+" · "+src.usable+" usable"+(src.error_type?" · "+src.error_type:""))));}
 const counts=Object.entries(s).filter(([k,v])=>!["step","tool","decision","sources","plan"].includes(k)&&typeof v==="number").map(([k,v])=>k.replaceAll("_"," ")+": "+v);if(counts.length)append(body,element("p","",counts.join(" · ")));if(s.plan)append(body,element("p","",s.plan.join(" → ")));append(row,element("span","step-number",s.step),body);append(p,row);});
}
function render(r){
 lastReport=r;$("empty").hidden=true;$("results").hidden=false;$("download").hidden=false;
 $("result-subtitle").textContent=r.target_field+" · "+r.countries.join(", ")+" · "+r.seconds+" s · "+r.device;
 $("pool").textContent=r.job_pool_count;$("direct-count").textContent=r.direct_jobs.length;$("evidence-count").textContent=r.career_evidence.length;
 const summary=r.search_summary||{};
 $("direct-detail").textContent=(summary.direct_candidates??r.direct_jobs.length)+" direct candidates before ranking limit";
 $("filter-summary").textContent="After location: "+(summary.location_count??"—")+" · after posting age: "+(summary.freshness_count??"—")+" · after title keywords: "+(summary.keyword_count??"—")+" · direct candidates: "+(summary.direct_candidates??"—");
 const feeds=$("feed-sources");clear(feeds);
 const labels={mena:"MENA / Apify",remotive:"Remotive",jobicy:"Jobicy",arbeitnow:"Arbeitnow"};
 const modes={api_read:"API retrieved",api_read_partial:"Partial API retrieval",cooldown_snapshot:"Cached (refresh cooldown)",fallback_snapshot:"API failed — using cache/snapshot",local_snapshot:"Saved snapshot"};
 (r.sources||[]).forEach(src=>{
   const line=element("div","feed-row");
   append(line,element("strong","",labels[src.source]||src.source),element("span","",src.usable+" usable / "+src.received+" received"),element("small","meta",(modes[src.mode]||src.mode)+(src.error_type?" · "+src.error_type:"")+(src.fetched_at?" · fetched "+src.fetched_at.slice(0,16).replace("T"," ")+" UTC":" · fetch time unknown")));
   append(feeds,line);
 });
 append(feeds,element("p","meta","Finite provider coverage; retrieved listings are not confirmed open. Counts include all enabled sources, before your preferences."));
 renderJobs(r);renderCareer(r);renderSkills(r);renderTrace(r);clear($("warnings"));r.warnings.forEach(w=>append($("warnings"),element("li","",w)));setTab("jobs");
}
async function loadStatus(){
 try{const res=await fetch("/api/status"),s=await res.json();$("system").textContent=s.model_ready&&s.knowledge_ready?"Local artifacts ready · "+s.device:"Local model or knowledge files missing";
 $("knowledge").textContent=s.knowledge.occupations?Number(s.knowledge.occupations).toLocaleString()+" occupations":"Not indexed";
 $("index-detail").textContent=s.knowledge.chunks?Number(s.knowledge.chunks).toLocaleString()+" searchable chunks":"Run notebook 07";
 const parent=$("benchmark-data");clear(parent);
 if(!s.benchmark.length){append(parent,element("p","muted","No saved model comparison found."));return;}
 const wrap=element("div","benchmark-scroll"),table=element("table"),thead=element("thead"),tr=element("tr");
 ["Model","Accuracy","Macro F1","Validation F1"].forEach(x=>append(tr,element("th","",x)));append(thead,tr);append(table,thead);
 const tbody=element("tbody");s.benchmark.forEach(x=>{const line=element("tr");append(line,element("td","",x.model));for(const k of ["accuracy","f1_macro","validation_f1"]){const v=parseFloat(x[k]);append(line,element("td","",Number.isFinite(v)?(100*v).toFixed(2)+"%":"—"));}append(tbody,line);});append(table,tbody);append(wrap,table);append(parent,wrap);
 }catch{$("system").textContent="Local server unavailable";}
}
async function encodeFile(file){if(file.size>5*1024*1024)throw Error("Choose a CV smaller than 5 MB.");return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve({name:file.name,data:String(r.result).split(",")[1]});r.onerror=()=>reject(Error("Unable to read file."));r.readAsDataURL(file);});}
$("profile-form").addEventListener("submit",async e=>{
 e.preventDefault();const err=$("form-error");err.hidden=true;err.className="error";$("submit").disabled=true;$("busy").hidden=false;
 try{
  const countries=$("worldwide").checked?["Worldwide"]:[...document.querySelectorAll('input[name="country"]:checked')].map(x=>x.value);
  if(!countries.length)throw Error("Choose at least one country.");
  const file=$("file").files[0],profile=$("profile").value.trim();if(!file&&!profile)throw Error("Upload a CV or enter a profile.");
  const payload={profile,upload:file?await encodeFile(file):null,field:$("field").value,countries,entry_level:$("entry").checked,include_remote:$("remote").checked,include_uncertain:$("uncertain").checked,refresh:$("refresh").checked,top_k:Number($("topk").value),max_posted_age_days:$("age").value==="any"?null:Number($("age").value),include_unknown_age:$("unknown-age").checked,keywords:$("keywords").value};
  const response=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json","X-HireMatch-Local":"1"},body:JSON.stringify(payload)});
  const result=await response.json();if(!response.ok)throw Error(result.error||"Analysis failed.");
  render(result);loadStatus();
 }catch(e){err.textContent=e.message||"Analysis failed.";err.hidden=false;}finally{$("submit").disabled=false;$("busy").hidden=true;}
});
$("download").addEventListener("click",()=>{if(!lastReport)return;const {application_context,...exportable}=lastReport;const blob=new Blob([JSON.stringify(exportable,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob);const a=element("a");a.href=url;a.download="hirematch_career_report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
loadStatus();

const draftKeys=["first_name","last_name","full_name","email","phone","cover_letter","linkedin","portfolio","city","country","degree","university","major","graduation_year","current_title","employer","years_experience","skills","profile_summary","experience","motivation"];
let activeDraft=null,browserInfo=null,poller=null,approved=false,editing=false,actionBusy=false;
let renderedScan="",questionControls={};
const dialog=$("application-dialog");
async function applicationPost(operation,body){
 const r=await fetch("/api/application/"+operation,{method:"POST",headers:{"Content-Type":"application/json","X-HireMatch-Local":"1"},body:JSON.stringify(body)});
 const data=await r.json();if(!r.ok)throw Error(data.error||"Application action failed.");return data;
}
function draftError(error){const box=$("draft-error");box.textContent=error.message||String(error);box.hidden=false;}
function draftIdentity(){return {context:activeDraft.context,job_id:activeDraft.job.job_id};}
function setEditing(value){editing=value;draftKeys.forEach(k=>$("draft-"+k).readOnly=!value);$("draft-edit").textContent=value?"Save edits":"Edit draft";if(value)$("draft-first_name").focus();}
function showDraft(data,context){
 activeDraft={context:data.context||context,job:data.job};approved=false;browserInfo=null;actionBusy=false;
 renderedScan="";questionControls={};clear($("form-questions"));$("form-questions").hidden=true;$("draft-scan").disabled=true;
 draftKeys.forEach(k=>$("draft-"+k).value=data.fields[k]||"");
 $("draft-title").textContent=data.job.title;
 $("draft-company").textContent=[data.job.company,data.job.location,data.job.fit_label].filter(Boolean).join(" · ");
 $("draft-notice").textContent=data.job.job_id==="demo-application"?"Demo only. Fictional details will be filled into a local test page. No employer is contacted.":"Verify that this posting is still open and that you meet the requirements. Review and edit personal information. The agent does not submit applications."+(data.job.fit_label==="No Fit"?" The matching model labeled this role No Fit.":"")+(typeof data.job.posted_age_days==="number"&&data.job.posted_age_days>30?" This listing is over 30 days old.":"");
 $("draft-file").value="";$("draft-attach").checked=false;$("draft-error").hidden=true;$("browser-action").hidden=true;$("draft-apply").hidden=false;$("draft-apply").disabled=false;$("draft-no").textContent="Don't apply";$("draft-edit").disabled=false;$("fill-result").replaceChildren();$("draft-fill").disabled=true;$("close-draft").disabled=false;
 if(data.job.job_id!=="demo-application"){
   const count=(data.autofilled_fields||[]).length;
   $("draft-notice").textContent=(count?count+" contact fields prefilled from your CV. Review and edit any mistakes. ":"No confident contact details detected. Use Edit draft to enter them. ")+$("draft-notice").textContent;
 }
 dialog.showModal();setEditing(false);
}
async function prepareApplication(job){
 if(!lastReport||!lastReport.application_context)return;
 try{
  const data=await applicationPost("draft",{context:lastReport.application_context,job_id:job.job_id});
  showDraft(data,lastReport.application_context);
 }catch(e){$("form-error").textContent=e.message;$("form-error").className="error";$("form-error").hidden=false;}
}
$("demo-application").addEventListener("click",async()=>{
 try{showDraft(await applicationPost("demo",{}));}
 catch(e){$("form-error").textContent=e.message;$("form-error").className="error";$("form-error").hidden=false;}
});
$("draft-edit").addEventListener("click",()=>setEditing(!editing));
async function pollBrowser(){
 try{
 const r=await fetch("/api/application/status"),s=await r.json();if(!r.ok)return;
 browserInfo=s;$("browser-status").textContent=s.state+(s.message?" — "+s.message:"");
 $("browser-origin").textContent=s.origin?"Current destination: "+s.origin:"No confirmed application destination yet.";
 const ready=approved&&["ready","error"].includes(s.state)&&s.page_supported&&s.page_revision;
 $("draft-scan").disabled=!ready;
 if(ready&&s.scan_revision&&s.scan_revision===s.page_revision&&renderedScan!==s.scan_revision){
   renderQuestions(s.questions||[]);renderedScan=s.scan_revision;
 }
 const currentScan=ready&&s.scan_revision&&s.scan_revision===s.page_revision&&renderedScan===s.scan_revision;
 $("draft-fill").disabled=!currentScan;
 if(!currentScan&&s.state!=="scanning"&&s.state!=="filling"){$("form-questions").hidden=true;}
 const busy=["opening","scanning","filling","closing"].includes(s.state);$("draft-no").disabled=busy;$("close-draft").disabled=busy;
 const p=$("fill-result");clear(p);
 if(s.filled?.length)append(p,element("p","","Filled: "+s.filled.join(", ")));
 if(s.skipped&&Object.keys(s.skipped).length)Object.entries(s.skipped).forEach(([k,v])=>append(p,element("p","muted",k+": "+v)));
 if(s.audit?.length)append(p,element("p","meta",s.audit.join(" → ")));
 }catch{$("browser-status").textContent="Cannot read local browser status.";}
}
$("draft-apply").addEventListener("click",async()=>{
 if(!activeDraft||actionBusy)return;
 actionBusy=true;$("draft-apply").disabled=true;$("draft-error").hidden=true;
 try{
  setEditing(false);
  await applicationPost("open",draftIdentity());
  approved=true;$("draft-apply").hidden=true;$("draft-no").textContent="Close assistance";$("browser-action").hidden=false;
  await pollBrowser();poller=setInterval(pollBrowser,1200);
 }catch(e){draftError(e);$("draft-apply").disabled=false;}
 finally{actionBusy=false;}
});

function renderQuestions(questions){
 const panel=$("form-questions");clear(panel);questionControls={};
 append(panel,element("h3","","Actual form questions"),element("p","muted",questions.length+" visible labeled fields detected. Edit proposed answers, uncheck any you do not want filled. Unsupported questions stay manual."));
 if(!questions.length)append(panel,notice("No recognizable application questions are visible. Open the application form in the browser and scan again."));
 for(const q of questions){
   const row=element("div","question-row");
   append(row,element("strong","",q.label+(q.required?" *":"")),element("p","meta",q.reason));
   if(!q.supported){append(panel,row);continue;}
   if(q.type==="file"){append(row,element("p","meta","Use the optional CV attachment checkbox above."));append(panel,row);continue;}
   const control=q.type==="select"?element("select"):q.type==="textarea"?element("textarea"):element("input");
   if(q.type==="select"){
      const blank=element("option","","Choose an answer");blank.value="";append(control,blank);
      for(const opt of q.options){const o=element("option","",opt);o.value=opt;append(control,o);}
   }else if(q.type==="textarea"){control.rows=3;control.maxLength=8000;}
   else{control.type="text";control.maxLength=8000;}
   control.setAttribute("aria-label",q.label);control.value=q.answer||"";
   const choose=element("input");choose.type="checkbox";choose.checked=Boolean(control.value);
   const label=element("label","approve-question");append(label,choose,element("span","","Include this answer"));
   control.addEventListener("input",()=>{choose.checked=Boolean(control.value.trim());});
   control.addEventListener("change",()=>{choose.checked=Boolean(control.value.trim());});
   append(row,control,label);append(panel,row);questionControls[q.id]={control,choose};
 }
 panel.hidden=false;
}
$("draft-scan").addEventListener("click",async()=>{
 if(!activeDraft||!approved||!browserInfo?.page_revision||actionBusy)return;
 actionBusy=true;$("draft-scan").disabled=true;$("draft-fill").disabled=true;$("draft-error").hidden=true;
 try{
   const fields=Object.fromEntries(draftKeys.map(k=>[k,$("draft-"+k).value]));
   renderedScan="";questionControls={};$("form-questions").hidden=true;
   await applicationPost("scan",{...draftIdentity(),fields,page_revision:browserInfo.page_revision});
   await pollBrowser();
 }catch(e){draftError(e);}
 finally{actionBusy=false;}
});
$("draft-fill").addEventListener("click",async()=>{
 if(!activeDraft||!approved||!browserInfo?.scan_revision||browserInfo.scan_revision!==renderedScan||actionBusy)return;
 const current={...browserInfo};
 const answers=Object.fromEntries(Object.entries(questionControls).filter(([,x])=>x.choose.checked&&x.control.value.trim()).map(([key,x])=>[key,x.control.value]));
 if(!confirm("Fill "+Object.keys(answers).length+" approved answers on "+current.origin+"? The site may receive this data before submission. Nothing will be automatically submitted."))return;
 actionBusy=true;$("draft-fill").disabled=true;$("draft-error").hidden=true;
 try{
  let attachment=null;
  if($("draft-attach").checked){
   const file=$("draft-file").files[0]||$("file").files[0];
   if(!file)throw Error("Select a CV file or uncheck Attach CV.");
   if(!current.questions.some(q=>q.supported&&q.type==="file"))throw Error("No supported empty CV attachment field was detected. Attach manually or rescan.");
   attachment=await encodeFile(file);
  }
  await applicationPost("fill_scanned",{...draftIdentity(),answers,attachment,page_revision:current.scan_revision});
  await pollBrowser();
 }catch(e){draftError(e);}
 finally{actionBusy=false;}
});
async function closeDraft(){
 if(!activeDraft||actionBusy)return;
 if(approved&&!confirm("Close the application assistance browser? Any data already entered may have been received by the site. Unsaved form entries may be lost."))return;
 actionBusy=true;
 try{
  await applicationPost("decline",draftIdentity());
  if(poller)clearInterval(poller);poller=null;approved=false;activeDraft=null;browserInfo=null;
  draftKeys.forEach(k=>$("draft-"+k).value="");$("draft-file").value="";$("draft-attach").checked=false;dialog.close();
 }catch(e){draftError(e);}
 finally{actionBusy=false;}
}
$("draft-no").addEventListener("click",closeDraft);$("close-draft").addEventListener("click",closeDraft);
dialog.addEventListener("cancel",e=>{e.preventDefault();closeDraft();});
