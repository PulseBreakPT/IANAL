import "./demo.js";
import {forecasts, gameURL, icon, pct, saveButton} from "./games.js";

const cards = document.getElementById("games");
const next = document.getElementById("next");
const prev = document.getElementById("prev");
const day = new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",day:"numeric",month:"short"});
const time = new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",hour:"2-digit",minute:"2-digit"});
const teams = {
  "FC Alverca":["Alverca","FCA","navy"], "Gil Vicente FC":["Gil Vicente","GV","red"],
  "FC Arouca":["Arouca","FCA","gold"], "Casa Pia AC":["Casa Pia","CP","black"],
  "CD Nacional":["Nacional","CDN","black"], "Moreirense FC":["Moreirense","MFC","green"],
  "CF Estrela da Amadora":["Estrela da Amadora","CFE","red"], "CS Marítimo":["Marítimo","CSM","green"],
  "CD Santa Clara":["Santa Clara","CDS","red"], "Vitória Guimarães":["Vitória SC","VSC","black"],
  "Rio Ave FC":["Rio Ave","RA","green"], "Sport Lisboa e Benfica":["Benfica","SLB","red"],
  "FC Famalicão":["Famalicão","FCF","navy"], "FC Porto":["FC Porto","FCP","blue"],
  "Sporting Clube de Braga":["Braga","SCB","red"], "Académico de Viseu FC":["Académico de Viseu","AV","black"],
  "Sporting Clube de Portugal":["Sporting CP","SCP","green"], "GD Estoril Praia":["Estoril","GDE","gold"]
};
function team(name) {
  const [label,initials,color] = teams[name] || [name,name.slice(0,2),"green"];
  const el = document.createElement("span");
  el.className = "team";
  el.innerHTML = `<span aria-hidden="true" class="shield ${color}"></span><strong></strong>`;
  el.firstChild.textContent = initials;
  el.lastChild.textContent = label;
  return el;
}
function card(game) {
  const el = document.createElement("article");
  el.className = "game";
  const when = new Date(game.kickoff_source_utc);
  const title = game.teams.join(" × ");
  const p = game["1x2_milli"];
  el.innerHTML = `<div class="game-top">
      <span>${icon("calendar")}${day.format(when)} · ${time.format(when)}</span>
    </div>
    <a class="game-link">
      <div class="teams"><span class="versus">vs</span></div>
      <div class="distribution">${["Casa","Empate","Fora"].map((label,i)=>
        `<span>${label} <b>${pct.format(p[i]/1000)}</b></span>`).join("")}</div>
      <div class="ratio" aria-hidden="true">${p.map(x=>`<i style="flex:${x}"></i>`).join("")}</div>
    </a>`;
  el.querySelector(".game-top").append(saveButton(game.id,title));
  el.querySelector("a").href = gameURL(game);
  el.querySelector(".teams").prepend(team(game.teams[0]));
  el.querySelector(".teams").append(team(game.teams[1]));
  return el;
}
function updateButtons() {
  prev.disabled = cards.scrollLeft < 2;
  next.disabled = cards.scrollLeft + cards.clientWidth >= cards.scrollWidth - 2;
}
function slide(direction) {
  const step = cards.children[1].offsetLeft - cards.children[0].offsetLeft;
  cards.scrollBy({left:direction*step});
}
forecasts().then(({games}) => {
  const jornada = games.filter(g => g.league === "pt.1");
  if (!jornada.length) return;
  cards.replaceChildren(...jornada.map(card));
  next.addEventListener("click",()=>slide(1));
  prev.addEventListener("click",()=>slide(-1));
  cards.addEventListener("scroll",updateButtons,{passive:true});
  new ResizeObserver(updateButtons).observe(cards);
  updateButtons();
}).catch(() => {
  cards.replaceChildren(Object.assign(document.createElement("a"),{href:"./previsoes/",textContent:"Abrir a jornada em formato de tabela"}));
});
