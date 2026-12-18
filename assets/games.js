import {teams} from "./clubs.js";

export const root = new URL("../", import.meta.url);
export const leagues = {
  "pt.1": "Liga Portugal", pl: "Premier League", bl1: "Bundesliga",
  bl2: "2. Bundesliga", bl3: "3. Liga"
};
export const clean = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
const localNames = {
  "Vitória Guimarães": "Vitória SC", "Sport Lisboa e Benfica": "SL Benfica",
  "Sporting Clube de Braga": "SC Braga", "Sporting Clube de Portugal": "Sporting CP"
};
export function matchesTeam(game, query) {
  const full = game.teams.join(" ");
  const short = game.teams.map(t => localNames[t] || t).join(" ");
  return clean(full).includes(query) || clean(short).includes(query) || game.teams.some(name => {
    const club = teams[name];
    return club && (clean(club[0]).includes(query) || clean(club[1])===query);
  });
}
export const date = new Intl.DateTimeFormat("pt-PT",{timeZone:"Europe/Lisbon",dateStyle:"short"});
export const pct = new Intl.NumberFormat("pt-PT",{style:"percent",maximumFractionDigits:1});
export const icon = id => `<svg class="icon" aria-hidden="true"><use href="${root}assets/icons.svg?v=pt-5#${id}"/></svg>`;

let loading;
export let layer = null;
// A camada de inteligência é opcional: sem ela, a edição congelada continua a funcionar.
const intelligence = () => fetch(new URL("data/inteligencia-299.json",root))
  .then(response => response.ok ? response.json() : null).catch(() => null);
export function forecasts() {
  if (!loading) {
    const edition = fetch(new URL("data/previsoes-299.json",root)).then(async response => {
      if (!response.ok) throw Error("Edição indisponível");
      const data = await response.json();
      if (data.mode !== "prospective" || data.requested !== 299 || data.games.length !== 299) {
        throw Error("Edição inválida");
      }
      return data;
    });
    loading = Promise.all([edition,intelligence()]).then(([data,extra]) => {
      if (extra?.mode === "derived" && extra.source_digest === data.digest) {
        layer = data.intelligence = extra;
        for (const game of data.games) game.insight = extra.games[game.id];
      }
      return data;
    }).catch(error => { loading = null; throw error; });
  }
  return loading;
}
export function gameURL(game) {
  const url = new URL("previsoes/299/",root);
  url.searchParams.set("jogo",game.id);
  url.hash = "panel";
  return url;
}

const key = "ianal.saved.v1";
function readSaved() {
  try {
    const ids = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(ids)) return new Set(ids.filter(id => typeof id === "string"));
  } catch { /* A navegação privada pode bloquear o armazenamento. */ }
  return new Set();
}
export let saved = readSaved();
function syncSaved() {
  document.querySelectorAll("[data-game-id]").forEach(button => {
    const selected = saved.has(button.dataset.gameId);
    button.setAttribute("aria-pressed", String(selected));
    button.title = selected ? "Retirar dos guardados" : "Guardar jogo";
  });
  document.querySelectorAll("[data-view=saved]").forEach(button => {
    button.dataset.count = saved.size || "";
    button.setAttribute("aria-label",`Jogos guardados (${saved.size})`);
  });
  window.dispatchEvent(new Event("ianal:saved"));
}
window.addEventListener("storage", event => {
  if (event.key === key || event.key === null) {
    saved = readSaved();
    syncSaved();
  }
});
export function saveButton(id, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "round save";
  button.dataset.gameId = id;
  button.setAttribute("aria-label","Guardar " + label);
  button.setAttribute("aria-pressed",String(saved.has(id)));
  button.title = saved.has(id) ? "Retirar dos guardados" : "Guardar jogo";
  button.innerHTML = icon("heart");
  button.addEventListener("click",() => {
    if (saved.has(id)) saved.delete(id);
    else saved.add(id);
    let persistent = true;
    try { localStorage.setItem(key,JSON.stringify([...saved])); }
    catch { persistent = false; }
    syncSaved();
    if (!persistent) {
      const status = document.getElementById("storage-status");
      status.textContent = "Os favoritos só ficam disponíveis nesta página. O armazenamento está bloqueado.";
      clearTimeout(status.timer);
      status.timer = setTimeout(() => {status.textContent = "";},5000);
    }
  });
  return button;
}

// Em ecrãs estreitos cada linha usa os cabeçalhos da própria tabela como legendas.
export function labelRow(row) {
  const headers = row.closest("table").tHead.rows[0].cells;
  for (const cell of row.cells) {
    cell.dataset.label = headers[cell.cellIndex].textContent;
  }
}
