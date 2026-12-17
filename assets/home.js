import "./demo.js";
import {forecasts, leagues, icon, root} from "./games.js?v=pt-3";
import {country, gameCard} from "./fixtures.js";

const cards = document.getElementById("games");
const next = document.getElementById("next");
const prev = document.getElementById("prev");
const competitions = document.getElementById("competitions");
const all = document.getElementById("all-matches");
const progress = document.getElementById("progress");

function updateButtons() {
  prev.disabled = cards.scrollLeft < 2;
  const max = cards.scrollWidth - cards.clientWidth;
  next.disabled = cards.scrollLeft >= max - 2;
  progress.style.setProperty("--size",cards.clientWidth / cards.scrollWidth * 100 + "%");
  progress.style.setProperty("--position",cards.scrollLeft / cards.scrollWidth * 100 + "%");
}
function slide(direction) {
  if (cards.children.length<2) return;
  const step = cards.children[1].offsetLeft - cards.children[0].offsetLeft;
  cards.scrollBy({left:direction*step});
}
function changeLeague(league,group) {
  for (const button of competitions.children) {
    button.setAttribute("aria-pressed",String(button.dataset.league===league));
  }
  const portugal = league === "pt.1";
  all.href = new URL(portugal ? "previsoes/" : "previsoes/299/?liga="+league+"#panel",root);
  all.innerHTML = (portugal ? "Ver jornada" : "Ver liga") + icon("arrow");
  const count = Math.min(9,group.length);
  const items = group.slice(0,count).map(g=>gameCard(g,group));
  cards.replaceChildren(...items);
  cards.scrollTo({left:0,behavior:"instant"});
  const text = portugal ? "Jornada 15 · Hora de Lisboa" : "Primeiros "+count+" jogos · Calendário provisório";
  document.getElementById("lineup-info").textContent = text+" · Edição de 17/12/2026";
  cards.setAttribute("aria-label",leagues[league]+" · "+text);
  updateButtons();
}

forecasts().then(({games}) => {
  for (const [league,label] of Object.entries(leagues)) {
    const group = games.filter(g=>g.league===league);
    if (!group.length) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.league = league;
    button.setAttribute("aria-controls","games");
    const number = document.createElement("small");
    number.textContent = group.length;
    button.append(country(league),label,number);
    button.addEventListener("click",()=> {
      if (button.getAttribute("aria-pressed")==="true") return;
      changeLeague(league,group);
      button.scrollIntoView({block:"nearest",inline:"nearest"});
    });
    competitions.append(button);
    if (league==="pt.1") changeLeague(league,group);
    else button.setAttribute("aria-pressed","false");
  }
  next.addEventListener("click",()=>slide(1));
  prev.addEventListener("click",()=>slide(-1));
  cards.addEventListener("scroll",updateButtons,{passive:true});
  new ResizeObserver(updateButtons).observe(cards);
}).catch(() => {
  cards.replaceChildren(Object.assign(document.createElement("a"),{href:"./previsoes/",textContent:"Abrir a jornada em formato de tabela"}));
  competitions.hidden = progress.hidden = true;
});
