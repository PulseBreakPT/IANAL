import {labelRow} from "../assets/games.js?v=pt-5";

const ROOT = "https://raw.githubusercontent.com/PulseBreakPT/IANAL/ianal-previsoes/";
const $ = id => document.getElementById("audit-"+id);
const fmt = new Intl.DateTimeFormat("pt-PT",{dateStyle:"short",timeStyle:"short",timeZone:"Europe/Lisbon"});
const pct = new Intl.NumberFormat("pt-PT",{style:"percent",maximumFractionDigits:1});
const dec = new Intl.NumberFormat("pt-PT",{minimumFractionDigits:3,maximumFractionDigits:3});
const safeText = v => typeof v==="string" && v.trim().length>0 && v.length<=255;
const date = v => typeof v==="string" && /(?:Z|[+-]\d{2}:\d{2})$/.test(v) ? Date.parse(v) : NaN;
const integer = (x,max) => Number.isInteger(x) && x>=0 && x<=max;
const probability = p => Array.isArray(p) && p.length===3 && p.every(v=>integer(v,1000)) && p.reduce((a,b)=>a+b,0)===1000;
const score = p => Array.isArray(p) && p.length===2 && p.every(v=>integer(v,50));

async function retrieve(file) {
  const r=await fetch(new URL(file,ROOT),{cache:"no-store",signal:AbortSignal.timeout(8500)});
  if (!r.ok) throw Error("resource unavailable");
  return r.json();
}

function rolling(d) {
  const time=date(d.generated_at);
  if(d.version!==1 || !Number.isFinite(time) || time>Date.now()+5*60000 || !Array.isArray(d.days)) throw Error("invalid rolling feed");
  const matches=d.days.flatMap(x=>Array.isArray(x.games)?x.games:[]);
  const valid=matches.filter(g=>probability(g?.probabilities?.["1x2"])).length;
  const minutes=Math.max(0,Math.floor((Date.now()-time)/60000));
  $("fresh").textContent="Edição dos quatro dias: "+fmt.format(time)+" (Lisboa), há "+minutes+" min. "+
    valid+" de "+matches.length+" jogos com probabilidades."+ (minutes>=90 ? " Atenção: edição desatualizada; horários e resultados podem ter mudado." : "");
  const sources=Array.isArray(d.sources) ? d.sources.slice(0,40) : [];
  for(const s of sources){
    if(!safeText(s?.label))continue;
    const li=document.createElement("li"), time=date(s.fetched_at);
    const state=s.state==="ok" ? "acessível nesta edição" : "indisponível nesta edição";
    li.textContent=s.label+" · "+state+" · "+(Number.isFinite(time)?fmt.format(time)+" (Lisboa)":"hora de recolha não registada");
    $("source-list").append(li);
  }
  $("sources").hidden=!$("source-list").children.length;
}

function readPublic(d) {
  const generated=date(d.generated_at);
  if(d.version!==1 || !Number.isFinite(generated) || generated>Date.now()+5*60000 ||
     !Array.isArray(d.games) || d.games.length>4000) throw Error("invalid audit");
  const ids=new Set();
  return d.games.filter(g=>{
    if(!g || ![g.id,g.competition,g.home,g.away].every(safeText) || ids.has(g.id)) throw Error("invalid identity");
    ids.add(g.id);
    const kickoff=date(g.kickoff);
    if (!Number.isFinite(kickoff)) return false;
    const variants=[g.first,g.latest];
    if(!variants.every(v=>v && probability(v.probabilities?.["1x2"]) &&
        date(v.issued_at)<kickoff && date(v.issued_at)<=generated)) return false;
    if(date(g.first.issued_at)>date(g.latest.issued_at)) return false;
    if(g.result!==null && (!score(g.result) || kickoff>=generated)) return false;
    return true;
  });
}

function metrics(games,key) {
  let n=0, correct=0, brier=0, log=0;
  for(const g of games){
    if(!score(g.result))continue;
    const p=g[key].probabilities["1x2"].map(n=>n/1000);
    const outcome=g.result[0]>g.result[1]?0:g.result[0]===g.result[1]?1:2;
    n++;
    correct+=Number(p.indexOf(Math.max(...p))===outcome);
    brier+=p.reduce((t,v,i)=>t+(v-Number(i===outcome))**2,0);
    log-=Math.log(Math.max(p[outcome],1e-12));
  }
  return n ? [n,pct.format(correct/n),dec.format(brier/n),dec.format(log/n)] : [0,"—","—","—"];
}

function cells(t,items){
  const row=t.insertRow();
  items.forEach(item=>{const c=row.insertCell(); if(item instanceof Node)c.append(item);else c.textContent=item});
  labelRow(row);
  return row;
}
function version(v){
  const result=document.createElement("span");
  result.textContent=v.probabilities["1x2"].map(p=>pct.format(p/1000)).join(" / ");
  const info=document.createElement("small");
  info.className="muted audit-version-meta";
  info.textContent=fmt.format(date(v.issued_at))+(safeText(v.model)?" · "+v.model:"");
  result.append(info);
  return result;
}

function show(d){
  const games=readPublic(d).sort((a,b)=>date(b.kickoff)-date(a.kickoff)||a.id.localeCompare(b.id));
  const excluded=d.games.length-games.length;
  $("status").textContent="Registo emitido em "+fmt.format(date(d.generated_at))+" (Lisboa). "+
    (excluded ? excluded+(excluded===1?" jogo excluído":" jogos excluídos")+" por falta de duas previsões válidas. " : "")+
    "1X2 apresentado na ordem casa / empate / fora.";
  const link=$("download");
  link.href=new URL("audit-v1.json",ROOT).href;
  link.hidden=$("fresh-divider").hidden=false;
  $("controls").hidden=$("count").hidden=$("metrics").hidden=false;
  for(const league of [...new Set(games.map(g=>g.competition))].sort((a,b)=>a.localeCompare(b,"pt"))) $("league").add(new Option(league,league));
  let limit=20;
  const render=()=>{
    const league=$("league").value, state=$("state").value;
    const filtered=games.filter(g=>(!league || g.competition===league)&&
      (!state || (state==="resolved")===score(g.result)));
    $("rows").replaceChildren();
    for(const g of filtered.slice(0,limit)) cells($("rows"),[fmt.format(date(g.kickoff)),g.home+" – "+g.away,g.competition,version(g.first),version(g.latest),g.result ? g.result.join("–") : "Por confirmar"]);
    $("metric-rows").replaceChildren();
    for(const [key,name] of [["first","Primeira"],["latest","Última"]]) cells($("metric-rows"),[name,...metrics(filtered,key)]);
    $("count").textContent=filtered.length ? Math.min(filtered.length,limit)+" de "+filtered.length+" jogos no registo" : "Sem jogos neste filtro.";
    $("more").hidden=filtered.length<=limit;
    $("table").hidden=!filtered.length;
  };
  for(const name of ["league","state"]) $(name).addEventListener("change",()=>{limit=20;render()});
  $("more").addEventListener("click",()=>{const start=limit;limit+=20;render();const item=$("rows").rows[start];if(item){item.tabIndex=-1;item.focus({preventScroll:true});}});
  render();
}

retrieve("rolling.json").then(rolling).catch(()=>{$("fresh").textContent="Não foi possível verificar a edição dos quatro dias agora."});
retrieve("audit-v1.json").then(show).catch(()=>{$("status").textContent="O ficheiro público de auditoria ainda não está disponível. O arquivo histórico abaixo não substitui um registo de previsões pré-jogo.";});
