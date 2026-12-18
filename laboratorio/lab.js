import {drawModels, drawBins} from "./graphs.js";
import { labelRow } from "../assets/games.js?v=pt-5";
const $ = id => document.getElementById(id);
const names = {frequencia:"Frequência", elo_davidson:"Elo-Davidson",
  poisson_independente:"Poisson independente", dixon_coles:"Dixon–Coles"};
const marketNames = {"1x2/casa":"Casa", "1x2/empate":"Empate", "1x2/fora":"Fora",
  over_2_5:"Mais de 2,5 golos", btts:"Ambas marcam"};
const classes = ["casa", "empate", "fora"];
const pct = new Intl.NumberFormat("pt-PT", {style:"percent", maximumFractionDigits:1});
const decimal = new Intl.NumberFormat("pt-PT", {minimumFractionDigits:3, maximumFractionDigits:3});
const date = new Intl.DateTimeFormat("pt-PT", {timeZone:"Europe/Lisbon", dateStyle:"short"});
const fmt = x => x == null ? "—" : decimal.format(x);
const pc = x => x == null ? "—" : pct.format(x);
const normalise = text => text.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
function row(parent, values) {
  const tr = parent.insertRow();
  for (const v of values) tr.insertCell().textContent = v;
  labelRow(tr);
  if (parent.id === "archive") {
    const result = tr.cells[6];
    const tag = document.createElement("strong");
    tag.className = result.textContent.startsWith("Acerto") ? "tag positive" : "tag";
    tag.textContent = result.textContent;
    result.replaceChildren(tag);
  }
}
function options(control, choices, labels) {
  control.replaceChildren(...choices.map(k => new Option(labels[k],k)));
}
function render(data) {
  const ids = Object.keys(names);
  const recent = [...data.archive].reverse();
  if (data.mode !== "retrospective" || !recent.length) throw Error("Arquivo inválido");
  for (const id of ids) {
    const m = data.metrics[id];
    row($("metrics"), [names[id],fmt(m.log_loss),fmt(m.brier),pc(m.accuracy),
      fmt(m.over_2_5?.brier),fmt(m.btts?.brier)]);
  }
  drawModels(data.metrics,names,pc,fmt);
  const stat = data.comparison;
  $("comparison").textContent = stat ? `A diferença de log loss entre Dixon–Coles e Poisson independente é de ${fmt(stat.delta)}. O intervalo bootstrap de 95% vai de ${stat.interval_95.map(fmt).join(" a ")} em ${stat.blocks} semanas. ` +
    (stat.interval_95[0] <= 0 && stat.interval_95[1] >= 0 ? "O intervalo inclui zero. A amostra não demonstra superioridade." : "O resultado é exploratório e não substitui uma validação independente.") : "Dados insuficientes para o intervalo bootstrap.";
  for (const id of ["cal-model","archive-model"]) {
    options($(id),ids,names);
    $(id).value = "dixon_coles";
  }
  function calibration(reset) {
    const model = data.reliability[$("cal-model").value];
    if (reset) {
      const current = $("cal-market").value;
      options($("cal-market"),Object.keys(model),marketNames);
      if (current in model) $("cal-market").value = current;
    }
    $("calibration").replaceChildren();
    const bins = model[$("cal-market").value];
    drawBins(bins,pc);
    for (const bin of bins) {
      row($("calibration"), [`${pc(bin.lo)} a ${pc(bin.hi)}`,bin.n,pc(bin.mean_forecast),pc(bin.observed_rate)]);
    }
  }
  $("cal-model").addEventListener("change",()=>calibration(true));
  $("cal-market").addEventListener("change",()=>calibration(false));
  calibration(true);
  let limit = 20;
  function archive() {
    const id = $("archive-model").value, filter = $("filter").value, q = normalise($("team-search").value);
    const results = [];
    for (const r of recent) {
      const s = r.snapshot;
      const p = s.prediction[id]["1x2"];
      const predicted = classes.reduce((a,b)=>p[a] >= p[b] ? a : b);
      const tied = classes.filter(k => p[k] === p[predicted]).length > 1;
      const correct = predicted === r.result.outcome;
      if (!normalise(s.home+" "+s.away).includes(q) || (filter === "correct" && !correct) ||
          (filter === "errors" && correct)) continue;
      results.push([date.format(new Date(s.cutoff)),s.home+" – "+s.away,...classes.map(k=>pc(p[k])),
        r.final_score.join("–"),(correct ? "Acerto" : "Falha")+(tied ? " (máx. partilhado)" : "")]);
    }
    $("archive").replaceChildren();
    for (const v of results.slice(0,limit)) row($("archive"),v);
    $("archive-count").textContent = `${Math.min(limit,results.length)} de ${results.length} jogos encontrados.`;
    $("more").hidden = results.length <= limit;
  }
  for (const [id,event] of [["team-search","input"],["archive-model","change"],["filter","change"]]) {
    $(id).addEventListener(event,()=>{limit=20;archive();});
  }
  $("more").addEventListener("click",()=>{limit+=20;archive();if($("more").hidden)$("archive-count").focus();});
  $("archive-count").tabIndex = -1;
  archive();
  $("policy").textContent = data.version+" · "+data.policy;
  $("digest").textContent = data.root_digest;
  for (const source of data.provenance) {
    const li = document.createElement("li"), link = document.createElement("a");
    const url = new URL(source.url);
    if(url.origin !== "https://github.com" || !url.pathname.startsWith("/openfootball/football.json/blob/")) throw Error("Fonte não reconhecida");
    link.href = url.href;
    link.textContent = "OpenFootball "+source.season;
    li.append(link,` · ${source.license} · ${source.complete} jogos com resultado · ${source.excluded_without_score} sem resultado, excluídos`);
    $("sources").append(li);
  }
  $("status").textContent = `${recent.length} jogos avaliados · Liga Portugal`;
  document.querySelectorAll("section[hidden]:not(#confianca)").forEach(s=>s.hidden=false);
  const target = document.getElementById(location.hash.slice(1));
  if (target?.classList.contains("panel")) target.scrollIntoView({behavior:"instant"});
}
const tierNames = {alta:"Confiança alta",media:"Confiança média",baixa:"Confiança baixa"};
function trust(layer, lab) {
  const v = layer?.validation;
  if (layer?.mode !== "derived" || v.lab_root_digest !== lab.root_digest) return;
  const plot = $("tier-plot");
  for (const key of ["alta","media","baixa"]) {
    const t = v.tiers[key];
    const line = document.createElement("div");
    line.className = "tier-line "+key;
    line.setAttribute("role","listitem");
    line.dataset.testid = "tier-"+key;
    line.style.cssText = `--est:${t.mean_estimate*100}%;--obs:${t.rate*100}%;--lo:${t.interval_95[0]*100}%;--hi:${t.interval_95[1]*100}%`;
    line.innerHTML = '<span class="tier-name"><b></b><small></small></span><span class="tier-bars" aria-hidden="true"><i class="est"></i><i class="obs"></i><i class="ci"></i></span><span class="tier-values"><b></b><small></small></span>';
    line.querySelector(".tier-name b").textContent = tierNames[key];
    line.querySelector(".tier-name small").textContent = `${t.n} jogos`;
    line.querySelector(".tier-values b").textContent = pc(t.rate)+" real";
    line.querySelector(".tier-values small").textContent = pc(t.mean_estimate)+" estimado";
    plot.append(line);
  }
  const curves = v.coverage;
  curves["1x2"].forEach((one,i) => {
    const safe = curves.safest[i];
    const line = document.createElement("div");
    line.className = "coverage-line";
    line.setAttribute("role","listitem");
    line.dataset.testid = "coverage-"+Math.round(one.share*100);
    line.style.cssText = `--a:${one.rate*100}%;--b:${safe.rate*100}%`;
    line.innerHTML = '<span class="cov-share"><b></b><small></small></span><span class="cov-bars" aria-hidden="true"><i class="a"></i><i class="b"></i></span><span class="cov-values"><b></b><b></b></span>';
    line.querySelector(".cov-share b").textContent = one.share === 1 ? "Todos" : "Top "+pc(one.share);
    line.querySelector(".cov-share small").textContent = `${one.n} jogos`;
    const [x,y] = line.querySelectorAll(".cov-values b");
    x.textContent = pc(one.rate);
    x.title = `1X2: ${one.hits} de ${one.n}`;
    y.textContent = pc(safe.rate);
    y.title = `Mais segura: ${safe.hits} de ${safe.n}`;
    line.setAttribute("aria-label",`${line.querySelector(".cov-share b").textContent} dos jogos: 1X2 ${one.hits} de ${one.n}, escolha mais segura ${safe.hits} de ${safe.n}`);
    $("coverage-plot").append(line);
  });
  const e = v.elite;
  $("trust-elite").textContent = pc(e.rate);
  $("trust-elite-text").textContent = `${e.hits} de ${e.n} escolhas com 90% ou mais acertaram. Com tão poucos jogos, o acerto real pode estar entre ${e.interval_95.map(pc).join(" e ")}.`;
  const s = v.safest, c = v.models.consenso, p = v.models.poisson;
  $("trust-safe").textContent = pc(s.rate);
  $("trust-safe-text").textContent = `${s.hits} de ${s.n} escolhas mais seguras acertaram. Estimativa média de ${pc(s.mean_estimate)}. Intervalo de ${s.interval_95.map(pc).join(" a ")}.`;
  $("trust-consensus").textContent = pc(c.accuracy);
  $("trust-consensus-text").textContent = `Acerto 1X2 da média de Poisson, Elo-Davidson e Dixon–Coles. Log loss de ${fmt(c.log_loss)}, contra ${fmt(p.log_loss)} do Poisson sozinho.`;
  $("trust-note").textContent = "Os limiares e os fatores foram escolhidos com este mesmo arquivo de 121 jogos, que também já tinha sido usado noutras experiências. Trata os números como exploratórios até existir uma avaliação prospetiva.";
  $("confianca").hidden = false;
}
Promise.all([
  fetch("../data/lab-pt.json").then(r=>{if(!r.ok)throw Error();return r.json();}),
  fetch("../data/inteligencia-299.json").then(r=>r.ok ? r.json() : null).catch(()=>null)
]).then(([lab,layer])=>{
  render(lab);
  trust(layer,lab);
  if (location.hash === "#confianca") $("confianca").scrollIntoView({behavior:"instant"});
}).catch(()=>$("status").textContent="Não foi possível carregar o arquivo histórico. Recarrega a página para tentar novamente.");
