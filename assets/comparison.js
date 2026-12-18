import {date, gameURL, leagues, icon} from "./games.js?v=pt-5";
import {comparisonURL, country, element, linkGame, milli, teamList} from "./fixtures.js?v=pt-10";
import {openPicker} from "./site.js?v=pt-10";
import {confidenceChip} from "./insights.js?v=pt-5";

const metrics = ["Vitória da casa","Empate","Vitória de fora","Mais de 2,5 golos","Ambas marcam"];
const values = game => [...game["1x2_milli"],game.over_2_5_milli,game.btts_milli];

export function setupComparison(games) {
  const section = document.getElementById("comparar");
  const board = section.querySelector(".comparison-board");
  const header = document.getElementById("picked-games");
  const lines = document.getElementById("comparison-lines");
  const status = document.getElementById("pair-status");
  const copy = section.querySelector(".copy-pair");
  const query = new URLSearchParams(location.search);
  const requested = key => games.find(g=>g.id === query.get(key));
  const first = requested("jogoA") || games.find(g=>g.league==="pt.1") || games[0];
  const second = requested("jogoB");
  const pair = [first,second && second!==first ? second :
    games.find(g=>g.league===first.league && g!==first) || games.find(g=>g!==first)];

  function pick(index) {
    const game = pair[index];
    const label = index ? "Jogo B" : "Jogo A";
    const slot = element("div","duel-slot");
    const info = element("span","duel-meta");
    info.append(country(game.league,game.competitionLabel),game.competitionLabel ?? leagues[game.league],element("time","",date.format(new Date(game.kickoff_source_utc))));
    const link = element("a","duel-open");
    link.href = gameURL(game);
    link.setAttribute("aria-label",label+" · "+game.teams.join(" × ")+" · Abrir ficha");
    link.append(info,teamList(game));
    const chip = confidenceChip(game,"duel-"+index);
    if (chip) link.append(chip);
    linkGame(link,game,pair);
    const change = element("button","change-game","Trocar jogo");
    change.type = "button";
    change.insertAdjacentHTML("afterbegin",icon("edit"));
    change.setAttribute("aria-label","Trocar "+label.toLowerCase()+" · "+game.teams.join(" × "));
    change.setAttribute("aria-haspopup","dialog");
    change.onclick = () => openPicker(change,label,pair[1-index],selection => {
      if (pair[index] === selection) return;
      pair[index] = selection;
      history.replaceState(null,"",comparisonURL(...pair));
      render();
      header.children[index].querySelector(".change-game").focus({preventScroll:true});
    });
    slot.append(link,change);
    return slot;
  }

  function render() {
    header.replaceChildren(pick(0),pick(1));
    const [a,b] = pair.map(values);
    const start = element("span","sr-only",pair.map(g=>g.teams.join(" × ")).join(" e ")+". ");
    lines.replaceChildren(start);
    metrics.forEach((name,i) => {
      const row = element("div","duel-line");
      const side = value => {
        const half = element("span","duel-value");
        const track = element("i","duel-track");
        track.setAttribute("aria-hidden","true");
        track.style.setProperty("--p",value/10+"%");
        half.append(element("b","",milli(value)),track);
        return half;
      };
      row.append(side(a[i]),element("span","duel-key",name),side(b[i]));
      lines.append(row);
    });
    status.replaceChildren();
    copy.innerHTML = icon("copy")+"<span>Copiar ligação</span>";
    copy.hidden = board.hidden = false;
  }
  copy.onclick = async () => {
    const url = comparisonURL(...pair);
    try {
      await navigator.clipboard.writeText(url);
      if (url !== comparisonURL(...pair)) return;
      status.textContent = "Ligação copiada.";
      copy.innerHTML = icon("check")+"<span>Copiada</span>";
      clearTimeout(copy.timer);
      copy.timer = setTimeout(()=>{
        status.replaceChildren();
        copy.innerHTML = icon("copy")+"<span>Copiar ligação</span>";
      },3000);
    } catch {
      const input = element("input","copy-fallback");
      input.readOnly = true;
      input.value = url;
      input.setAttribute("aria-label","Ligação da comparação");
      status.replaceChildren("Copia esta ligação para partilhares a comparação.",input);
      input.select();
    }
  };
  render();
  if (location.hash === "#comparar") section.scrollIntoView({behavior:"instant"});
}
