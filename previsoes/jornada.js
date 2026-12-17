import {labelRow, saveButton} from "../assets/games.js";

for (const row of document.querySelectorAll(".jornada tbody tr")) {
  labelRow(row);
  const decision = row.cells[7];
  const [label,...reasons] = decision.textContent.split(" · ");
  const tag = document.createElement("strong");
  tag.className = label === "Indicação" ? "tag positive" : "tag";
  tag.textContent = label === "Indicação" ? reasons.shift() : label;
  decision.replaceChildren(tag);
  if (reasons.length) decision.append(reasons.join(" · "));
  row.cells[1].prepend(saveButton(row.dataset.id,row.cells[1].textContent));
}
