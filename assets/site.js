import {comparisonURL, country, element, linkGame, teamList} from "./fixtures.js?v=pt-5";
import {root, leagues, clean, matchesTeam, date, icon, forecasts, gameURL, saved, saveButton} from "./games.js?v=pt-5";

const route = pathname => pathname.replace(/index[.]html$/, "").replace(/\/+$/, "");
const currentPath = route(window.location.pathname);
const pages = [
  ["home", "home", "Início", "Jogos por liga e comparação", "", "estadio"],
  ["next", "calendar", "Próximos jogos", "Hoje, amanhã e os dois dias seguintes", "previsoes/hoje/", "jornada"],
  ["portugal", "trophy", "Liga Portugal", "Jornada 15 · Os nove jogos", "previsoes/", "jornada"],
  ["archive", "chart", "Todos os jogos", "299 jogos, cinco ligas, filtros e confiança", "previsoes/299/", "ligas"],
  ["extended", "calendar", "500 jogos", "Quatro ligas · Edição de longo prazo", "previsoes/500/", "ligas"],
  ["lab", "flask", "Acerto do modelo", "Quanto acertámos em jogos já disputados", "laboratorio/", "laboratorio"]
].map(([key,symbol,title,info,path,art]) => {
  const url = new URL(path, root);
  return {key,symbol,title,info,art,href:url.href,current:route(url.pathname) === currentPath};
});
const page = Object.fromEntries(pages.map(item => [item.key, item]));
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
    ${navLink(page.home)}${search}${navLink({...page.next,symbol:"field",title:"Jogos"})}${hearts}${menu}
  </nav>
  <a class="round back-top" href="#main" aria-label="Voltar ao início" hidden>${icon("up")}</a>
  <div id="storage-status" role="status"></div>
  <dialog id="directory" aria-labelledby="dialog-title">
    <div class="directory-inner">
      <div class="directory-bar">
      <h2 id="dialog-title"></h2>
      <div class="actions">${search}${hearts}</div>
      <button autofocus class="round" type="button" aria-label="Fechar" id="close">${icon("close")}</button></div>
      <div class="lookup">${icon("search")}<input type="search" aria-label="Pesquisar equipas e páginas" placeholder="Equipa ou página" autocomplete="off"></div>
      <div class="search-leagues" role="group" aria-label="Filtrar jogos"></div>
      <p class="muted" id="hint" role="status"></p>
      <div id="hits"></div>
      <button class="btn outline" type="button" id="more-hits" hidden>Mostrar mais jogos</button>
    </div>
  </dialog>`);
document.documentElement.classList.add("ready");

const directory = document.getElementById("directory");
const input = directory.querySelector("input");
const hits = document.getElementById("hits");
const hint = document.getElementById("hint");
const close = document.getElementById("close");
const more = document.getElementById("more-hits");
const filters = directory.querySelector(".search-leagues");
const views = {menu:"Menu",search:"Pesquisa",saved:"Guardados",choose:"Trocar jogo"};
const extra = [
  {title:"Comparar jogos",info:"Dois jogos, cinco probabilidades",symbol:"compare",href:comparisonURL()},
  {title:"Arquivo",info:"Pesquisar resultados históricos",symbol:"calendar",href:page.lab.href+"#arquivo"},
  {title:"Demonstração",info:"Modelo e mercado com dados fictícios",symbol:"field",href:page.home.href+"#painel"}
];
const batch = 15;
let view, origin, games, loadError, picker, league, limit;

function item({title,info,symbol,href,current},art) {
  const line = element("div","hit");
  const link = element("a","");
  link.href = href;
  const label = element("span","");
  label.append(element("strong","",title),element("small","",info));
  if (current) link.setAttribute("aria-current","page");
  if (art) {
    const cover = element("img","menu-art");
    cover.alt = "";
    cover.src = new URL("assets/"+art+".webp",root);
    link.append(cover);
  } else link.innerHTML = icon(symbol);
  link.append(label);
  link.insertAdjacentHTML("beforeend",icon("next"));
  line.append(link);
  return line;
}

function result(game,group) {
  const label = game.teams.join(" × ");
  const info = leagues[game.league]+" · "+date.format(new Date(game.kickoff_source_utc));
  const line = element("div","hit fixture-hit");
  const link = element(picker ? "button":"a","hit-game");
  link.setAttribute("aria-label",label+" · "+info);
  const meta = element("small","");
  meta.append(country(game.league),info);
  link.append(teamList(game),meta);
  link.insertAdjacentHTML("beforeend",icon("next"));
  line.append(link);
  if (picker) {
    link.type = "button";
    link.onclick = () => {
      const choose = picker.select;
      directory.close();
      choose(game);
    };
  } else {
    link.href = gameURL(game);
    linkGame(link,game,group);
    line.append(saveButton(game.id,label));
  }
  return line;
}

function menuContent() {
  const nav = element("nav","menu-pages");
  nav.setAttribute("aria-label","Páginas");
  pages.forEach(entry => nav.append(item(entry, entry.art)));
  const tools = element("div","menu-tools");
  tools.append(element("h3","","Acesso rápido"),...extra.map(page=>item(page)));
  hits.replaceChildren(nav,tools);
}
function filterButtons() {
  filters.replaceChildren();
  filters.hidden = !["search","choose"].includes(view);
  if (filters.hidden) return;
  const options = [["","Tudo"],...Object.entries(leagues)];
  if (picker && saved.size) options.splice(1,0,["saved","Guardados"]);
  for (const [value,name] of options) {
    const button = element("button","");
    button.type = "button";
    button.dataset.filter = value;
    button.setAttribute("aria-pressed",String(value===league));
    if (value==="saved") button.innerHTML = icon("heart");
    else if (value) button.append(country(value));
    button.append(name);
    button.onclick = () => {
      league = value;
      limit = batch;
      for (const b of filters.children) b.setAttribute("aria-pressed",String(b===button));
      button.scrollIntoView({block:"nearest",inline:"nearest"});
      draw();
    };
    filters.append(button);
  }
  filters.scrollLeft = 0;
}
function draw() {
  const q = clean(input.value);
  const showingSaved = view === "saved";
  hint.textContent = "";
  more.hidden = true;
  if (view === "menu") return menuContent();
  const browse = !showingSaved && !picker && !league;
  const list = browse ? [...pages,...extra].filter(page=>clean(page.title+" "+page.info).includes(q)) : [];
  const results = browse && !q ? [] : (games || []).filter(g => {
    if (showingSaved) return saved.has(g.id);
    if (picker?.exclude === g) return false;
    if (league==="saved" ? !saved.has(g.id) : league && league!==g.league) return false;
    return !q || matchesTeam(g,q) || clean(leagues[g.league]).includes(q);
  });
  const content = document.createDocumentFragment();
  for (const page of list) content.append(item(page));
  if (showingSaved && results.length>=2) {
    const action = element("a","duel-saved","Comparar guardados");
    action.href = comparisonURL(results[0],results[1]);
    action.insertAdjacentHTML("afterbegin",icon("compare"));
    action.insertAdjacentHTML("beforeend",icon("arrow"));
    content.append(action);
  }
  for (const g of results.slice(0,limit)) content.append(result(g,results));
  hits.replaceChildren(content);
  more.hidden = results.length<=limit;
  if (loadError) hint.textContent = "Não foi possível carregar os jogos. Fecha e volta a abrir para tentar de novo.";
  else if (browse && !q) hint.textContent = "Procura por equipa, sigla ou competição.";
  else if (!games) hint.textContent = "A carregar jogos…";
  else if (showingSaved) {
    if (results.length) hint.textContent = results.length+(results.length===1 ? " jogo guardado":" jogos guardados")+" neste dispositivo.";
    else {
      const empty = element("div","empty-saved");
      empty.innerHTML = icon("heart");
      empty.append(element("h3","","Ainda não guardaste jogos"),element("p","muted","Toca no coração junto a um jogo para o encontrares aqui."));
      const open = element("a","btn","Ver calendário");
      open.href = page.archive.href+"#panel";
      open.insertAdjacentHTML("beforeend",icon("arrow"));
      empty.append(open);
      hits.append(empty);
    }
  } else if (results.length) {
    const count = results.length;
    hint.textContent = (count>limit ? limit+" de " : "")+count+(count===1 ? " jogo encontrado." : " jogos encontrados.");
  } else hint.textContent = list.length ? "" : "Sem resultados. Experimenta outra equipa ou competição.";
}

function openDirectory(name,trigger,selection=null) {
  if (!directory.open) origin = trigger;
  picker = selection;
  view = name;
  limit = batch;
  league = "";
  input.value = "";
  directory.dataset.mode = name;
  input.parentElement.hidden = name!=="search" && !picker;
  input.placeholder = picker ? "Equipa ou sigla" : "Equipa, sigla ou página";
  input.setAttribute("aria-label",picker ? "Pesquisar jogos" : "Pesquisar equipas e páginas");
  document.getElementById("dialog-title").textContent = picker ? "Trocar "+picker.label.toLowerCase() : views[name];
  loadError = false;
  filterButtons();
  draw();
  if (!directory.open) directory.showModal();
  directory.scrollTop = 0;
  (name === "search" ? input : close).focus();
  if (name !== "menu" && !games) forecasts().then(d => {
    games = d.games;
    if (directory.open) draw();
  }).catch(() => {loadError = true; if (directory.open) draw();});
}
export function openPicker(trigger,label,exclude,select) {
  openDirectory("choose",trigger,{label,exclude,select});
}
window.addEventListener("ianal:saved",() => {
  if (!directory.open || view !== "saved") return;
  const index = [...hits.querySelectorAll(".save")].indexOf(document.activeElement);
  draw();
  if (index>=0) (hits.querySelectorAll(".save")[Math.max(0,index)] || hits.querySelector("a") || close).focus();
});
more.addEventListener("click",()=>{
  const start = limit;
  limit+=batch;
  draw();
  hits.querySelectorAll(".hit-game")[start]?.focus();
});
input.addEventListener("input",()=>{limit=batch; draw();});
input.addEventListener("keydown",event => {
  if (event.key === "Enter" && !event.isComposing && input.value.trim()) hits.querySelector("a,.hit-game")?.click();
});
for (const button of document.querySelectorAll("[data-view]")) {
  button.addEventListener("click",() => openDirectory(button.dataset.view,button));
}
close.addEventListener("click",() => directory.close());
directory.addEventListener("click",event => {
  if (!event.defaultPrevented && (event.target === directory || event.target.closest("a"))) directory.close();
});
directory.addEventListener("close",() => {
  if (directory.open) return;
  picker = null;
  if (origin?.isConnected) origin.focus({preventScroll:true});
});
document.addEventListener("keydown",event => {
  if (event.isComposing || event.altKey || document.querySelector(".match-sheet[open]") || event.target.matches("input,select,textarea,[contenteditable]")) return;
  if (event.key === "/" || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")) {
    event.preventDefault();
    if (picker && directory.open) input.focus();
    else openDirectory("search",document.activeElement === document.body ? document.querySelector("[data-view=search]") : document.activeElement);
  }
});

const footer = document.querySelector(".footer");
const shortcuts = element("nav","footer-links");
shortcuts.setAttribute("aria-label","Rodapé");
for (const item of [page.next,page.portugal,page.archive,extra[0],page.lab,extra[1]]) {
  const link = element("a","",item.title);
  link.href = item.href;
  shortcuts.append(link);
}
const signature = document.querySelector(".masthead .brand").cloneNode(true);
signature.removeAttribute("aria-label");
signature.setAttribute("aria-label","Voltar ao início do IANAL");
footer.prepend(signature,shortcuts);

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
