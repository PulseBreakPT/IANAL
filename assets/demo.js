'use strict';
const data=[
 {name:'Atlético do Sul × União da Serra',league:'LIGA DEMO',time:'19:45',p:[48,28,24],odds:[2.15,3.36,3.08],unc:[7,5,6]},
 {name:'Estrela do Norte × Porto da Ria',league:'LIGA DEMO',time:'20:15',p:[33,29,38],odds:[2.71,3.20,2.55],unc:[6,5,7]},
 {name:'Desportivo da Costa × Vila Alta',league:'TAÇA DEMO',time:'21:00',p:[56,23,21],odds:[1.95,3.67,4.27],unc:[8,5,5]}
];
const labels=['Casa','Empate','Fora'],pct=n=>new Intl.NumberFormat('pt-PT',{maximumFractionDigits:1}).format(n)+'%';
const q=id=>document.getElementById(id);
const marketOdds=odds=>{const inv=odds.map(o=>1/o);const total=inv.reduce((a,b)=>a+b,0);return inv.map(i=>100*i/total);};
let selected=0,mode='compare';
q('fixtures').innerHTML=data.map((m,i)=>'<button type="button" class="fixture" data-game="'+i+'" aria-pressed="'+(i===0)+'"><div class="fixture-meta">'+m.league+'</div><span class="time">'+m.time+'</span><strong>'+m.name+'</strong></button>').join('');
const buttons=[...q('fixtures').querySelectorAll('button')];
function render(){
 const m=data[selected],fair=marketOdds(m.odds);
 q('match').textContent=m.name;q('competition').textContent=m.league+' · '+m.time;
 buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(selected===i)));
 q('compare').setAttribute('aria-pressed',String(mode==='compare'));q('bands').setAttribute('aria-pressed',String(mode==='bands'));
 q('score').innerHTML=m.p.map((p,i)=>'<div class="tile"><span>'+labels[i]+'</span><strong>'+pct(p)+'</strong></div>').join('');
 const rows=m.p.map((p,i)=>{
  const market=fair[i],lo=p-m.unc[i],hi=p+m.unc[i];
  const plot=mode==='compare'?'<i class="bar" style="width:'+p+'%"></i><i class="tick" style="left:'+market+'%"></i>':'<i class="range" style="left:'+lo+'%;width:'+(hi-lo)+'%"></i><i class="dot" style="left:'+p+'%"></i>';
  const reading=mode==='compare'?pct(p)+' / '+pct(market):pct(lo)+' a '+pct(hi);
  return '<div class="row"><strong>'+labels[i]+'</strong><div class="track" aria-hidden="true">'+plot+'</div><span class="value">'+reading+'</span></div>';
 });
 q('chart').innerHTML='<div class="axis" aria-hidden="true"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>'+rows.join('')+'<p class="legend">'+(mode==='compare'?'A barra indica o modelo e o traço indica o mercado sem margem. Os valores seguem a mesma ordem.':'A faixa indica o intervalo ilustrativo e o ponto indica a estimativa central.')+'</p>';
}
buttons.forEach((b,i)=>b.addEventListener('click',()=>{selected=i;render();}));
q('compare').addEventListener('click',()=>{mode='compare';render();});
q('bands').addEventListener('click',()=>{mode='bands';render();});render();
