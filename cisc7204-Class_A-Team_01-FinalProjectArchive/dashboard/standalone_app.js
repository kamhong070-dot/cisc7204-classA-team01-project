"use strict";
const DATA = JSON.parse(document.getElementById("dashboard-data").textContent);
const $ = id => document.getElementById(id);
const C = {pre:"#287b89", post:"#bf9341", fb:"#7a9d76", retail:"#8670a5"};
const fmt = (v, digits=2) => Number(v).toLocaleString("en-US", {minimumFractionDigits:digits,maximumFractionDigits:digits});
const sum = (rows, key) => rows.reduce((n,r) => n+Number(r[key]),0);
const mean = (rows,key) => rows.length ? sum(rows,key)/rows.length : NaN;
const year = row => Number(row.year_month.slice(0,4));
const sectors = [
  ["Gaming","gaming_gva_share_of_gdp_pct","gaming_employment"],
  ["Food & beverage","fb_gva_share_of_gdp_pct","restaurant_employment"],
  ["Wholesale & retail","wholesale_retail_gva_share_of_gdp_pct","retail_employment"]
];

function selection(){
  const start=$("start").value, end=$("end").value, period=$("period").value;
  const limits={pre:[2018,2019],context:[2020,2022],post:[2023,2024]};
  const monthly=DATA.rq1.filter(r=>r.year_month>=start&&r.year_month<=end&&
    (period==="all"||(year(r)>=limits[period][0]&&year(r)<=limits[period][1])));
  const counts={}; monthly.forEach(r=>{counts[year(r)]=(counts[year(r)]||0)+1});
  const complete=Object.keys(counts).filter(y=>counts[y]===12).map(Number);
  const annual=DATA.rq2.filter(r=>complete.includes(Number(r.year)));
  const gva=DATA.gva.filter(r=>complete.includes(Number(r.year)));
  return {monthly,annual,gva};
}
function render(id,traces,extra={}){
  const layout={paper_bgcolor:"#fff",plot_bgcolor:"#fff",font:{family:"Arial, sans-serif",color:"#17363a",size:12},
    margin:{l:60,r:30,t:67,b:62},title:{font:{size:17},x:0.02},hovermode:"closest",
    legend:{orientation:"h",y:1.13},xaxis:{showgrid:false,linecolor:"#d6dfdb"},
    yaxis:{gridcolor:"#e8eeeb",zerolinecolor:"#d6dfdb"},...extra};
  if(!traces.some(t=>t.x?.length||t.y?.length))layout.annotations=[{text:"No observations match this selection",xref:"paper",yref:"paper",x:.5,y:.5,showarrow:false,font:{size:14,color:"#6a807a"}}];
  Plotly.react(id,traces,layout,{responsive:true,displaylogo:false});
}
function stats(rows){
  const n=rows.length,x=rows.map(r=>Number(r.visitor_arrivals)/1e6),y=rows.map(r=>Number(r.gaming_revenue)/1e3);
  if(n<6||new Set(x).size<3||new Set(y).size<3)return null;
  const mx=x.reduce((a,b)=>a+b,0)/n,my=y.reduce((a,b)=>a+b,0)/n;
  let sxx=0,syy=0,sxy=0;
  x.forEach((v,i)=>{sxx+=(v-mx)**2;syy+=(y[i]-my)**2;sxy+=(v-mx)*(y[i]-my)});
  if(!sxx||!syy)return null;
  const slope=sxy/sxx,intercept=my-slope*mx;
  return {r:sxy/Math.sqrt(sxx*syy),slope,intercept,min:Math.min(...x),max:Math.max(...x)};
}
function scatter(rows){
  const traces=[],notes=[];
  for(const [label,lo,hi,color] of [["Pre-pandemic",2018,2019,C.pre],["Post-pandemic",2023,2024,C.post]]){
    const group=rows.filter(r=>year(r)>=lo&&year(r)<=hi);
    if(!group.length)continue;
    traces.push({type:"scatter",mode:"markers",name:`${label} (n=${group.length})`,
      x:group.map(r=>r.visitor_arrivals/1e6),y:group.map(r=>r.gaming_revenue/1e3),
      customdata:group.map(r=>[r.year_month,r.visitor_arrivals,r.gaming_revenue]),
      marker:{color,size:9,opacity:.78},
      hovertemplate:"Month %{customdata[0]}<br>Arrivals %{customdata[1]:,.0f} visits<br>GGR %{customdata[2]:,.0f} million MOP<extra>%{fullData.name}</extra>"});
    const fit=stats(group);
    if(fit){traces.push({type:"scatter",mode:"lines",name:`${label} fit · r=${fit.r.toFixed(3)}`,
      x:[fit.min,fit.max],y:[fit.slope*fit.min+fit.intercept,fit.slope*fit.max+fit.intercept],
      line:{color,width:3},hoverinfo:"skip"});}
    else notes.push(`${label}: ${group.length} months; at least 6 with varying values are needed for a fitted line and r.`);
  }
  if(!traces.length)notes.push("No pre- or post-pandemic months are selected.");
  render("scatter",traces,{title:{text:"Figure 1 · Monthly arrivals and GGR by period"},
    xaxis:{title:"Visitor arrivals (million visits)"},yaxis:{title:"Monthly GGR (billion MOP)"}});
  $("scatter-note").textContent=notes.length?notes.join(" "):"Fitted lines and Pearson r use only selected months. Association does not establish causation.";
  $("scatter-note").classList.toggle("warning",notes.length>0);
}
function rq1Comparison(rows){
  const pre=rows.filter(r=>year(r)<=2019),post=rows.filter(r=>year(r)>=2023);
  const a=mean(pre,"gaming_revenue"),b=mean(post,"gaming_revenue");
  const pct=Number.isFinite(a)&&Number.isFinite(b)?`${fmt((b/a-1)*100,1)}%`:"unavailable; both periods need selected months";
  $("rq1-table").innerHTML=`<table><thead><tr><th>Period</th><th>Months</th><th>Mean GGR · million MOP/month</th></tr></thead><tbody>
    <tr><td>2018–2019</td><td>${pre.length}</td><td>${Number.isFinite(a)?fmt(a):"—"}</td></tr>
    <tr><td>2023–2024</td><td>${post.length}</td><td>${Number.isFinite(b)?fmt(b):"—"}</td></tr></tbody></table>
    <p><strong>Selected-period mean change: ${pct}</strong></p>`;
  const test=DATA.coefficients.find(r=>r.model==="interaction"&&r.term==="lv:post");
  $("rq1-test").textContent=`Formal elasticity-change test from the fixed 48-month model: Δ ${fmt(test.estimate,3)}, p=${fmt(test.p,4)}, 95% CI [${fmt(test.low,3)}, ${fmt(test.high,3)}]. This is not refitted by the filter.`;
  const summary=DATA.rq1_model_summary;
  $("rq1-interpretation").textContent=`Full-sample model: pre-period elasticity ${fmt(summary.pre_elasticity,3)}, post-period elasticity ${fmt(summary.post_elasticity,3)}. A 10% rise in arrivals corresponds to ${fmt(100*(1.1**summary.pre_elasticity-1),2)}% and ${fmt(100*(1.1**summary.post_elasticity-1),2)}% more GGR respectively. At the same 3 million monthly arrivals, fitted post-period GGR is ${fmt(Math.abs(summary.at_3m_pct),2)}% lower. These are associations, not causal effects or tourist spending estimates.`;
  if(pre.length!==24||post.length!==24){
    $("rq1-interpretation").textContent+=" The selected-period means above use partial samples; month composition may differ, so compare them cautiously.";
  }
  const names=[],values=[],colors=[];
  [["2018–2019",a,C.pre],["2023–2024",b,C.post]].forEach(([n,v,c])=>{if(Number.isFinite(v)){names.push(n);values.push(v/1000);colors.push(c)}});
  render("mean-ggr",[{type:"bar",x:names,y:values,marker:{color:colors},
    hovertemplate:"%{x}<br>Mean GGR %{y:.2f} billion MOP/month<extra></extra>"}],
    {title:{text:"Pre/post mean monthly GGR"},yaxis:{title:"Billion MOP/month"}});
}
function monthlyIndex(rows){
  const base=DATA.rq1.filter(r=>year(r)===2019);
  const traces=[["visitor_arrivals","Visitor arrivals",C.pre,"visits"],["gaming_revenue","GGR",C.post,"million MOP"]]
    .map(([key,label,color,unit])=>({type:"scatter",mode:"lines+markers",name:label,
      x:rows.map(r=>r.year_month),y:rows.map(r=>100*r[key]/mean(base,key)),
      customdata:rows.map(r=>[r.year_month,r[key]]),line:{color,width:2.5},marker:{size:5},
      hovertemplate:`Month %{customdata[0]}<br>Index %{y:.1f}<br>Original %{customdata[1]:,.0f} ${unit}<extra>%{fullData.name}</extra>`}));
  render("monthly-index",traces,{title:{text:"Monthly arrivals and GGR · 2019 average month = 100"},
    xaxis:{title:"Month",type:"category",nticks:10},yaxis:{title:"Index"}});
}
function annualIndex(annual){
  const source=DATA.rq2.map(r=>({...r,visitor_arrivals:sum(DATA.rq1.filter(m=>year(m)===Number(r.year)),"visitor_arrivals"),
    gaming_revenue:sum(DATA.rq1.filter(m=>year(m)===Number(r.year)),"gaming_revenue")}));
  const base=source.find(r=>Number(r.year)===2019),selected=source.filter(r=>annual.some(a=>Number(a.year)===Number(r.year)));
  const specs=[["visitor_arrivals","Arrivals · annual sum",C.pre,"visits"],["gaming_revenue","GGR · annual sum",C.post,"million MOP"],
    ["restaurant_income","F&B turnover · annual",C.fb,"thousand MOP"],["retail_income","Retail turnover · annual",C.retail,"thousand MOP"]];
  const traces=specs.map(([key,label,color,unit])=>({type:"scatter",mode:"lines+markers",name:label,
    x:selected.map(r=>r.year),y:selected.map(r=>100*r[key]/base[key]),customdata:selected.map(r=>r[key]),
    line:{color,width:3},hovertemplate:`Year %{x}<br>Index %{y:.1f}<br>Original %{customdata:,.0f} ${unit}<extra>%{fullData.name}</extra>`}));
  render("annual-index",traces,{title:{text:"Tourism and sector turnover · 2019 = 100"},xaxis:{title:"Year",dtick:1},yaxis:{title:"Index"}});
}
function shareChart(annual,gva){
  const row=annual.at(-1),v=gva.at(-1),labels=sectors.map(s=>s[0]);
  const traces=row&&v?[
    {type:"bar",orientation:"h",name:"Value added / GDP",y:labels,x:sectors.map(s=>v[s[1]]),marker:{color:C.pre},hovertemplate:"%{y}: %{x:.2f}% of GDP<extra></extra>"},
    {type:"bar",orientation:"h",name:"Employment / total",y:labels,x:sectors.map(s=>100*row[s[2]]/row.total_employment),marker:{color:C.post},hovertemplate:"%{y}: %{x:.2f}% of employed persons<extra></extra>"}
  ]:[];
  render("share-chart",traces,{title:{text:`Figure 2 · Direct GDP and employment shares${row?` (${row.year})`:""}`},
    margin:{l:130,r:15,t:67,b:62},barmode:"group",xaxis:{title:"Share (%)"},yaxis:{autorange:"reversed"}});
  $("share-note").textContent=row?`Bars show ${row.year}, the latest complete year in this selection.`:"No complete annual sector observations match this selection.";
}
function shareTable(annual,gva){
  const gvaByYear=new Map(DATA.gva.map(r=>[Number(r.year),r]));
  const annualByYear=new Map(DATA.rq2.map(r=>[Number(r.year),r]));
  let body="";
  annual.forEach(row=>{
    const y=Number(row.year),v=gvaByYear.get(y),prior=gvaByYear.get(y-1),priorEmp=annualByYear.get(y-1);
    sectors.forEach(([label,gkey,ekey])=>{
      const g=v[gkey],e=100*row[ekey]/row.total_employment;
      const gd=prior?`${fmt(g-prior[gkey],2)} pp`:"—";
      const ed=priorEmp?`${fmt(e-100*priorEmp[ekey]/priorEmp.total_employment,2)} pp`:"—";
      body+=`<tr><td>${y}</td><td>${label}</td><td>${fmt(g)}%</td><td>${gd}</td><td>${fmt(e)}%</td><td>${ed}</td></tr>`;
    });
  });
  $("share-table").innerHTML=`<table><thead><tr><th>Year</th><th>Sector</th><th>GDP share</th><th>GDP YoY</th><th>Employment share</th><th>Employment YoY</th></tr></thead><tbody>${body||'<tr><td colspan="6">No complete years selected.</td></tr>'}</tbody></table>`;
}
function recovery(annual,gva){
  const baseA=DATA.rq2.find(r=>Number(r.year)===2019),baseG=DATA.gva.find(r=>Number(r.year)===2019);
  const visits=y=>sum(DATA.rq1.filter(r=>year(r)===Number(y)),"visitor_arrivals");
  const baseVisits=visits(2019),keys=annual.map(r=>r.year);
  const traces=[
    ["Visitor arrivals",keys.map(y=>100*visits(y)/baseVisits),C.pre],
    ["Gaming value added",gva.map(r=>100*r.gva_gaming_mop_mn/baseG.gva_gaming_mop_mn),C.post],
    ["Gaming employment",annual.map(r=>100*r.gaming_employment/baseA.gaming_employment),C.retail]
  ].map(([name,values,color])=>({type:"scatter",mode:"lines+markers",name,x:keys,y:values,line:{color,width:3},hovertemplate:"Year %{x}<br>2019 index %{y:.1f}<extra>%{fullData.name}</extra>"}));
  render("recovery",traces,{title:{text:"Figure 3 · Shock and recovery · 2019 = 100"},xaxis:{title:"Year",dtick:1},yaxis:{title:"Index"}});
}
function rq2Sensitivity(){
  const labels=["Gaming","Food & beverage","Wholesale & retail"];
  let body="";
  for(const sector of labels){
    const g=DATA.rq2_sensitivity.find(r=>r.sector===sector&&r.outcome==="Value added");
    const e=DATA.rq2_sensitivity.find(r=>r.sector===sector&&r.outcome==="Employment");
    body+=`<tr><td>${sector}</td><td>${fmt(g.elasticity,3)}</td><td>[${fmt(g.low,3)}, ${fmt(g.high,3)}]</td><td>${fmt(e.elasticity,3)}</td><td>[${fmt(e.low,3)}, ${fmt(e.high,3)}]</td></tr>`;
  }
  $("rq2-sensitivity").innerHTML=`<table><thead><tr><th>Industry</th><th>Value-added elasticity</th><th>95% interval</th><th>Employment elasticity</th><th>95% interval</th></tr></thead><tbody>${body}</tbody></table>`;
}
function model(){
  const basic=DATA.coefficients.find(r=>r.model==="interaction"&&r.term==="lv:post");
  const trend=DATA.coefficients.find(r=>r.model==="period_trends"&&r.term==="lv:post");
  const metrics=DATA.metrics.filter(r=>r.split==="2023->2024");
  const visitor=metrics.find(r=>r.model==="visitors"),baseline=metrics.find(r=>r.model==="last_training_value");
  $("model-evidence").innerHTML=`<p>Full 48-month interaction model: post-period elasticity change <strong>+${fmt(basic.estimate,3)}</strong> (95% CI ${fmt(basic.low,3)} to ${fmt(basic.high,3)}, p=${fmt(basic.p,4)}). With separate period trends: <strong>+${fmt(trend.estimate,3)}</strong> (95% CI ${fmt(trend.low,3)} to ${fmt(trend.high,3)}, p=${fmt(trend.p,3)}). The apparent increase is sensitive to trend treatment.</p>
  <p>Team PPT slide 10 reports a within-period log-difference elasticity change of <strong>−0.062</strong> (p=0.723). This is a different specification; a nonsignificant difference does not prove the two periods are identical.</p>
  <p>For 2023 training → 2024 testing, visitor-only regression error is MAE <strong>${fmt(visitor.MAE)}</strong> and RMSE <strong>${fmt(visitor.RMSE)}</strong> million MOP; the fixed last-training-month baseline is MAE <strong>${fmt(baseline.MAE)}</strong> and RMSE <strong>${fmt(baseline.RMSE)}</strong> million MOP. Inputs include observed same-month arrivals, so this is conditional prediction, not an advance forecast.</p>
  <p>These aggregate data do not identify a tourist/local gaming split. Spending per visitor × arrivals cannot recover tourist gaming spending.</p>`;
}
function download(rows){
  const cols=["year_month","visitor_arrivals","hotel_occupancy","gaming_revenue"];
  const csv=[cols.join(","),...rows.map(r=>cols.map(k=>r[k]).join(","))].join("\r\n");
  const url=URL.createObjectURL(new Blob(["\ufeff",csv],{type:"text/csv;charset=utf-8"}));
  const link=document.createElement("a");link.href=url;link.download="filtered_RQ1.csv";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function update(){
  const {monthly,annual,gva}=selection();
  $("scope").textContent=`Selected: ${monthly.length} matched months; ${annual.length} complete calendar ${annual.length===1?"year":"years"}. Annual figures include only years with all 12 months selected.`;
  const view=document.querySelector(".tab.active")?.dataset.view || "overview";
  if(view==="overview"){monthlyIndex(monthly);annualIndex(annual)}
  if(view==="rq1"){scatter(monthly);rq1Comparison(monthly)}
  if(view==="rq2"){shareChart(annual,gva);shareTable(annual,gva);recovery(annual,gva)}
}
function activate(view){
  for(const button of document.querySelectorAll(".tab")){
    const active=button.dataset.view===view;
    button.classList.toggle("active",active);
    button.setAttribute("aria-selected",String(active));
    $(button.dataset.view).hidden=!active;
  }
  $("controls").hidden=view==="model";
  $("scope").hidden=view==="model";
  if(location.hash!==`#${view}`)history.replaceState(null,"",`#${view}`);
  requestAnimationFrame(update);
  window.scrollTo({top:0,behavior:"auto"});
}
model();
rq2Sensitivity();
const startView=["overview","rq1","rq2","model"].includes(location.hash.slice(1))?location.hash.slice(1):"overview";
activate(startView);
document.querySelectorAll(".tab").forEach(button=>button.addEventListener("click",()=>activate(button.dataset.view)));
["start","end","period"].forEach(id=>$(id).addEventListener("change",update));
$("download").addEventListener("click",()=>download(selection().monthly));
document.querySelectorAll(".figure-card img").forEach(img=>{
  img.tabIndex=0;
  const open=()=>{$("expanded-figure").src=img.src;$("expanded-figure").alt=img.alt;$("figure-dialog").showModal()};
  img.addEventListener("click",open);
  img.addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();open()}});
});
$("close-figure").addEventListener("click",()=>$("figure-dialog").close());
