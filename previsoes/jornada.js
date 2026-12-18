import {forecasts, labelRow, saveButton} from "../assets/games.js?v=pt-4";
import {linkRow} from "../assets/fixtures.js?v=pt-4";
import {gameDay, makeCalendar} from "../assets/calendar.js?v=pt-4";

const rows = [...document.querySelectorAll(".jornada tbody tr")];
for (const row of rows) {
  labelRow(row);
  const decision = row.cells[7];
  const [label,...reasons] = decision.textContent.split(" · ");
  const tag = document.createElement("strong");
  tag.className = label === "Indicação" ? "tag positive" : "tag abstention";
  tag.textContent = label === "Indicação" ? reasons.shift() : label;
  decision.replaceChildren(tag);
  if (reasons.length) decision.append(reasons.join(" · "));
}

forecasts().then(({games}) => {
  const fixtures = rows.map(row=>games.find(g=>g.id===row.dataset.id));
  if (fixtures.some(game=>!game)) throw Error("Edição incompleta");
  const group = [...fixtures];
  rows.forEach((row,i)=>linkRow(row,fixtures[i],group));
  const refresh = makeCalendar(document.getElementById("dates"),day=>{
    const visible = fixtures.filter(game=>!day || gameDay(game)===day);
    group.splice(0,group.length,...visible);
    rows.forEach((row,i)=>{row.hidden = !group.includes(fixtures[i]);});
    document.getElementById("day-count").textContent = day ? `${group.length} de ${rows.length} jogos` : "";
  });
  refresh(fixtures);
}).catch(()=>{
  for (const row of rows) {
    if (!row.querySelector(".save")) row.cells[1].prepend(saveButton(row.dataset.id,row.cells[1].textContent));
  }
});
