import {icon} from "./games.js?v=pt-5";

const format = options => new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon", ...options});
const dayLabel = format({weekday:"short"});
const dateLabel = format({day:"numeric",month:"short"});
const accessible = format({dateStyle:"full"});
const key = new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Lisbon"});
export const gameDay = game => key.format(new Date(game.kickoff_source_utc));

export function makeCalendar(container,onChange) {
  const button = (label,html) => {
    const node = document.createElement("button");
    node.type = "button";
    node.setAttribute("aria-label",label);
    node.innerHTML = html;
    return node;
  };
  container.classList.add("date-picker");
  const clear = button("Todas as datas",icon("calendar")+"<span>Todos</span>");
  const earlier = button("Datas anteriores",icon("prev"));
  const later = button("Datas seguintes",icon("next"));
  clear.className = "any-day";
  earlier.className = later.className = "round";
  const list = document.createElement("div");
  list.className = "days";
  list.setAttribute("role","group");
  list.setAttribute("aria-label","Dias com jogos");
  container.append(clear,earlier,list,later);
  function navigation() {
    earlier.disabled = list.scrollLeft <= 1;
    later.disabled = list.scrollLeft >= list.scrollWidth-list.clientWidth-1;
    const last = list.lastElementChild;
    const required = last ? last.offsetLeft + last.offsetWidth : 0;
    container.classList.toggle("fits",required+clear.offsetWidth+28<=container.clientWidth);
  }
  function select(chosen) {
    for (const day of [clear,...list.children]) day.setAttribute("aria-pressed",String(chosen === day));
    if (chosen === clear) list.scrollTo({left:0});
    else chosen.scrollIntoView({block:"nearest",inline:"nearest"});
    onChange(chosen.dataset.day || "");
  }
  earlier.onclick = () => list.scrollBy({left:-list.clientWidth*.8});
  later.onclick = () => list.scrollBy({left:list.clientWidth*.8});
  clear.onclick = () => select(clear);
  list.addEventListener("scroll",navigation,{passive:true});
  new ResizeObserver(navigation).observe(list);
  return function refresh(games,current="") {
    const counts = new Map();
    for (const game of games) {
      const id = gameDay(game);
      if (!counts.has(id)) counts.set(id,{date:new Date(game.kickoff_source_utc),n:0});
      counts.get(id).n++;
    }
    const selected = counts.has(current) ? current : "";
    const fragment = document.createDocumentFragment();
    let active;
    for (const [id,{date,n}] of [...counts].sort(([a],[b])=>a<b ? -1 : 1)) {
      const label = accessible.format(date)+" · "+n+(n===1 ? " jogo" : " jogos");
      const day = button(label,"<span>"+dayLabel.format(date).replace(".","")+"</span><b>"+dateLabel.format(date).replace(".","")+"</b>");
      day.title = label;
      day.dataset.day = id;
      day.setAttribute("aria-pressed",String(id===selected));
      if (id===selected) active = day;
      day.onclick = () => select(day);
      fragment.append(day);
    }
    list.replaceChildren(fragment);
    container.hidden = !games.length;
    clear.setAttribute("aria-pressed",String(!selected));
    list.scrollLeft = active ? active.offsetLeft : 0;
    navigation();
    return selected;
  };
}
