import {teams} from "./clubs.js";
import {root, forecasts, gameURL, leagues, pct, icon, saveButton} from "./games.js?v=pt-5";
import {confidenceChip, eliteBadge, goalParts, methodParts, outcomeLabel, summaryParts} from "./insights.js?v=pt-6";

const lisbon = options => new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon", ...options});
const day = lisbon({day:"numeric",month:"long"});
const kickoff = lisbon({hour:"2-digit",minute:"2-digit"});
const weekday = lisbon({weekday:"short"});
const outcomes = ["casa","empate","fora"];
const labels = ["Casa","Empate","Fora"];
export const milli = value => pct.format(value/1000);

export function element(type, className, text) {
  const node = document.createElement(type);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const countryByCompetition = new Map([
  ["LaLiga","es"],["LaLiga 2","es"],["Brasileirão Série A","br"],["Serie A","it"],["Serie B","it"],
  ["Ligue 1","fr"],["Ligue 2","fr"],["Primera División Argentina","ar"],["Eredivisie","nl"],
  ["Primera A Colômbia","co"],["Jupiler Pro League","be"],["Süper Lig","tr"],["Saudi Pro League","sa"],
  ["Liga MX","mx"],["J1 League","jp"],["K League 1","kr"],["Eliteserien","no"],["Allsvenskan","se"]
]);
const legacyFlag = new Map([["pt.1","pt"],["pl","en"],["bl1","de"],["bl2","de"],["bl3","de"],
  ["scope-liga-portugal-2","pt"],["scope-championship","en"]]);

export function country(league, competitionLabel) {
  const code = legacyFlag.get(league);
  if (code) {
    const flag = element("i","flag flag-" + code);
    flag.setAttribute("aria-hidden","true");
    return flag;
  }
  const countryCode = countryByCompetition.get(competitionLabel) || (league === "nl.1" ? "nl" : "");
  if (!countryCode) return document.createTextNode("");
  const flag = element("img","flag");
  flag.alt = "";
  flag.setAttribute("aria-hidden","true");
  flag.loading = "lazy";
  flag.decoding = "async";
  flag.src = new URL("assets/flags/"+countryCode+".svg",root).href;
  return flag;
}

function team(name,full) {
  const initials = name.replace(/\b(FC|AFC|SC|VfL|SV|TSG|CF|AC|CD|FSV|1)\b\.?/gi,"")
    .trim().split(/[\s-]+/).filter(Boolean);
  const monogram = initials.length > 1 ? initials.map(word => word[0]).join("") : initials[0] || name;
  const [label,code,tone] = teams[name] || [name,monogram.slice(0,3).toUpperCase(),"neutral"];
  const side = element("span","team");
  const mark = element("span","shield "+tone,code);
  mark.setAttribute("aria-hidden","true");
  side.append(mark,element("strong","",full || label));
  side.title = name;
  return side;
}
export function teamList(game,fullNames=[]) {
  const duo = element("span","team-list");
  game.teams.forEach((name,index)=>duo.append(team(name,fullNames[index])));
  return duo;
}

export function comparisonURL(first,second) {
  const url = new URL("./",root);
  if (first) url.searchParams.set("jogoA",first.id);
  if (second) url.searchParams.set("jogoB",second.id);
  url.hash = "comparar";
  return url.href;
}
function pair(game) {
  const wrap = element("div","teams");
  const vs = element("span","versus","vs");
  const when = new Date(game.kickoff_source_utc);
  if (game.league === "pt.1") {
    vs.textContent = kickoff.format(when);
    vs.classList.add("time-slot");
  }
  wrap.append(team(game.teams[0]),vs,team(game.teams[1]));
  return wrap;
}

// Percentagens inteiras que somam sempre 100, pelo método dos maiores restos.
export function percents(values) {
  const raw = values.map(v=>v/10), parts = raw.map(Math.floor);
  const order = [0,1,2].sort((a,b)=>(raw[b]-parts[b])-(raw[a]-parts[a]));
  for (const k of order.slice(0,100-parts.reduce((sum,n)=>sum+n,0))) parts[k]++;
  return parts;
}
const leader = values => values.indexOf(Math.max(...values));
function probabilities(game,rounded) {
  const chart = element("div","odds-plot");
  const legend = element("div","distribution");
  const bar = element("div","ratio");
  bar.setAttribute("aria-hidden","true");
  const values = game["1x2_milli"], top = leader(values), whole = percents(values);
  values.forEach((value,i) => {
    const item = element("span",i === top ? "is-top" : "",labels[i]);
    item.append(element("b","",rounded ? pct.format(whole[i]/100) : milli(value)));
    legend.append(item);
    const segment = document.createElement("i");
    segment.style.flexGrow = String(value);
    if (i === top) segment.className = "is-top";
    bar.append(segment);
  });
  chart.append(legend,bar);
  return chart;
}
// Um só resultado previsto por jogo, com o nível de confiança ao lado.
function prediction(game) {
  const info = game.insight?.confidence;
  if (!info) return decision(game);
  const box = element("span","forecast-pick");
  box.append(element("small","","Previsão"),element("strong","",outcomeLabel(info.outcome,game)),confidenceChip(game,"card"));
  if (game.insight.safest.elite) box.append(eliteBadge());
  return box;
}
function decision(game) {
  const choice = labels[outcomes.indexOf(game.selection)];
  return element("strong",choice ? "verdict picked" : "verdict",
    choice ? "Indicação · "+choice : "Sem indicação");
}
export function gameCard(game, group) {
  const card = element("article","game");
  const top = element("div","game-top");
  const when = new Date(game.kickoff_source_utc);
  const meta = element("span","game-date");
  meta.innerHTML = icon("calendar");
  const name = weekday.format(when).replace(".","");
  meta.append(name[0].toLocaleUpperCase("pt-PT")+name.slice(1)+" · "+day.format(when));
  if (game.league==="pt.1") meta.append(element("time","list-time",kickoff.format(when)));
  top.append(meta,saveButton(game.id,game.teams.join(" × ")));
  const link = element("a","game-link");
  link.href = gameURL(game);
  link.setAttribute("aria-label",game.teams.join(" × ")+" · Abrir análise");
  const description = "odds-"+game.id.replace("/","-");
  link.setAttribute("aria-describedby",description);
  const foot = element("div","game-action");
  const open = element("span","go","Análise");
  open.insertAdjacentHTML("beforeend",icon("arrow"));
  foot.append(prediction(game),open);
  const plot = probabilities(game,true);
  plot.id = description;
  link.append(pair(game),plot,foot);
  linkGame(link,game,group);
  card.append(top,link);
  return card;
}

export function linkRow(row, game, group) {
  const name = row.cells[1];
  const trigger = element("a","open-match");
  trigger.setAttribute("aria-label",name.textContent);
  trigger.append(teamList(game,name.textContent.split(" – ")));
  const url = new URL(gameURL(game));
  if (game.roundForecast) url.searchParams.set("edicao","30");
  trigger.href = url.href;
  trigger.insertAdjacentHTML("beforeend",icon("next"));
  linkGame(trigger,game,group);
  name.replaceChildren(saveButton(game.id,game.teams.join(" × ")),trigger);
  const values = [...game["1x2_milli"],game.over_2_5_milli,game.btts_milli];
  values.forEach((value,i) => {
    const cell = row.cells[row.cells.length-6+i];
    cell.classList.add("probability",i<3 ? outcomes[i] : "goals");
    cell.style.setProperty("--p",value/10+"%");
    if (i === leader(game["1x2_milli"])) cell.classList.add("peak");
  });
  const chip = confidenceChip(game,"row");
  if (chip) row.cells[row.cells.length-1].append(chip);
}

export function linkGame(link,game,group) {
  link.setAttribute("aria-haspopup","dialog");
  link.addEventListener("click",event => {
    if (event.ctrlKey || event.shiftKey || event.altKey || event.metaKey || event.button !== 0) return;
    if (typeof HTMLDialogElement === "undefined") return;
    event.preventDefault();
    openGame(game,group,link);
  });
}

let comparisons;
function portugal() {
  if (!comparisons) {
    comparisons = Promise.all([
      forecasts(),
      fetch(new URL("data/forecast-2026-27-j15.json",root)).then(r => {
        if (!r.ok) throw Error();
        return r.json();
      })
    ]).then(([edition,pt]) => {
      if (edition.portugal_snapshot_digest !== pt.digest || pt.model !== "poisson_independente") throw Error();
      return new Map(pt.games.map(g => ["pt.1/"+g.id,g]));
    }).catch(error => {comparisons=null; throw error;});
  }
  return comparisons;
}

// A mesma distribuição dos restos usada na edição para que cada linha some 100%.
function normalized(values) {
  const raw = outcomes.map(key=>values[key]*1000);
  const parts = raw.map(Math.floor);
  const remaining = 1000-parts.reduce((sum,n)=>sum+n,0);
  const order = [0,1,2].sort((a,b)=>(raw[b]-parts[b])-(raw[a]-parts[a]));
  for (const k of order.slice(0,remaining)) parts[k]++;
  return parts;
}

async function modelBreakdown(container,game) {
  try {
    const pt = (await portugal()).get(game.id);
    if (!pt || pt.home !== game.teams[0] || pt.away !== game.teams[1]) throw Error();
    const primary = normalized(pt.probabilities["1x2"]);
    if (primary.some((v,i)=>v!==game["1x2_milli"][i])) throw Error();
    const matrix = element("table","model-matrix");
    matrix.innerHTML = "<caption>Probabilidades por modelo</caption><thead><tr><th scope='col'>Modelo</th><th scope='col'>Casa</th><th scope='col'>Empate</th><th scope='col'>Fora</th></tr></thead>";
    const rows = matrix.createTBody();
    const models = [pt.probabilities["1x2"],pt.comparators_1x2.elo_davidson,pt.comparators_1x2.dixon_coles];
    const consensus = Object.fromEntries(outcomes.map(k=>[k,models.reduce((sum,m)=>sum+m[k],0)/3]));
    for (const [name,values] of [
      ["Poisson",primary],
      ["Elo-Davidson",normalized(pt.comparators_1x2.elo_davidson)],
      ["Dixon–Coles",normalized(pt.comparators_1x2.dixon_coles)],
      ["Consenso",normalized(consensus)]
    ]) {
      const row = rows.insertRow();
      if (name === "Consenso") row.className = "consensus-row";
      const model = element("th","",name);
      model.scope = "row";
      row.append(model);
      const max = Math.max(...values);
      for (const value of values) {
        const cell = row.insertCell();
        cell.textContent = milli(value);
        if (value === max) cell.className = "peak";
      }
    }
    const spread = new Intl.NumberFormat("pt-PT",{maximumFractionDigits:1}).format(pt.primary_outcome_spread*100);
    const outcome = ["a vitória da equipa da casa","o empate","a vitória da equipa visitante"][primary.indexOf(Math.max(...primary))];
    container.replaceChildren(matrix,element("p","muted",
      "No modelo de referência, Poisson independente, o desfecho mais provável é "+outcome+". Para esse desfecho, a diferença entre a previsão mais alta e a mais baixa é de "+spread+" pontos percentuais. O consenso é a média dos três modelos e teve o menor log loss no arquivo histórico."));
  } catch {
    container.replaceChildren(element("p","muted","A comparação entre modelos está indisponível nesta edição."));
  }
}

function goals(label,value) {
  const block = element("div","goal");
  const bar = element("div","goal-track");
  bar.style.setProperty("--p",value/10+"%");
  block.append(element("span","",label),element("b","",milli(value)),bar);
  return block;
}

let activeTab = "resumo";
function sheetTabs(sections) {
  const wrap = element("div","sheet-tabs");
  const list = element("div","tab-list");
  list.setAttribute("role","tablist");
  list.setAttribute("aria-label","Secções da análise");
  const tabs = [], panels = [];
  if (!sections.some(([key])=>key===activeTab)) activeTab = sections[0][0];
  function select(key,focus) {
    activeTab = key;
    sections.forEach(([name],i) => {
      const on = name === key;
      tabs[i].setAttribute("aria-selected",String(on));
      tabs[i].tabIndex = on ? 0 : -1;
      panels[i].hidden = !on;
      if (on && focus) tabs[i].focus();
    });
  }
  for (const [key,label,parts] of sections) {
    const [main,rest=""] = label.split(" e ");
    const tab = element("button","tab",main);
    if (rest) tab.append(element("span","tab-more"," e "+rest));
    tab.type = "button";
    tab.id = "tab-"+key;
    tab.dataset.testid = "sheet-tab-"+key;
    tab.setAttribute("role","tab");
    tab.setAttribute("aria-controls","panel-"+key);
    tab.addEventListener("click",()=>select(key));
    const panel = element("div","tab-panel");
    panel.id = "panel-"+key;
    panel.dataset.testid = "sheet-panel-"+key;
    panel.setAttribute("role","tabpanel");
    panel.setAttribute("aria-labelledby",tab.id);
    panel.append(...parts);
    tabs.push(tab);
    panels.push(panel);
    list.append(tab);
  }
  list.addEventListener("keydown",event => {
    const step = {ArrowRight:1,ArrowLeft:-1}[event.key];
    if (!step) return;
    event.stopPropagation();
    event.preventDefault();
    const i = sections.findIndex(([key])=>key===activeTab);
    select(sections[(i+step+sections.length)%sections.length][0],true);
  });
  wrap.append(list,...panels);
  select(activeTab);
  return wrap;
}

function openGame(game,group,opener) {
  const dialog = element("dialog","match-sheet");
  dialog.setAttribute("aria-labelledby","match-title");
  dialog.innerHTML = `
    <div class="sheet-top">
      <span class="competition"></span>
      <a class="round compare-link" title="Comparar este jogo" aria-label="Comparar este jogo">${icon("compare")}<span>Comparar</span></a>
      <button class="round dismiss" type="button" aria-label="Fechar ficha" autofocus>${icon("close")}</button>
    </div>
    <div class="sheet-body">
      <h2 class="sr-only" id="match-title" aria-live="polite"></h2>
      <div class="sheet-content"></div>
    </div>
    <div class="sheet-bottom">
      <button class="round previous" type="button" aria-label="Jogo anterior">${icon("prev")}</button>
      <span class="position"></span>
      <button class="round following" type="button" aria-label="Jogo seguinte">${icon("next")}</button>
      <a class="text-link">Ver na lista ${icon("arrow")}</a>
    </div>`;
  const find = selector => dialog.querySelector(selector);
  const prev = find(".previous"), next = find(".following"), close = find(".dismiss");
  const body = find(".sheet-content");
  let index = group.indexOf(game);
  function paint() {
    const current = group[index];
    const title = current.teams.join(" × ");
    const date = new Date(current.kickoff_source_utc);
    const isPT = current.league === "pt.1";
    const round = current.roundForecast;
    find("#match-title").textContent = title;
    find(".competition").replaceChildren(country(current.league,current.competitionLabel),current.competitionLabel ?? leagues[current.league]);
    find(".sheet-top .save")?.remove();
    close.before(saveButton(current.id,title));
    const match = element("div","lineup");
    const calendar = lisbon({weekday:"long", day:"numeric",month:"long",year:"numeric"});
    match.append(element("p","match-date",calendar.format(date)),pair(current));
    if (isPT) match.append(element("small","","Hora de Lisboa"));
    if (current.longRange) match.append(element("small","",kickoff.format(date)+" · Lisboa · Horário provisório"));
    const reading = element("div","reading");
    const titleRow = element("div","reading-title");
    titleRow.append(element("h3","","Probabilidades 1X2"),decision(current));
    reading.append(titleRow,probabilities(current));
    if (!current.selection) {
      const reason = element("div","explanation");
      reason.innerHTML = icon("info");
      reason.append(element("p","",current.reasons.join(". ")+"."));
      reading.append(reason);
    }
    if (current.hasRoundForecast) {
      const newer = element("a","source-link","Ver a previsão da ronda das 30 ligas");
      const url = new URL(gameURL(current));
      url.searchParams.set("edicao","30");
      newer.href=url.href;
      newer.addEventListener("click",leave);
      reading.append(newer);
    }
    const method = [...methodParts(current)];
    if (round) {
      method.push(element("p","intel-note",round.kind+". Previsão emitida a "+calendar.format(new Date(round.issuedAt))+
        ". Probabilidades aos 90 minutos. Não é uma indicação de aposta."));
      const provenance=element("a","source-link","Consultar fonte desta previsão");
      provenance.href=round.source;
      method.push(provenance);
    }
    if (current.longRange) method.push(element("p","intel-note","Edição de "+calendar.format(new Date(current.longRange.issuedAt))+". Poisson independente, sem onzes, lesões, xG ou odds. Não tem avaliação de confiança nem indicação de aposta."));
    if (isPT && !round) {
      const models = element("div","model-comparison","A comparar os três modelos…");
      method.unshift(models);
      modelBreakdown(models,current);
    }
    const source = element("a","source-link","Edição pré-jogo · Fontes e limites");
    source.href = new URL((isPT ? "previsoes/" : "previsoes/299/")+"#fontes",root);
    source.addEventListener("click",leave);
    method.push(source);
    const goalsTab = goalParts(current);
    if (current.longRange || !goalsTab.length) {
      const markets = element("div","goal-grid");
      markets.append(goals("Mais de 2,5 golos",current.over_2_5_milli),goals("Ambas marcam",current.btts_milli));
      goalsTab.push(markets);
    }
    if (round?.scores.length) {
      const block=element("div","scores");
      const list=element("ol","top-scores");
      for (const score of round.scores) {
        const li=element("li");
        li.append(element("b","",score.home+"–"+score.away),element("span","",milli(score.probability_milli)));
        list.append(li);
      }
      block.append(element("span","kicker","Resultados exatos mais prováveis"),list);
      goalsTab.push(block);
    }
    body.replaceChildren(match,sheetTabs([
      ["resumo","Resumo",[...summaryParts(current),reading]],
      ["golos","Golos e mercados",goalsTab],
      ["metodo","Modelos e método",method]
    ]));
    find(".sheet-body").scrollTop = 0;
    find(".position").textContent = `${index+1} / ${group.length}`;
    prev.disabled = index === 0;
    next.disabled = index === group.length-1;
    const self = new URL(gameURL(current));
    if (round) self.searchParams.set("edicao","30");
    find(".text-link").href = self.href;
    find(".compare-link").href = comparisonURL(current);
    find(".sheet-bottom").classList.toggle("single",group.length === 1);
  }
  function move(delta) {
    if (!group[index+delta]) return;
    index += delta;
    const active = document.activeElement;
    paint();
    if (!active || active.disabled || !active.isConnected) (delta === 1 ? prev : next).focus();
  }
  prev.addEventListener("click",()=>move(-1));
  next.addEventListener("click",()=>move(1));
  dialog.addEventListener("keydown",event => {
    if (event.ctrlKey || event.altKey || event.metaKey) return;
    if (event.key === "ArrowRight") move(1);
    if (event.key === "ArrowLeft") move(-1);
  });
  close.addEventListener("click",()=>dialog.close());
  function leave() {
    dialog.close();
    document.querySelector("#directory[open]")?.close();
  }
  find(".text-link").addEventListener("click",leave);
  find(".compare-link").addEventListener("click",leave);
  dialog.addEventListener("click",event => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener("close",()=>{
    dialog.remove();
    const target = opener.isConnected ? opener : document.querySelector("#directory[open] #close");
    target?.focus({preventScroll:true});
  });
  document.body.append(dialog);
  paint();
  dialog.showModal();
}
