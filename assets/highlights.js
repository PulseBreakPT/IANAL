import {gameURL, leagues} from "./games.js?v=pt-5";
import {country, linkGame, teamList} from "./fixtures.js?v=pt-5";
import {confidenceChip, eliteBadge, el, marketGroup, marketLabel, outcomeLabel, whole} from "./insights.js?v=pt-5";

const lisbon = options => new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",...options});
const day = lisbon({weekday:"short",day:"numeric",month:"short"});
const hour = lisbon({hour:"2-digit",minute:"2-digit"});
function when(game) {
  const date = new Date(game.kickoff_source_utc);
  const text = day.format(date).replace(/\./g,"");
  return game.league === "pt.1" ? text+" · "+hour.format(date) : text;
}

function pick(game,rank,group) {
  const safe = game.insight.safest, info = game.insight.confidence;
  const card = el("article","pick"+(rank <= 3 ? " podium-"+rank : "")+(safe.elite ? " is-elite" : ""));
  card.dataset.testid = "safe-pick-"+rank;
  const link = el("a","pick-link");
  link.href = gameURL(game);
  link.setAttribute("aria-label",`${rank}.ª escolha · ${game.teams.join(" × ")} · ${marketLabel(safe.market,game)} · ${whole(safe.p)}${safe.elite ? " · Elite" : ""}`);
  const meta = el("span","pick-meta");
  meta.append(country(game.league),leagues[game.league],el("time","",when(game)));
  const market = el("span","pick-market");
  market.append(el("small","",marketGroup(safe.market)),el("strong","",marketLabel(safe.market,game)));
  const value = el("span","pick-value");
  value.append(el("b","",whole(safe.p)),el("small","","probabilidade"));
  const bar = el("i","pick-bar");
  bar.setAttribute("aria-hidden","true");
  bar.style.setProperty("--p",safe.p*100+"%");
  const foot = el("span","pick-foot");
  foot.append(el("small","","Resultado final: "+outcomeLabel(info.outcome,game)),confidenceChip(game,"pick-"+rank));
  const head = el("span","pick-head");
  head.append(el("span","pick-rank",String(rank).padStart(2,"0")),meta);
  if (safe.elite) (rank <= 3 ? head : market).append(eliteBadge());
  link.append(head,teamList(game),market,value,bar,foot);
  linkGame(link,game,group);
  card.append(link);
  return card;
}

function truth(validation) {
  const set = (id,text) => { document.getElementById(id).textContent = text; };
  set("truth-1x2",whole(validation.models.consenso.accuracy));
  set("truth-1x2-n",`Consenso de três modelos em ${validation.sample} jogos`);
  set("truth-high",whole(validation.tiers.alta.rate));
  set("truth-high-n",`${validation.tiers.alta.hits} de ${validation.tiers.alta.n} jogos de confiança alta`);
  set("truth-safe",whole(validation.safest.rate));
  set("truth-safe-n",`${validation.safest.hits} de ${validation.safest.n} escolhas mais seguras`);
  set("truth-elite",whole(validation.elite.rate));
  set("truth-elite-n",`${validation.elite.hits} de ${validation.elite.n} escolhas com 90% ou mais`);
}

export function setupHighlights(data) {
  const validation = data.intelligence?.validation;
  if (!validation) return;
  const byId = new Map(data.games.map(g=>[g.id,g]));
  const ranked = data.intelligence.ranking.map(id=>byId.get(id)).filter(Boolean);
  document.getElementById("podium").replaceChildren(...ranked.slice(0,3).map((g,i)=>pick(g,i+1,ranked)));
  document.getElementById("pick-list").replaceChildren(...ranked.slice(3).map((g,i)=>pick(g,i+4,ranked)));
  truth(validation);
  document.getElementById("seguras").hidden = false;
}
