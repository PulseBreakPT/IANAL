import {teams} from "./clubs.js";
import {icon, layer} from "./games.js?v=pt-5";

const percent = new Intl.NumberFormat("pt-PT",{style:"percent",maximumFractionDigits:0});
const precise = new Intl.NumberFormat("pt-PT",{style:"percent",maximumFractionDigits:1});
const goals = new Intl.NumberFormat("pt-PT",{minimumFractionDigits:2,maximumFractionDigits:2});
const decimal = new Intl.NumberFormat("pt-PT",{maximumFractionDigits:1});
export const whole = p => percent.format(p);
export const tierNames = {alta:"alta",media:"média",baixa:"baixa"};

export function el(type,className,text) {
  const node = document.createElement(type);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
export const short = name => teams[name]?.[0] || name;

export function marketLabel(key,game) {
  const [home,away] = game.teams.map(short);
  return {"1":home+" vence","X":"Empate","2":away+" vence","1X":home+" ou empate","X2":"Empate ou "+away,
    "12":"Sem empate","+1.5":"Mais de 1,5 golos","-1.5":"Menos de 1,5 golos","+2.5":"Mais de 2,5 golos",
    "-2.5":"Menos de 2,5 golos","+3.5":"Mais de 3,5 golos","-3.5":"Menos de 3,5 golos",
    btts:"Ambas marcam: sim",no_btts:"Ambas marcam: não"}[key];
}
export function marketGroup(key) {
  if (/^[12X]$/.test(key)) return "Resultado final";
  if (/^[12X]{2}$/.test(key)) return "Dupla hipótese";
  return key.includes("btts") ? "Ambas marcam" : "Total de golos";
}
export function outcomeLabel(outcome,game) {
  const [home,away] = game.teams.map(short);
  return {casa:home+" vence",empate:"Empate",fora:away+" vence"}[outcome];
}

export function confidenceChip(game,context) {
  const info = game.insight?.confidence;
  if (!info) return null;
  const chip = el("span","confidence "+info.tier);
  chip.dataset.testid = context+"-confidence-"+game.id;
  chip.title = `Acerto estimado de ${whole(info.p)} para «${outcomeLabel(info.outcome,game)}»`;
  const pips = el("i","pips");
  pips.setAttribute("aria-hidden","true");
  pips.append(el("i"),el("i"),el("i"));
  chip.append(pips,el("span","","Confiança "+tierNames[info.tier]));
  return chip;
}

export function eliteBadge() {
  const badge = el("span","elite","Elite");
  badge.insertAdjacentHTML("afterbegin",icon("spark"));
  badge.title = `Escolha mais segura com probabilidade ajustada de ${whole(layer?.method.elite ?? .9)} ou mais`;
  return badge;
}

function poisson(rate,n) {
  const out = [];
  let p = Math.exp(-rate);
  for (let k=0; k<n; k++) { out.push(p); p *= rate/(k+1); }
  return out;
}

const arc = "M10 64a54 54 0 0 1 108 0";
function point(t,r) {
  const angle = Math.PI*(1-t);
  return [64+r*Math.cos(angle),64-r*Math.sin(angle)].map(v=>v.toFixed(2));
}
function gauge(p,limits) {
  const ticks = limits.map(t => {
    const [x1,y1] = point(t,46), [x2,y2] = point(t,62);
    return `<path class="gauge-tick" d="M${x1} ${y1}L${x2} ${y2}"/>`;
  }).join("");
  return `<svg class="gauge" viewBox="0 0 128 70" aria-hidden="true"><path class="gauge-track" d="${arc}" pathLength="100"/>`+
    `<path class="gauge-fill" d="${arc}" pathLength="100" stroke-dasharray="${(p*100).toFixed(1)} 100"/>${ticks}</svg>`;
}

function meter(game) {
  const c = game.insight.confidence;
  const block = el("div","intel-meter "+c.tier);
  block.dataset.testid = "confidence-meter";
  const dial = el("div","dial");
  dial.innerHTML = gauge(c.p,layer ? [layer.method.tiers.media,layer.method.tiers.alta] : []);
  const value = el("div","dial-value");
  value.append(el("b","",whole(c.p)),el("small","","acerto estimado"));
  dial.append(value);
  const copy = el("div","meter-copy");
  copy.append(el("span","kicker","Resultado previsto"),el("strong","meter-pick",outcomeLabel(c.outcome,game)),confidenceChip(game,"meter"));
  const stats = layer?.validation.tiers[c.tier];
  if (stats) copy.append(el("p","meter-proof",
    `No histórico, ${stats.hits} de ${stats.n} previsões com confiança ${tierNames[c.tier]} acertaram (${whole(stats.rate)}).`));
  block.append(dial,copy);
  return block;
}

function safeBlock(game) {
  const pick = game.insight.safest;
  const block = el("div","intel-safe"+(pick.elite ? " is-elite" : ""));
  block.dataset.testid = "safest-pick";
  block.innerHTML = icon("shield");
  const text = el("div","");
  const kicker = el("span","kicker","Escolha mais segura · "+marketGroup(pick.market));
  text.append(kicker,el("strong","",marketLabel(pick.market,game)));
  const proof = pick.elite ? layer?.validation.elite : layer?.validation.safest;
  if (proof) text.append(el("small","safe-proof",
    pick.elite ? `Elite: no histórico, ${proof.hits} de ${proof.n} escolhas deste nível acertaram.`
               : `No histórico, ${proof.hits} de ${proof.n} escolhas mais seguras acertaram (${whole(proof.rate)}).`));
  const value = el("b","safe-value",whole(pick.p));
  value.title = "Probabilidade do modelo "+precise.format(pick.model_p)+", ajustada para "+precise.format(pick.p);
  block.append(text,value);
  if (pick.elite) block.prepend(eliteBadge());
  return block;
}

function expected(game,rates) {
  const [home,away] = rates;
  const block = el("div","xg");
  block.dataset.testid = "expected-goals-rate";
  block.append(el("span","kicker","Golos esperados"));
  const row = el("div","xg-row");
  const max = Math.max(home,away,1.6);
  [home,away].forEach((rate,i) => {
    const side = el("div","xg-side");
    side.style.setProperty("--p",rate/max*100+"%");
    const track = el("i","xg-track");
    track.setAttribute("aria-hidden","true");
    side.append(el("span","",short(game.teams[i])),el("b","",goals.format(rate)),track);
    row.append(side);
  });
  block.append(row,el("small","xg-total","Total esperado · "+goals.format(home+away)+" golos"));
  return block;
}

function scores(game,rates) {
  const [home,away] = rates;
  const P = poisson(home,6), Q = poisson(away,6);
  const cells = P.flatMap((p,i)=>Q.map((q,j)=>({i,j,v:p*q})));
  const top = game.longRange ? game.longRange.scores.map(s=>({i:s.home,j:s.away,v:s.probability_milli/1000})) :
    [...cells].sort((x,y)=>y.v-x.v).slice(0,3);
  const max = Math.max(...cells.map(c=>c.v));
  const wrap = el("div","scores");
  wrap.dataset.testid = "exact-score-matrix";
  const [h,a] = game.teams.map(short);
  const list = el("ol","top-scores");
  list.setAttribute("aria-label","Três resultados exatos mais prováveis");
  for (const t of top) {
    const item = el("li");
    item.append(el("b","",t.i+"–"+t.j),el("span","",precise.format(t.v)));
    list.append(item);
  }
  wrap.append(el("span","kicker","Resultados exatos mais prováveis"),list,
    el("p","axis-note",`Linhas: golos de ${h} · Colunas: golos de ${a}`));
  const table = el("table","score-grid");
  table.setAttribute("aria-label","Probabilidade de cada resultado exato até 5 golos");
  const head = table.createTHead().insertRow();
  const corner = el("th","","");
  corner.setAttribute("aria-label",h+" / "+a);
  head.append(corner);
  for (let j=0; j<6; j++) {
    const th = el("th","",String(j));
    th.scope = "col";
    head.append(th);
  }
  const body = table.createTBody();
  P.forEach((p,i) => {
    const row = body.insertRow();
    const th = el("th","",String(i));
    th.scope = "row";
    row.append(th);
    Q.forEach((q,j) => {
      const v = p*q, cell = row.insertCell(), rank = top.findIndex(t=>t.i===i && t.j===j);
      cell.style.setProperty("--heat",(v/max).toFixed(3));
      cell.textContent = v >= .005 ? whole(v) : "·";
      if (v/max > .55) cell.classList.add("hot");
      if (rank >= 0) {
        cell.classList.add("top");
        cell.dataset.rank = rank+1;
      }
      cell.title = `${i}–${j} · ${precise.format(v)}`;
    });
  });
  const rest = 1-cells.reduce((sum,c)=>sum+c.v,0);
  wrap.append(table,el("small","muted","Uma equipa com 6 ou mais golos · "+precise.format(Math.max(0,rest))));
  return wrap;
}

function ladder(game) {
  const m = game.insight.markets_milli, safe = game.insight.safest.market;
  const p = key => m[key]/1000;
  const wrap = el("div","ladder");
  wrap.dataset.testid = "market-probability-ladder";
  wrap.append(el("span","kicker","Dupla hipótese"));
  const tiles = el("div","dc-tiles");
  for (const key of ["1X","12","X2"]) {
    const tile = el("div","dc-tile"+(key===safe ? " safest" : ""));
    tile.style.setProperty("--p",p(key)*100+"%");
    tile.append(el("small","",marketLabel(key,game)),el("b","",whole(p(key))));
    tiles.append(tile);
  }
  wrap.append(tiles,el("span","kicker","Golos e ambas marcam"));
  for (const [title,yes,no,yesName,noName] of [
    ["1,5 golos","+1.5","-1.5","Mais","Menos"],["2,5 golos","+2.5","-2.5","Mais","Menos"],
    ["3,5 golos","+3.5","-3.5","Mais","Menos"],["Ambas marcam","btts","no_btts","Sim","Não"]
  ]) {
    const row = el("div","split");
    row.style.setProperty("--p",p(yes)*100+"%");
    const track = el("i","split-track");
    track.setAttribute("aria-hidden","true");
    const left = el("span","split-yes"+(safe===yes ? " safest" : ""),yesName+" "+whole(p(yes)));
    const right = el("span","split-no"+(safe===no ? " safest" : ""),noName+" "+whole(p(no)));
    row.append(el("span","split-title",title),left,track,right);
    wrap.append(row);
  }
  const [h,a] = game.teams.map(short);
  wrap.append(el("p","clean-sheets",`Sem sofrer golos · ${h} ${whole(m.clean_home/1000)} · ${a} ${whole(m.clean_away/1000)}`));
  return wrap;
}

function reliability(game) {
  const {factors:f,days} = game.insight;
  const block = el("div","reliability-block");
  block.dataset.testid = "confidence-factors";
  block.append(el("span","kicker","Porque esta confiança"));
  const list = el("ul","factors");
  for (const [name,factor,detail,info] of [
    ["Horizonte",f.horizonte,decimal.format(days)+(days < 1.05 ? " dia" : " dias"),"Quanto mais longe o jogo, menos peso tem a previsão."],
    ["Acordo entre modelos",f.modelos,whole(f.modelos),"Poisson, Elo-Davidson e Dixon–Coles apontam no mesmo sentido?"],
    ["Histórico recente",f.historico,f.historico < 1 ? "Curto" : "Completo","Pelo menos cinco jogos de cada equipa na época."]
  ]) {
    const item = el("li","factor");
    item.style.setProperty("--f",factor*100+"%");
    const track = el("i","factor-track");
    track.setAttribute("aria-hidden","true");
    item.append(el("span","",name),el("b","",detail),track,el("small","",info));
    list.append(item);
  }
  block.append(list);
  return block;
}

const note = () => el("p","intel-note",
  "Os valores 1X2, mais de 2,5 golos e ambas marcam vêm da edição congelada. Os outros mercados e os resultados exatos derivam dos golos esperados que reproduzem esses valores. A confiança encolhe a probabilidade quando o jogo está distante, os modelos divergem ou falta histórico. Nenhum modelo garante o resultado.");

export const summaryParts = game => game.insight ? [meter(game),safeBlock(game)] : [];
export const goalParts = game => {
  const rates=game.insight?.rates || game.longRange?.rates;
  return rates ? [expected(game,rates),scores(game,rates),...(game.insight ? [ladder(game)] : [])] : [];
};
export const methodParts = game => game.insight ? [reliability(game),note()] : [];
