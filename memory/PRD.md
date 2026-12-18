# IANAL — PRD

## Original problem statement
Melhorar significativamente o design (SSS tier), responsividade, hierarquia visual, organização, estrutura e layout; melhorar lógica, cálculos e fórmulas para "acertar 100% dos jogos". Utilizador aceitou que 100% não é possível e escolheu: probabilidades com nível de confiança, destacar só as previsões mais seguras, manter o formato e as cores atuais, sem odds reais (só dados do site). Depois: frontend confuso → navegação, informação, resultados e % mais claros. Último pedido: fórmulas/QI SSS para garantir 100% (comunicado honestamente: impossível garantir; usado acerto seletivo).

## Architecture
- Static site (HTML/CSS/vanilla JS), served by /app/frontend/serve.py (supervisor frontend). No backend needed.
- Python: intelligence/core.py (baselines), intelligence/insights.py → data/inteligencia-299.json (confidence, safest market, elite, validation, coverage curves).
- Frontend modules: assets/insights.js (chips, elite badge, sheet parts), assets/fixtures.js (cards, rows, sheet with tabs), assets/highlights.js (home safest picks + truth stats), previsoes/299/panel.js (filters incl. elite), laboratorio/lab.js (tier + coverage plots).

## Implemented
- 2026-12: Confidence layer (consensus of Poisson/Elo-Davidson/Dixon–Coles, shrinkage by horizon/agreement/history), safest market ranking, lab validation.
- 2026-12: Clarity pass — simplified nav (Início / Liga Portugal / Todos os jogos / Acerto do modelo), in-page section nav, reading legend, KPI strip removed, cards show one "Previsão" + confidence, integer 1X2 % summing to 100 with leader highlighted, table peak cell + "Mais segura" per row, match sheet split into tabs (Resumo / Golos e mercados / Modelos e método).
- 2026-12: Selective prediction — "Elite" tier (safest pick ≥90%): 10/10 historical (Wilson 72–100%), coverage curves (top 10% → 100% safest / 83% 1X2), elite filter on 299 page, elite stats on home + lab. Temperature calibration tested: no gain, not applied.
- Tests: 27 unit + 11 Selenium UI tests pass (runner /root/tools/run_ui.py for this env).

## Backlog
- P1: Prospective tracking page comparing frozen predictions vs homologated results once games are played.
- P2: data-testid coverage audit on legacy elements; Dixon–Coles low-score correction for exact-score grid.
