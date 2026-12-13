"use strict";

function rank(data, request) {
  const {event, kind, color, department, ceiling} = request;
  const matches = [];
  for (const edge of data.events[event]) {
    if (edge.kind !== kind || (color && edge.color !== color)) continue;
    for (const product of data.products[kind + "|" + edge.color]) {
      if (department && product.department !== department) continue;
      if (ceiling !== null && product.price > ceiling) continue;
      matches.push({...edge, product});
    }
  }
  return matches.sort((a, b) => b.supports - a.supports ||
    a.product.price - b.product.price ||
    Number(a.product.id > b.product.id) - Number(a.product.id < b.product.id));
}

function mount(data) {
  const get = id => document.getElementById(id);
  function node(tag, value) {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  }
  const pressed = (el, state) => el.setAttribute("aria-pressed", String(state));
  const buttons = ["A", "B", "C"];
  const paths = [...document.querySelectorAll("svg [data-route]")];
  const stories = [
    ["red", "Beach", "The shortcut changes the question.",
      "Records 340 and 613 share a profile description. Join on that text and a conference query can pick up a beach suggestion. Turn on “Keep each request separate” to remove the shortcut."],
    ["blue", "Conference", "The sandals survive.",
      "Record 405 independently mentions brown sandals for a conference. That gives the same catalog item a valid path for this occasion. Checking the product ID alone would miss the difference."],
    ["green", "Conference", "Back to the original request.",
      "Record 340 mentions black oxfords. If the goal is to explain this particular request, only evidence from that record qualifies. The other conference record answers a broader question."]
  ];
  let current = "A";
  function showRoute(key) {
    const bound = get("bound").checked;
    current = bound && key === "A" ? "B" : key;
    get("A").disabled = bound;
    get("A").textContent = bound ? "A · Blocked" : "A · Shortcut";
    get("A").style.opacity = bound ? ".48" : "1";
    for (const path of paths) {
      const id = path.dataset.route;
      path.classList.toggle("off", bound && id === "A");
      path.classList.toggle("faint", id !== current);
      pressed(get(id), id === current);
    }
    const index = buttons.indexOf(current);
    const [color, event, title, reason] = stories[index];
    const {source, product} = data.cases[index];
    get("exhibit").style.setProperty("--c", "var(--" + color + ")");
    get("label").textContent = "Route " + current + " / " + event + " / Record " + source[0];
    get("verdict").textContent = title;
    get("reason").textContent = reason;
    get("quote").textContent = "“" + source[1] + "”";
    get("product").textContent = "Colour + item match · " + product.name + " · ID " + product.id;
    get("replay").textContent = current === "C" ? "Search for these oxfords →" : "Search for these sandals →";
  }
  for (const key of buttons) get(key).onclick = () => showRoute(key);
  for (const path of paths) path.onclick = () => showRoute(path.dataset.route);
  get("bound").onchange = () => showRoute(get("bound").checked ? current : "A");

  function options(id, values) {
    for (const value of values) get(id).append(new Option(value, value));
  }
  options("event", Object.keys(data.events));
  options("kind", [...new Set(Object.values(data.aliases))].sort());
  options("color", [...data.colors].sort());

  function trace(event, match, selected) {
    const {product, supports, source, color, kind} = match;
    for (const btn of get("hits").children) pressed(btn, btn === selected);
    const list = get("trace");
    list.replaceChildren();
    function stop(title, detail) {
      const li = document.createElement("li");
      li.append(node("strong", title), node("span", detail));
      list.append(li);
    }
    stop("Occasion", event);
    stop("Style record " + source[0], "“" + source[1] + "”");
    stop("Shared attributes", color + " " + kind + " · " + supports +
      (supports === 1 ? " supporting record" : " supporting records"));
    stop("Catalog ID " + product.id, product.name + " · " + product.department + " · " + product.price);
  }
  function render() {
    const event = get("event").value;
    const field = get("ceiling");
    get("hits").replaceChildren();
    get("trace").replaceChildren();
    if (!field.validity.valid) {
      get("status").textContent = "Enter a nonnegative whole number for the price.";
      return;
    }
    const results = rank(data, {event, kind:get("kind").value, color:get("color").value,
      department:get("department").value, ceiling:field.value === "" ? null : Number(field.value)});
    const visible = results.slice(0, 5);
    get("status").textContent = results.length ? "Showing " + visible.length + " of " +
      results.length + (results.length === 1 ? " match" : " matches") :
      "No supported match. Try another colour or loosen a filter.";
    for (const match of visible) {
      const {product} = match;
      const button = node("button", product.name);
      button.append(node("span", "ID " + product.id + " · Price " + product.price));
      button.onclick = () => trace(event, match, button);
      get("hits").append(button);
    }
    if (visible.length) trace(event, visible[0], get("hits").firstElementChild);
  }
  function initial(key) {
    const {kind, color} = data.cases[buttons.indexOf(key)];
    get("event").value = "conference";
    get("kind").value = kind;
    get("color").value = color;
    get("department").value = "";
    get("ceiling").value = "";
    render();
  }
  function view(search) {
    get("story").hidden = search;
    get("explorer").hidden = !search;
    pressed(get("storyBtn"), !search);
    pressed(get("searchBtn"), search);
    window.scrollTo(0, 0);
  }
  get("query").oninput = render;
  get("query").onsubmit = e => e.preventDefault();
  get("reset").onclick = () => initial("B");
  get("replay").onclick = () => { initial(current); view(true); get("event").focus(); };
  get("searchBtn").onclick = () => view(true);
  get("storyBtn").onclick = () => view(false);
  showRoute("A");
  initial("B");
}

if (typeof module !== "undefined" && module.exports) module.exports = {rank, mount};
else mount(graph);
