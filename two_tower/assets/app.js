// Exact scoring for a normalized mixture of one or two saved preference vectors.
function rankings(model, choices) {
  let squared = 0;
  for (const i of choices) for (const j of choices) squared += model.gram[i][j];
  const norm = Math.sqrt(squared);
  const hidden = model.projection[0].map((_, d) =>
    Math.tanh(choices.reduce((s, c) => s + model.projection[c][d], 0) / norm));
  const size = Math.hypot(...hidden) || 1;
  const dots = model.dense.map(item => item.reduce((s, v, d) => s + v * hidden[d], 0) / size);
  const cosines = model.lexical.map(row => choices.reduce((s, c) => s + row[c], 0) / norm);
  const ids = model.labels.map((_, i) => i);
  const by = scores => (a, b) => scores[b] - scores[a] || a - b;
  const text = ids.slice().sort(by(cosines));
  return {text, learned: ids.slice().sort(by(dots)), reranked: text.slice(0, 25).sort(by(dots))};
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {rankings};
} else {
const el = id => document.getElementById(id);
const picks = document.querySelectorAll('[data-side]');
const tasteButtons = [];
const create = (type, text, style='') => {
  const element = document.createElement(type);
  element.textContent = text;
  element.className = style;
  return element;
};
let choices = [5], winner = null, sides, ranks;

function render() {
  const raw = el('raw').checked;
  const lists = {text: ranks.text, learned: raw ? ranks.learned : ranks.reranked};
  const labels = {text: 'Text match', learned: 'Two towers'};
  el('scope').textContent = (raw ? 'Full catalog' : 'Top 25 text matches')+' / '+choices.map(i => catalog.tastes[i]).join(' + ');
  tasteButtons.forEach((b, i) => b.setAttribute('aria-pressed', String(choices.includes(i))));
  sides.forEach((method, side) => {
    const list = el('items' + side);
    list.replaceChildren();
    const letter = side === 0 ? 'A' : 'B';
    el(side ? 'right' : 'left').textContent = winner === null ? 'List '+letter : labels[method];
    const button = picks[side];
    button.textContent = winner === null ? 'Pick '+letter : winner === side ? 'Your pick ✓' : 'Switch to '+letter;
    button.setAttribute('aria-pressed',String(winner === side));
    button.disabled = raw;
    button.hidden = raw;
    lists[method].slice(0, 5).forEach((id, pos) => {
      const li = create('li',''), group = create('div','');
      const terms = catalog.labels[id].slice(0, 3);
      const code = String(id + 1).padStart(4, '0');
      let detail = 'No. '+code;
      if (winner !== null) {
        const other = lists[sides[1-side]].indexOf(id);
        detail += ' · '+(other < 0 ? 'outside pool' : '#'+(other+1)+' on '+(side ? 'A' : 'B'));
      }
      group.append(create('div',terms.join(' · ') || 'No matching tags','item'), create('span',detail,'serial'));
      li.append(create('span','0'+(pos+1),'index'),group);
      list.append(li);
    });
  });
  el('result').hidden = winner === null;
  if (winner !== null) {
    const chosen = sides[winner];
    const overlap = lists.learned.slice(0, 5).filter(i => lists.text.slice(0, 5).includes(i)).length;
    el('verdict').textContent = raw ? 'Full catalog · comparison only' : 'Your pick · List '+(winner ? 'B' : 'A');
    el('chosen').textContent = raw ? 'What the shortlist was filtering out' : chosen === 'text' ? 'You chose the keyword match.' : 'You chose the learned ranking.';
    el('reason').textContent = (raw ? 'Without a keyword filter, the learned model can return unrelated businesses. ' :
      'Text match rewards words shared with your choices. The two towers compare a learned preference vector with a learned business vector. ')+
      'The lists share '+overlap+' of their top five picks.';
  }
}
function deal() {
  winner = null;
  el('raw').checked = false;
  sides = Math.random() < 0.5 ? ['text','learned'] : ['learned','text'];
  ranks = rankings(catalog,choices);
  render();
}
catalog.tastes.forEach((name,i) => {
  const button = create('button', name);
  button.onclick = () => {
    if (choices.includes(i)) {
      if (choices.length === 1) return;
      choices = choices.filter(c => c !== i);
    } else choices = [...choices.slice(-1),i];
    deal();
  };
  el('tastes').append(button);
  tasteButtons.push(button);
});
picks.forEach(b => b.onclick = () => {
  winner = Number(b.dataset.side);
  render();
  el('result').scrollIntoView({block:'nearest'});
});
el('raw').onchange = render;
el('again').onclick = () => {deal();tasteButtons[choices[0]].focus()};
el('deal').onclick = deal;
Object.entries(catalog.results).forEach(([name,r]) => {
  const row = create('tr','');
  for (const value of [name,r.hits+' / '+catalog.users,(100*r.recall).toFixed(2)+'%',r.ndcg.toFixed(4)]) {
    row.append(create('td',value));
  }
  el('scores').append(row);
});
deal();
}
