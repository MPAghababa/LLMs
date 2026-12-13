"use strict";
const grades = ["Fa","TA","Gd","Ex"];
function search(sales, q) {
  const pool = sales.filter(s => s.beds >= q.beds &&
    grades.indexOf(s.kitchen) >= grades.indexOf(q.kitchen) &&
    (!q.normal || s.condition === "Normal"));
  const matches = pool.filter(s => s.area >= q.area && s.price <= q.budget)
    .sort((a,b) => a.price-b.price || b.area-a.area || a.id-b.id);
  const alternatives = [];
  if (!matches.length) {
    const changes = pool.map(s => ({
      dollars:Math.max(s.price-q.budget,0), sqft:Math.max(q.area-s.area,0), id:s.id
    })).sort((a,b)=>a.dollars-b.dollars || a.sqft-b.sqft || a.id-b.id);
    for (const {dollars,sqft,id} of changes) {
      const previous = alternatives.at(-1);
      if (!previous || sqft < previous.sqft) alternatives.push({dollars,sqft,ids:[id]});
      else if (previous.dollars===dollars && previous.sqft===sqft) previous.ids.push(id);
    }
  }
  return {pool,matches,alternatives};
}
if (typeof module !== "undefined" && module.exports) module.exports = {search};
