const $ = id => document.getElementById(id);
const metricNames = {
  accuracy:"Taxa de acerto", brier:"Brier 1X2", log_loss:"Log loss 1X2"
};
const guidance = {
  accuracy:"A percentagem de jogos em que o resultado mais provável coincidiu com o resultado final. Quanto maior, melhor.",
  brier:"Erro quadrático das probabilidades dos três desfechos. Quanto menor, melhor.",
  log_loss:"Penaliza os casos em que o modelo atribui pouca probabilidade ao resultado que aconteceu. Quanto menor, melhor."
};
export function drawModels(metrics, names, pc, fmt) {
  const buttons = [...document.querySelectorAll("[data-metric]")];
  function render(key) {
    const plot = $("model-plot");
    const format = key === "accuracy" ? pc : fmt;
    const values = Object.keys(names).map(id => metrics[id][key]);
    const max = key === "accuracy" ? 1 : Math.ceil(Math.max(...values)*5)/5 || 1;
    buttons.forEach(b => b.setAttribute("aria-pressed",String(key===b.dataset.metric)));
    $("metric-guide").textContent = guidance[key];
    plot.replaceChildren();
    plot.setAttribute("aria-label",metricNames[key]+" por modelo");
    for (const id of Object.keys(names)) {
      const row = document.createElement("div");
      row.setAttribute("role","listitem");
      row.className = "metric-line";
      row.innerHTML = '<span></span><i class="metric-track" aria-hidden="true"></i><b></b>';
      row.firstChild.textContent = names[id];
      row.lastChild.textContent = format(metrics[id][key]);
      row.style.setProperty("--p",metrics[id][key]/max*100+"%");
      plot.append(row);
    }
    const axis = document.createElement("div");
    axis.className = "metric-axis";
    axis.setAttribute("aria-hidden","true");
    for (const value of [0,max/2,max]) {
      const label = document.createElement("span");
      label.textContent = format(value);
      axis.append(label);
    }
    plot.lastElementChild.append(axis);
  }
  buttons.forEach(b => b.addEventListener("click",()=>render(b.dataset.metric)));
  render("accuracy");
}

export function drawBins(bins, pc) {
  const plot = $("bins");
  const buttons = [];
  plot.replaceChildren();
  function select(index) {
    buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===index)));
    const bin = bins[index];
    const label = pc(bin.lo)+" a "+pc(bin.hi);
    $("bin-reading").textContent = bin.n ?
      `${label} · ${bin.n} ${bin.n===1 ? "jogo" : "jogos"} · Previsão de ${pc(bin.mean_forecast)} e frequência real de ${pc(bin.observed_rate)}.` :
      `${label} · Sem jogos neste intervalo.`;
  }
  for (const [i,bin] of bins.entries()) {
    const button = document.createElement("button");
    button.type = "button";
    const label = pc(bin.lo)+" a "+pc(bin.hi);
    button.setAttribute("aria-label",label+" · "+bin.n+" jogos · Previsão "+pc(bin.mean_forecast)+" · Frequência real "+pc(bin.observed_rate));
    const pair = document.createElement("span");
    pair.className = "bin-bars";
    pair.setAttribute("aria-hidden","true");
    if (bin.n) {
      for (const n of [bin.mean_forecast,bin.observed_rate]) {
        const bar = document.createElement("i");
        bar.style.height = n*100+"%";
        pair.append(bar);
      }
    } else pair.textContent = "—";
    const tick = document.createElement("span");
    tick.className = "bin-tick";
    tick.textContent = Math.round(bin.lo*100)+"–"+Math.round(bin.hi*100);
    button.append(pair,tick);
    button.addEventListener("click",()=>select(i));
    plot.append(button);
    buttons.push(button);
  }
  if (bins.length) select(bins.reduce((best,bin,i) => bin.n>bins[best].n ? i : best,0));
}
