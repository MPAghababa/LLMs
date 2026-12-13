"use strict";
const grid = Array.from({length:81}, (_,i) => i+70);
const quote = (rate,pct) => Math.floor((rate*pct+50)/100);
function hurdle(rate,nights,pct) {
  const price = quote(rate,pct), baseline = rate*nights;
  const required = Math.ceil(baseline/price);
  return {price,baseline,required,feasible:required<=30,difference:nights-required};
}
function solve(rate,nights,high) {
  const prices = grid.map(p => quote(rate,p));
  const scenarios = [1,(1+high)/2,high].map(k => {
    const revenue = prices.map(p => p*(30*nights/(nights+(30-nights)*(p/rate)**k)));
    const best = Math.max(...revenue);
    return {k,revenue,bestIndex:revenue.indexOf(best)};
  });
  const losses = prices.map((_,i) => Math.max(...scenarios.map(s => s.revenue[s.bestIndex]-s.revenue[i])));
  const chosen = grid.map((_,i)=>i).sort((a,b)=>losses[a]-losses[b] ||
    Math.abs(grid[a]-100)-Math.abs(grid[b]-100) || a-b)[0];
  return {prices,scenarios,losses,chosen};
}

const colors = ["#ffcc79","#9ae6e2","#e2afff"];
const labels = ["Low","Middle","High"];
const cash = cents => "$"+(Math.round(cents)/100).toLocaleString("en-US",{
  minimumFractionDigits:Math.round(cents)%100 ? 2:0, maximumFractionDigits:2});
const gross = cents => cash(Math.round(cents/100)*100);
const nightsText = n => n+(n===1?" night":" nights");
function chart(svg, plan, index) {
  const {prices,scenarios} = plan;
  const all = scenarios.flatMap(s=>s.revenue);
  const low=Math.min(...all), high=Math.max(...all);
  const x=i=>78+i*5.8, y=v=>274-(v-low)/(high-low)*244;
  svg.replaceChildren();
  function mark(tag,attrs,value) {
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [name,v] of Object.entries(attrs)) el.setAttribute(name,String(v));
    if (value!==undefined) el.textContent=value;
    svg.append(el);
  }
  for (let j=0;j<=4;j++) {
    const v=low+(high-low)*j/4;
    mark("line",{x1:78,x2:542,y1:y(v),y2:y(v),stroke:"#3e435f"});
    mark("text",{x:68,y:y(v)+5,"text-anchor":"end",fill:"#c2c3da"},gross(v));
    mark("text",{x:x(j*20),y:307,"text-anchor":"middle",fill:"#c2c3da"},gross(prices[j*20]));
  }
  mark("line",{x1:x(index),x2:x(index),y1:15,y2:277,stroke:"#fff4d9","stroke-dasharray":"5 5"});
  scenarios.forEach(({revenue,bestIndex},j)=>{
    const points=revenue.map((v,i)=>x(i)+","+y(v)).join(" ");
    mark("polyline",{points,fill:"none",stroke:colors[j],"stroke-width":3});
    mark("circle",{cx:x(bestIndex),cy:y(revenue[bestIndex]),r:5,fill:colors[j],stroke:"#181932","stroke-width":1.5});
  });
}
function mount(data) {
  const get=id=>document.getElementById(id);
  const write=(id,value)=>{get(id).textContent=value;};
  const cityNames={NYC:"New York City",SF:"San Francisco",DC:"Washington, DC",LA:"Los Angeles"};
  const unique=key=>[...new Set(data.markets.map(m=>m[key]))];
  for (const v of unique("city")) get("city").append(new Option(cityNames[v]||v,v));
  for (const v of unique("room")) get("room").append(new Option(v,v));
  write("source",data.rows.toLocaleString("en-US")+" historical listings · Offline edition");
  function lights(id,n) {
    const row=get(id);
    if (!row.children.length) for(let i=0;i<30;i++) row.append(document.createElement("i"));
    Array.from(row.children).forEach((el,i)=>el.classList.toggle("lit",i<n));
  }
  function render() {
    const m=data.markets.find(r=>r.city===get("city").value && r.room===get("room").value);
    const rate=m.rate, n=Number(get("stay").value), pct=Number(get("bid").value);
    const high=Number(get("high").value);
    const {price,baseline,required,feasible,difference}=hurdle(rate,n,pct);
    const shown=Math.min(30,required);
    const delta=pct-100;
    const plan=solve(rate,n,high);
    const {prices,scenarios,chosen,losses}=plan;
    const index=grid.indexOf(pct);
    write("sample",m.count.toLocaleString("en-US")+" listings · Median "+cash(rate)+
      " · Middle 50% "+cash(m.q1)+"–"+cash(m.q3)+(m.count<50?" · Small sample":""));
    write("stayLabel",nightsText(n));
    write("bidLabel",cash(price)+" ("+(delta>0?"+":"")+delta+"%)");
    get("bid").setAttribute("aria-valuetext",get("bidLabel").textContent);
    write("lo",cash(prices[0])+"  (−30%)");
    write("hi",cash(prices[80])+"  (+50%)");
    write("highLabel","k = "+high);
    write("now",cash(rate)+" × "+n);
    write("next",cash(price)+" × "+shown);
    write("baseGross",cash(baseline)); write("newGross",cash(price*shown));
    write("hurdleName",feasible ? "Break-even":"At capacity");
    lights("oldLights",n); lights("newLights",shown);
    const title = !feasible ? "A full month falls short." : difference>0 ?
      (difference===4?"Four nights":nightsText(difference))+" to spare." :
      difference<0 ? nightsText(-difference)+" more to book." : "Every booked night counts.";
    write("title",title);
    write("lede", "At "+cash(rate)+" a night, "+nightsText(n)+" "+(n===1?"brings":"bring")+
      " in "+cash(baseline)+". At "+cash(price)+", you need "+nightsText(required)+" to match or exceed that.");
    write("message",feasible ? "At "+nightsText(required-1)+", you would fall "+cash(baseline-price*(required-1))+
      " short. At "+nightsText(required)+", you "+(required*price===baseline?"break even.":"finish "+cash(required*price-baseline)+" ahead.") :
      "Even at 30 booked nights, you would fall "+cash(baseline-price*30)+" short.");
    chart(get("plot"),plan,index);
    get("rows").replaceChildren();
    scenarios.forEach(({k,revenue,bestIndex},i)=>{
      const row=document.createElement("tr");
      const fields=[labels[i]+" · "+k,(revenue[index]/price).toFixed(1),gross(revenue[index]),cash(prices[bestIndex])];
      fields.forEach((field,j)=>{
        const cell=document.createElement("td");
        cell.textContent=field;
        if(j===0) cell.style.color=colors[i];
        row.append(cell);
      });
      get("rows").append(row);
    });
    write("choice","Smallest worst-case gap · "+cash(prices[chosen])+" per night");
    write("loss","At your "+cash(price)+" rate, the largest gap is "+cash(losses[index])+
      " over 30 nights. "+(chosen===index?"This is the smallest gap on the grid.":
      "At "+cash(prices[chosen])+", it falls to "+cash(losses[chosen])+"."));
    get("apply").disabled=chosen===index;
    write("apply",chosen===index?"Rate selected":"Try this rate");
    get("apply").onclick=()=>{get("bid").value=String(grid[chosen]);render();};
  }
  function reset() {
    const defaults={city:"NYC",room:"Entire home/apt",stay:"20",bid:"125",high:"4"};
    for(const [id,value] of Object.entries(defaults)) get(id).value=value;
    render();
  }
  for(const id of ["stay","bid","high","city","room"]) get(id).oninput=render;
  get("reset").onclick=reset;
  reset();
}
if(typeof module!=="undefined"&&module.exports) module.exports={solve,hurdle,mount};
else mount(snapshot);
