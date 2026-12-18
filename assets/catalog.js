import {mergeRound} from "./round-coverage.js?v=1";
import {forecasts,leagues,root} from "./games.js?v=pt-5";

const codes = Object.fromEntries(Object.entries(leagues).map(([k,v])=>[v,k]));
const unit = n => Number.isInteger(n) && n>=0 && n<=1000;
let loading;

export function catalog() {
  if (!loading) loading = Promise.all([
    forecasts(),
    fetch(new URL("data/previsoes-500.json",root)).then(r=>{
      if(!r.ok) throw Error("Edição de longo prazo indisponível");
      return r.json();
    }).catch(()=>null),
    fetch(new URL("data/previsoes-30-ligas.json",root)).then(r=>r.ok ? r.json() : null).catch(()=>null)
  ]).then(([original,extension,round])=>{
    if (!extension) {
      loading = null;
      return mergeRound({...original, extensionUnavailable:true},round);
    }
    const ids = new Set(original.games.map(g=>g.id));
    const issued = Date.parse(extension.issued_at);
    if (!Number.isFinite(issued) || extension.games?.length!==500) throw Error("Edição inválida");
    const additions = extension.games.map(g=>{
      const p=g.probabilities_milli, league=codes[g.league];
      if (!league || typeof g.id!=="string" || ids.has(g.id) ||
          !(Date.parse(g.kickoff_source_utc)>issued) || !p ||
          !Array.isArray(p["1x2"]) || p["1x2"].length!==3 ||
          ![...p["1x2"],p.over_2_5,p.btts].every(unit) || p["1x2"].reduce((a,b)=>a+b,0)!==1000 ||
          !Array.isArray(g.expected_goals) || g.expected_goals.length!==2 ||
          !g.expected_goals.every(n=>Number.isFinite(n)&&n>0) ||
          !Array.isArray(g.top_scores) || g.top_scores.length!==3 ||
          !g.top_scores.every(s=>Number.isInteger(s.home)&&s.home>=0&&Number.isInteger(s.away)&&s.away>=0&&unit(s.probability_milli))) throw Error("Projeção inválida");
      ids.add(g.id);
      return {id:g.id, league, teams:[g.home,g.away], kickoff_source_utc:g.kickoff_source_utc,
        "1x2_milli":p["1x2"], over_2_5_milli:p.over_2_5, btts_milli:p.btts,
        selection:null, reasons:["Horizonte superior a 21 dias; horário provisório"],
        longRange:{issuedAt:extension.issued_at,rates:g.expected_goals,scores:g.top_scores}};
    });
    return mergeRound({...original, extensionIssuedAt:extension.issued_at,
      games:[...original.games,...additions].sort((a,b)=>Date.parse(a.kickoff_source_utc)-Date.parse(b.kickoff_source_utc)||a.id.localeCompare(b.id))},round);
  }).catch(error=>{loading=null;throw error;});
  return loading;
}
