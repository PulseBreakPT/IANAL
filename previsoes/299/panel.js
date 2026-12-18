import {catalog} from "../../assets/catalog.js?v=1";
import {leagues, clean, matchesTeam, date, pct, labelRow} from "../../assets/games.js?v=pt-5";
import {country, linkRow} from "../../assets/fixtures.js?v=pt-6";
import {eliteBadge, marketLabel, whole} from "../../assets/insights.js?v=pt-5";
import {makeCalendar, gameDay} from "../../assets/calendar.js?v=pt-5";

const $ = id => document.getElementById(id);
const outcomes = {casa:"Casa",empate:"Empate",fora:"Fora"};
function show(d) {
  const selected = d.games.filter(g => g.selection !== null).length;
  const high = d.games.filter(g => g.insight?.confidence.tier === "alta").length;
  const elite = d.games.filter(g => g.insight?.safest.elite).length;
  $("status").textContent = (d.extensionUnavailable ? "Edição de longo prazo indisponível · " : `${d.games.length} jogos · `) + `${selected} com indicação · ${d.games.length-selected} abstenções` + (d.intelligence ? ` · ${high} de confiança alta · ${elite} elite` : "");
  $("horizon").textContent = `De ${date.format(new Date(d.games[0].kickoff_source_utc))} a ${date.format(new Date(d.games.at(-1).kickoff_source_utc))} · Edição de ${date.format(new Date(d.issued_at))} · Hora de Lisboa`;
  const query = new URLSearchParams(location.search);
  if (query.get("edicao") === "500") $("edition").value="500";
  const match = d.games.find(g => g.id === query.get("jogo"));
  if (match) $("search").value = match.teams.join(" ");
  else if (Object.hasOwn(leagues,query.get("liga"))) $("league").value = query.get("liga");
  const smart = Boolean(d.intelligence);
  document.querySelectorAll(".intel-control").forEach(label => {label.hidden = !smart;});
  if (smart && query.get("ordem") === "seguras") $("order").value = "safe";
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
      if (g.insight) {
        const safe = document.createElement("small");
        safe.className = "row-safe";
        safe.append("Mais segura · "+marketLabel(g.insight.safest.market,g)+" ",Object.assign(document.createElement("b"),{textContent:whole(g.insight.safest.p)}));
        if (g.insight.safest.elite) safe.append(eliteBadge());
        decision.append(safe);
      }
      labelRow(tr);
      linkRow(tr,g,matches);
    }
    $("count").textContent = matches.length === 1 ? "1 jogo encontrado." : matches.length ?
      `${Math.min(limit,matches.length)} de ${matches.length} jogos encontrados.` : "Sem jogos. Experimenta outra equipa ou limpa os filtros.";
    $("more").hidden = matches.length <= limit;
    $("reset").disabled = !(clean($("search").value) || $("league").value || $("filter").value ||
      $("confidence").value || $("order").value || $("edition").value || day);
    $("results").closest(".table-wrap").hidden = !matches.length;
  }
  function applyFilters(event) {
    if (event && (query.has("jogo") || query.has("liga") || query.has("ordem") || query.has("edicao"))) {
      query.delete("jogo");
      query.delete("liga");
      query.delete("ordem");
      query.delete("edicao");
      history.replaceState(null,"",location.pathname + location.hash);
    }
    const q = clean($("search").value), league = $("league").value, filter = $("filter").value;
    const tier = $("confidence").value;
    pool = d.games.filter(g => (!league || g.league === league) &&
      (!$("edition").value || ($("edition").value==="500") === Boolean(g.longRange)) &&
      (!filter || (filter === "selected") === Boolean(g.selection)) &&
      (!tier || (tier === "elite" ? g.insight?.safest.elite : g.insight?.confidence.tier === tier)) && matchesTeam(g,q));
    // Mais seguras primeiro: probabilidade ajustada da escolha mais segura, depois a data.
    if ($("order").value === "safe") pool.sort((a,b) => (b.insight?.safest.p ?? 0)-(a.insight?.safest.p ?? 0));
    day = refresh(pool,day);
    limit = 25;
    rows();
  }
  for (const [id,event] of [["search","input"],["league","change"],["filter","change"],["confidence","change"],["order","change"],["edition","change"]]) {
    $(id).addEventListener(event,applyFilters);
  }
  $("reset").addEventListener("click",event => {
    $("search").value = $("league").value = $("filter").value = $("confidence").value = $("order").value = $("edition").value = day = "";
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
catalog().then(show).catch(() => {
  $("status").textContent = (d.extensionUnavailable ? "Edição de longo prazo indisponível · " : `${d.games.length} jogos · `) + "Não foi possível carregar a edição. Recarrega a página para tentar novamente.";
});
