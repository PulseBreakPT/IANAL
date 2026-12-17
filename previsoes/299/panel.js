"use strict";
const $=id=>document.getElementById(id);
const leagues={"pt.1":"Liga Portugal",pl:"Premier League",bl1:"Bundesliga",bl2:"2. Bundesliga",bl3:"3. Liga"};
const outcomes={casa:"Casa",empate:"Empate",fora:"Fora"};
const pct=new Intl.NumberFormat("pt-PT",{style:"percent",maximumFractionDigits:1});
const date=new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",dateStyle:"short"});
const clean=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
function show(d){
  if(d.mode!=="prospective"||d.requested!==299||d.games.length!==299)throw Error("Edição inválida");
  const selected=d.games.filter(g=>g.selection!==null).length;
  $("status").textContent=`${d.games.length} distribuições · ${selected} com indicação · ${d.games.length-selected} abstenções`;
  $("horizon").textContent=`Edição de ${date.format(new Date(d.issued_at))}. Projeções entre ${date.format(new Date(d.games[0].kickoff_source_utc))} e ${date.format(new Date(d.games.at(-1).kickoff_source_utc))}. As distribuições permanecem disponíveis também quando há abstenção.`;
  let limit=25;
  function rows(){
    const q=clean($("search").value),league=$("league").value, filter=$("filter").value;
    const matches=d.games.filter(g=>(!league||g.league===league)&&
      (!filter||(filter==="selected")===Boolean(g.selection))&&clean(g.teams.join(" ")).includes(q));
    $("results").replaceChildren();
    for(const g of matches.slice(0,limit)){
      const tr=$("results").insertRow();
      const p=[...g["1x2_milli"],g.over_2_5_milli,g.btts_milli].map(x=>pct.format(x/1000));
      const decision=g.selection ? outcomes[g.selection] : "Abstenção: "+g.reasons.join("; ");
      for(const v of [date.format(new Date(g.kickoff_source_utc)),g.teams.join(" – "),leagues[g.league],...p,decision]){
        tr.insertCell().textContent=v;
      }
    }
    $("count").textContent=`${Math.min(limit,matches.length)} de ${matches.length} jogos encontrados.`;
    $("more").hidden=matches.length<=limit;
  }
  for(const [id,event] of [["search","input"],["league","change"],["filter","change"]]){
    $(id).addEventListener(event,()=>{limit=25;rows();});
  }
  $("more").addEventListener("click",()=>{limit+=25;rows();if($("more").hidden)$("count").focus();});
  rows();
  $("panel").hidden=false;
}
fetch("../../data/previsoes-299.json").then(r=>{if(!r.ok)throw Error();return r.json();}).then(show)
.catch(()=>$("status").textContent="Não foi possível carregar a edição. Recarrega a página para tentar novamente.");
