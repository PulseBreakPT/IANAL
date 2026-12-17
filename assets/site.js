import {linkGame} from "./fixtures.js";
import {root, leagues, clean, matchesTeam, date, icon, forecasts, gameURL, saved, saveButton} from "./games.js?v=pt-3";

const links = [...document.querySelectorAll(".primary a")];
const pages = [
  ["home","Início","Jogos em destaque e demonstração"],
  ["trophy","Liga Portugal","Jornada 15 · Calendário e probabilidades"],
  ["chart","Projeções","299 jogos em cinco competições"],
  ["flask","Laboratório","Modelos, calibração e arquivo de jogos"]
].map(([symbol,title,info],i) => ({
  symbol,title,info,href:links[i].href,current:links[i].hasAttribute("aria-current")
}));
const navLink = ({symbol,title,href,current}) =>
  `<a href="${href}" aria-label="${title}" ${current ? 'aria-current="page"' : ''}>${icon(symbol)}<span>${title}</span></a>`;
const action = (view, symbol, label, title) =>
  `<button class="round" type="button" data-view="${view}" aria-haspopup="dialog" aria-label="${title}"
    ${view === "saved" ? 'data-count="'+(saved.size || '')+'"' : ''}>${icon(symbol)}<span>${label}</span></button>`;
const search = action("search","search","Pesquisa","Pesquisar equipas e páginas");
const hearts = action("saved","heart","Guardados",`Jogos guardados (${saved.size})`);
const menu = action("menu","menu","Menu","Abrir menu");
document.querySelector(".actions").innerHTML = search + hearts + menu;
document.body.insertAdjacentHTML("beforeend",`
  <nav class="rail" aria-label="Atalhos">${pages.map(navLink).join("")}</nav>
  <nav class="mobile" aria-label="Acesso rápido">
    ${navLink(pages[0])}${search}${navLink({...pages[2],symbol:"field",title:"Jogos"})}${hearts}${menu}
  </nav>
  <a class="round back-top" href="#main" aria-label="Voltar ao início" hidden>${icon("up")}</a>
  <div id="storage-status" role="status"></div>
  <dialog id="directory" aria-labelledby="dialog-title">
    <div class="directory-inner">
      <div class="section-title"><h2 id="dialog-title"></h2>
      <button autofocus class="round" type="button" aria-label="Fechar" id="close">${icon("close")}</button></div>
      <div class="lookup">${icon("search")}<input type="search" aria-label="Pesquisar equipas e páginas" placeholder="Equipa ou página" autocomplete="off"></div>
      <p class="muted" id="hint" role="status"></p>
      <div id="hits"></div>
    </div>
  </dialog>`);
document.documentElement.classList.add("ready");

const directory = document.getElementById("directory");
const input = directory.querySelector("input");
const hits = document.getElementById("hits");
const hint = document.getElementById("hint");
const close = document.getElementById("close");
const views = {menu:"Menu",search:"Pesquisa",saved:"Jogos guardados"};
const extra = [
  {title:"Demonstração",info:"Comparar o modelo e o mercado com dados fictícios",symbol:"field",href:pages[0].href+"#painel"},
  {title:"Arquivo",info:"Pesquisar resultados históricos",symbol:"calendar",href:pages[3].href+"#arquivo"}
];
let view, origin, games, loadError;
function item({title,info,symbol,href},game,group) {
  const line = document.createElement("div");
  line.className = "hit";
  const link = document.createElement("a");
  link.href = href;
  link.innerHTML = icon(symbol) + "<span><strong></strong><small></small></span>" + icon("arrow");
  link.querySelector("strong").textContent = title;
  link.querySelector("small").textContent = info;
  line.append(link);
  if (game) {
    linkGame(link,game,group);
    line.append(saveButton(game.id,title));
  }
  return line;
}
function draw() {
  const q = clean(input.value);
  const showingSaved = view === "saved";
  const list = showingSaved ? [] : [...pages,...extra].filter(page => clean(page.title+" "+page.info).includes(q));
  const results = (games || []).filter(g => showingSaved ? saved.has(g.id) :
    q && (matchesTeam(g,q) || clean(leagues[g.league]).includes(q)));
  const content = document.createDocumentFragment();
  for (const page of list) content.append(item(page));
  for (const g of results) {
    content.append(item({title:g.teams.join(" × "),info:leagues[g.league]+" · "+date.format(new Date(g.kickoff_source_utc)),
      symbol:"field",href:gameURL(g)},g,results));
  }
  hits.replaceChildren(content);
  if (view === "menu") hint.textContent = "";
  else if (!q && !showingSaved) hint.textContent = "Pesquisa nas cinco competições ou abre uma secção.";
  else if (loadError) hint.textContent = "Não foi possível carregar os jogos. Fecha e volta a abrir para tentar de novo.";
  else if (!games) hint.textContent = "A carregar jogos…";
  else if (showingSaved) {
    hint.textContent = results.length ? "Guardados neste dispositivo." : "Toca no coração junto a um jogo para o guardar aqui.";
    if (!results.length) hits.append(item(pages[2]));
  } else if (results.length) hint.textContent = results.length === 1 ? "1 jogo encontrado." : results.length+" jogos encontrados.";
  else hint.textContent = list.length ? "" : "Sem resultados. Experimenta outra equipa ou competição.";
}
function openDirectory(name,trigger) {
  if (!directory.open) origin = trigger;
  view = name;
  input.value = "";
  input.parentElement.hidden = name !== "search";
  document.getElementById("dialog-title").textContent = views[name];
  loadError = false;
  draw();
  if (!directory.open) directory.showModal();
  directory.scrollTop = 0;
  (name === "search" ? input : close).focus();
  if (name !== "menu" && !games) forecasts().then(d => {
    games = d.games;
    if (directory.open && (input.value || view === "saved")) draw();
  }).catch(() => {loadError = true; if (directory.open) draw();});
}
window.addEventListener("ianal:saved",() => {
  if (!directory.open || view !== "saved") return;
  const index = [...hits.querySelectorAll(".save")].indexOf(document.activeElement);
  draw();
  (hits.querySelectorAll(".save")[Math.max(0,index)] || hits.querySelector("a") || close).focus();
});
input.addEventListener("input",draw);
input.addEventListener("keydown",event => {
  if (event.key === "Enter" && !event.isComposing && input.value.trim()) hits.querySelector("a")?.click();
});
for (const button of document.querySelectorAll("[data-view]")) {
  button.addEventListener("click",() => openDirectory(button.dataset.view,button));
}
close.addEventListener("click",() => directory.close());
directory.addEventListener("click",event => {
  if (!event.defaultPrevented && (event.target === directory || event.target.closest("a"))) directory.close();
});
directory.addEventListener("close",() => {origin?.focus({preventScroll:true});});
document.addEventListener("keydown",event => {
  if (event.isComposing || event.altKey || document.querySelector(".match-sheet[open]") || event.target.matches("input,select,textarea,[contenteditable]")) return;
  if (event.key === "/" || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")) {
    event.preventDefault();
    openDirectory("search",document.activeElement === document.body ? document.querySelector("[data-view=search]") : document.activeElement);
  }
});
const topLink = document.querySelector(".back-top");
function scrollState() { topLink.hidden = window.scrollY < window.innerHeight; }
window.addEventListener("scroll",scrollState,{passive:true});
scrollState();

const tableObserver = new ResizeObserver(entries => {
  for (const {target, contentRect} of entries) {
    const minWidth = target.matches(".forecast") ? 1072 : target.closest(".calibration") ? 544 : 768;
    target.classList.toggle("stacked",contentRect.width > 0 && contentRect.width < minWidth);
  }
});
document.querySelectorAll(".table-wrap").forEach(table => tableObserver.observe(table));
