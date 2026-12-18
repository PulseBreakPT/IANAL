import {leagues, clean, matchesTeam, date, pct, forecasts, labelRow} from "../../assets/games.js?v=pt-4";
import {country, linkRow} from "../../assets/fixtures.js?v=pt-4";
import {makeCalendar, gameDay} from "../../assets/calendar.js?v=pt-4";

const $ = id => document.getElementById(id);
const outcomes = {casa:"Casa",empate:"Empate",fora:"Fora"};
function show(d) {
  const selected = d.games.filter(g => g.selection !== null).length;
  $("status").textContent = `${selected} com indicação · ${d.games.length-selected} abstenções`;
  $("horizon").textContent = `De ${date.format(new Date(d.games[0].kickoff_source_utc))} a ${date.format(new Date(d.games.at(-1).kickoff_source_utc))} · Edição de ${date.format(new Date(d.issued_at))} · Hora de Lisboa`;
  const query = new URLSearchParams(location.search);
  const match = d.games.find(g => g.id === query.get("jogo"));
  if (match) $("search").value = match.teams.join(" ");
  else if (Object.hasOwn(leagues,query.get("liga"))) $("league").value = query.get("liga");
  let limit = 25, day = "", pool = [];
  const refresh = makeCalendar($("dates"),date => {
    day = date;
    limit = 25;
    rows();
  });

  function rows() {
    const matches = day ? pool.filter(g => gameDay(g)===day) : pool;
    $("results").replaceChildren();
    for (const g of matches.slice(0,limit)) {
      const tr = $("results").insertRow();
      const p = [...g["1x2_milli"],g.over_2_5_milli,g.btts_milli].map(x => pct.format(x/1000));
      for (const value of [date.format(new Date(g.kickoff_source_utc)),g.teams.join(" – "),leagues[g.league],...p]) {
        tr.insertCell().textContent = value;
      }
      tr.cells[2].prepend(country(g.league));
      const decision = tr.insertCell();
      const tag = document.createElement("strong");
      tag.className = g.selection ? "tag positive" : "tag abstention";
      tag.textContent = g.selection ? outcomes[g.selection] : "Abstenção";
      decision.append(tag);
      if (!g.selection) decision.append(g.reasons.join(" · "));
      labelRow(tr);
      linkRow(tr,g,matches);
    }
    $("count").textContent = matches.length === 1 ? "1 jogo encontrado." : matches.length ?
      `${Math.min(limit,matches.length)} de ${matches.length} jogos encontrados.` : "Sem jogos. Experimenta outra equipa ou limpa os filtros.";
    $("more").hidden = matches.length <= limit;
    $("reset").disabled = !(clean($("search").value) || $("league").value || $("filter").value || day);
    $("results").closest(".table-wrap").hidden = !matches.length;
  }
  function applyFilters(event) {
    if (event && (query.has("jogo") || query.has("liga"))) {
      query.delete("jogo");
      query.delete("liga");
      history.replaceState(null,"",location.pathname + location.hash);
    }
    const q = clean($("search").value), league = $("league").value, filter = $("filter").value;
    pool = d.games.filter(g => (!league || g.league === league) &&
      (!filter || (filter === "selected") === Boolean(g.selection)) && matchesTeam(g,q));
    day = refresh(pool,day);
    limit = 25;
    rows();
  }
  for (const [id,event] of [["search","input"],["league","change"],["filter","change"]]) {
    $(id).addEventListener(event,applyFilters);
  }
  $("reset").addEventListener("click",event => {
    $("search").value = $("league").value = $("filter").value = day = "";
    applyFilters(event);
    $("search").focus();
  });
  $("more").addEventListener("click",() => {
    const start = limit;
    limit += 25;
    rows();
    const first = $("results").rows[start];
    if (first) first.querySelector(".open-match").focus({preventScroll:true});
  });
  $("panel").hidden = false;
  applyFilters();
  if (location.hash === "#panel") $("panel").scrollIntoView({behavior:"instant"});
}
forecasts().then(show).catch(() => {
  $("status").textContent = "Não foi possível carregar a edição. Recarrega a página para tentar novamente.";
});
