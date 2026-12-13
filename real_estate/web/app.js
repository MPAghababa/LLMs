"use strict";
const get = id => document.getElementById(id);
const write = (id,v) => {get(id).textContent=v;};
const num = n => n.toLocaleString("en-US");
const money = n => "$"+num(n);
const records = new Map(data.sales.map(s=>[s.id,s]));
const gradesText={Ex:"Excellent",Gd:"Good",TA:"Typical",Fa:"Fair"};
const defaultBrief={budget:200000,area:2000,beds:3,kitchen:"Ex",normal:false};
let undo=null;
const element=(tag,text,cls="")=>{
  const e=document.createElement(tag);
  e.textContent=text;
  e.className=cls;
  return e;
};
function summary(s) {
  return "#"+s.id+" · "+money(s.price)+" · "+num(s.area)+" sq ft · "+s.beds+
    " beds · "+gradesText[s.kitchen]+" kitchen · "+s.condition+" · "+s.year;
}
function chart(pool, q, emphasis) {
  const svg=get("plot");
  svg.replaceChildren();
  const capP=Math.ceil(Math.max(q.budget*1.08,50000,...pool.map(s=>s.price*1.04))/50000)*50000;
  const capA=Math.ceil(Math.max(q.area*1.08,1000,...pool.map(s=>s.area*1.04))/500)*500;
  const x=v=>65+v/capP*417, y=v=>285-v/capA*260;
  function draw(tag,attrs,text) {
    const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [name,value] of Object.entries(attrs))node.setAttribute(name,String(value));
    if(text!==undefined)node.textContent=text;
    svg.append(node);
    return node;
  }
  draw("rect",{x:65,y:25,width:x(q.budget)-65,height:y(q.area)-25,fill:"#d8eee9"});
  for(let i=0;i<=4;i++){
    const p=i*capP/4,a=i*capA/4;
    draw("path",{d:"M65 "+y(a)+"H482 M"+x(p)+" 25V285",stroke:"#d2dfed",fill:"none"});
    draw("text",{x:55,y:y(a)+5,"text-anchor":"end",fill:"#405d80"},num(a));
    draw("text",{x:x(p),y:310,"text-anchor":"middle",fill:"#405d80"},"$"+(p/1000)+"k");
  }
  draw("text",{x:280,y:338,"text-anchor":"middle",fill:"#123e82"},"Historical sale price");
  draw("path",{d:"M65 "+y(q.area)+"H482 M"+x(q.budget)+" 25V285",stroke:"#087165",
    "stroke-width":1.7,"stroke-dasharray":"5 4",fill:"none"});
  const ring=draw("circle",{r:10,stroke:"#102f60",fill:"none","pointer-events":"none","stroke-width":2,visibility:"hidden"});
  function focus(s) {
    if(!s){write("readout","No records satisfy the fixed requirements.");return;}
    ring.setAttribute("cx",x(s.price));ring.setAttribute("cy",y(s.area));
    ring.setAttribute("visibility","visible");
    write("readout",summary(s));
  }
  for(const s of [...pool].sort((a,b)=>Number(emphasis.has(a.id))-Number(emphasis.has(b.id)))){
    const highlight=emphasis.has(s.id);
    const dot=draw("circle",{cx:x(s.price),cy:y(s.area),r:highlight?5:3,
      fill:highlight?"#b43817":"#2053a7",opacity:highlight?1:.49,"data-id":s.id});
    dot.onpointerenter=dot.onclick=()=>focus(s);
  }
  svg.append(ring);
  write("legend","Green marks the target range. Rust marks "+(emphasis.size && pool.some(s=>s.area>=q.area && s.price<=q.budget) ?
    "exact matches." : "records reached by the changes shown.")+" Select a dot to inspect a sale.");
  return focus;
}

function setBrief(q,previous=null){
  for(const id of ["budget","area","beds","kitchen"])get(id).value=String(q[id]);
  get("normal").checked=q.normal;
  undo=previous;
  render();
}
function render(){
  const invalid=["budget","area"].some(id=>!get(id).validity.valid);
  get("content").hidden=invalid;
  write("notice",invalid?"Use whole numbers from $0 to $1,000,000 and 0 to 10,000 sq ft.":"");
  get("undo").hidden=!undo;
  if(invalid)return;
  const q={budget:Number(get("budget").value),area:Number(get("area").value),
    beds:Number(get("beds").value),kitchen:get("kitchen").value,normal:get("normal").checked};
  const {pool,matches,alternatives}=search(data.sales,q);
  const list=get("list");
  list.replaceChildren();list.scrollTop=0;
  get("more").hidden=true;
  const ids=matches.length?matches.map(s=>s.id):alternatives.flatMap(o=>o.ids);
  const focus=chart(pool,q,new Set(ids));
  focus(records.get(ids[0]));
  write("funnel",num(pool.length)+" of "+num(data.sales.length)+" pass the fixed filters");
  if(matches.length){
    write("heading",num(matches.length)+(matches.length===1?" exact match":" exact matches"));
    const normal=matches.filter(s=>s.condition==="Normal").length;
    const partial=matches.filter(s=>s.condition==="Partial").length;
    const message=q.normal?"Every record shown meets all five criteria.":
      partial===matches.length?"Every match is coded Partial. Switch on “Only sales coded Normal” to test the same search.":
      num(normal)+" of these sales carry the code Normal. Select any record to locate it on the plot.";
    write("why",message);
    let count=0,active=null;
    function page(){
      for(const s of matches.slice(count,count+12)){
        const button=element("button","","record");
        const top=element("span","","line");
        top.append(element("strong",money(s.price)+" · "+num(s.area)+" sq ft"),
          element("span",s.condition,"badge"+(s.condition==="Normal"?" ok":"")));
        button.append(top,element("small","#"+s.id+" · "+s.year+" · "+s.beds+" beds · "+gradesText[s.kitchen]+" kitchen"));
        button.onclick=()=>{
          if(active)active.removeAttribute("aria-current");
          button.setAttribute("aria-current","true"); active=button;focus(s);
        };
        list.append(button);
        if(!active)button.onclick();
        count++;
      }
      get("more").hidden=count>=matches.length;
    }
    get("more").onclick=page;
    page();
  }else{
    write("heading","No exact match.");
    write("why",pool.length?"These are the smallest trade-offs. Keep the bedroom, kitchen and sale filters fixed. Choose a change to rerun the search.":
      "No sale passes the fixed filters. Increasing the budget or giving up space cannot help. Review the bedroom, kitchen or sale filter.");
    for(const edit of alternatives){
      const line=element("div","","edit");
      const words=[];
      if(edit.dollars) words.push("Add "+money(edit.dollars));
      if(edit.sqft) words.push("Give up "+num(edit.sqft)+" sq ft");
      const adjusted={...q,budget:q.budget+edit.dollars,area:q.area-edit.sqft};
      const button=element("button","Try "+money(adjusted.budget)+" / "+num(adjusted.area)+" sq ft","action");
      button.onfocus=line.onpointerenter=()=>focus(records.get(edit.ids[0]));
      button.onclick=()=>setBrief(adjusted,q);
      line.append(element("b",words.join(" + ")),element("small",edit.ids.map(i=>"#"+i).join(", ")+
        " · "+(edit.dollars===0?"Keep the budget":edit.sqft===0?"Keep the area":"Adjust both limits")),button);
      list.append(line);
    }
  }
}
function view(inspect){
  get("searchView").hidden=inspect;get("evidence").hidden=!inspect;
  get("find").setAttribute("aria-pressed",String(!inspect));
  get("inspect").setAttribute("aria-pressed",String(inspect));
  window.scrollTo(0,0);
}
function replay(saved){
  const mark=element("mark",", "+saved.suffix);
  get("prompt").append(saved.query,mark);
  get("rewrite").onclick=()=>{mark.hidden=!mark.hidden;write("rewrite",mark.hidden?"Show added terms":"Hide added terms");};
  for(const id of saved.ids){
    const s=records.get(id),row=element("tr","");
    // Living area, grade and ID are read from the same source as the search.
    for(const text of ["#"+s.id,s.built,num(s.area),s.kitchen+" · "+gradesText[s.kitchen]])row.append(element("td",text));
    get("sample").append(row);
  }
  const count=saved.ids.filter(id=>["Gd","Ex"].includes(records.get(id).kitchen)).length;
  write("finding","If “high-quality” means Good or Excellent, "+count+" of the "+saved.ids.length+
    " returned records qualify. In the original "+saved.sample+" records, "+saved.good+
    " meet that kitchen criterion. This comparison evaluates the kitchen alone.");
}
for(let i=0;i<=8;i++) get("beds").append(new Option(i===0?"Any":i+"+",String(i)));
for(const id of ["budget","area","beds","kitchen","normal"])get(id).oninput=()=>{undo=null;render();};
get("undo").onclick=()=>{if(undo)setBrief(undo);};
get("reset").onclick=()=>setBrief(defaultBrief);
get("trade").onclick=()=>setBrief({...defaultBrief,beds:4,area:2500,normal:true});
get("inspect").onclick=()=>view(true);
get("find").onclick=get("back").onclick=()=>view(false);
replay(data.replay);
setBrief(defaultBrief);
