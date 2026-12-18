import {clean,pct,labelRow} from "../../assets/games.js?v=pt-5";

const $ = id => document.getElementById("edition-"+id);
const format = new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",dateStyle:"short",timeStyle:"short"});
const percent = n => pct.format(n/1000);
const input = $("search"), league = $("league"), day = $("day"), list = $("results"), more = $("more");
const batch = 25;
let limit = batch, games = [];

function render() {
  const term = clean(input.value);
  const rows = games.filter(g => (!league.value || league.value===g.league) &&
    (!day.value || g.kickoff_source_lisbon.startsWith(day.value)) &&
    (!term || clean(g.home+" "+g.away).includes(term)));
  list.replaceChildren();
  for (const g of rows.slice(0,limit)) {
    const p = g.probabilities_milli, score = g.top_scores[0], row = list.insertRow();
    const cells = [format.format(new Date(g.kickoff_source_utc)),g.home+" – "+g.away,g.league,
      ...p["1x2"].map(percent),percent(p.over_2_5),percent(p.btts),score.home+"–"+score.away+" · "+percent(score.probability_milli)];
    cells.forEach(value => row.insertCell().textContent=value);
    labelRow(row);
  }
  $("count").textContent = rows.length ? Math.min(rows.length,limit)+" de "+rows.length+" jogos" : "Sem jogos que correspondam aos filtros.";
  more.hidden = limit>=rows.length;
  list.closest(".table-wrap").hidden=!rows.length;
}

fetch(new URL("../../data/previsoes-500.json",import.meta.url)).then(r => {
  if (!r.ok) throw Error("edition download");
  return r.json();
}).then(d => {
  games=d.games;
  [...new Set(games.map(g=>g.league))].sort().forEach(x=>league.add(new Option(x,x)));
  day.min=games[0].kickoff_source_lisbon.slice(0,10);
  day.max=games.at(-1).kickoff_source_lisbon.slice(0,10);
  $("status").textContent=games.length+" jogos · Edição de "+format.format(Date.parse(d.issued_at))+" (Lisboa)";
  for (const field of [input,league,day]) field.addEventListener("input",()=>{limit=batch;render()});
  $("reset").addEventListener("click",()=>{input.value=league.value=day.value="";limit=batch;render();input.focus()});
  more.addEventListener("click",()=>{
    const firstNew=limit;
    limit+=batch;
    render();
    const row=list.rows[firstNew];
    if(row){row.tabIndex=-1;row.focus({preventScroll:true});row.scrollIntoView({block:"nearest"});}
  });
  render();
}).catch(()=>{$("status").textContent="Não foi possível carregar as projeções. Recarrega a página."});
