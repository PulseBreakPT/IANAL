# IANAL 3–5 · Primeiro registo prospetivo

A [página de previsões](https://pulsebreakpt.github.io/IANAL/previsoes/) é separada da demonstração e do replay histórico. A primeira edição conserva todas as probabilidades, incluindo as quatro abstenções, e regista quando foi calculada. O JSON tem SHA-256 e revisão Git, não uma certificação temporal independente. O Poisson independente é a referência experimental; Elo-Davidson e Dixon–Coles são comparadores, não uma votação ou promoção automática.

## Funcional vs. proposto

- **3.0:** corte anterior ao pontapé de saída, abstenção com regras fixas, diagnóstico de divergência, snapshot separado dos resultados, avaliação prospetiva e medição de cobertura.
- **4.0:** verificação de integridade do snapshot, método de Holm para famílias de testes válidos, intervalo de Wilson para descrições binomiais e barreira de amostra com limiares definidos antes da avaliação. Sem certificação independente, pesquisa causal ou validação externa concluída.
- **5.0:** auditoria seletiva dá cobertura em todos os jogos e acerto apenas nos selecionados já resolvidos; Brier e log loss incluem todos os jogos resolvidos, inclusive os que deram abstenção. Isto não é retreino automático nem 24/7 operacional.
- **Catálogo:** [capacidades #221–300](capacidades-221-300.md), propostas com critério de verificação. Não são 300 motores instalados.

## Protocolo

A primeira medição futura começa com a jornada 15, sem usar o seu resultado em qualquer previsão. Os resultados da época 2026/27 foram cruzados com os registos de jogos da Liga em VSPORTS; não se republica a base de resultados. Período histórico anterior da Liga em OpenFootball, licença CC0, fontes e impressões digitais no JSON. Para comparação com outra competição usam-se conjuntos separados. A data do resultado torna-se elegível só dois dias locais depois, regra conservadora que não equivale à hora real de publicação; conhecimento de lesões, onzes e odds não está incluído.

## Edição com 299 projeções

Seleciona os 299 primeiros jogos por início indicado na fonte (desempate determinístico por liga e identificador), sem escolher pelo favorito. Inclui 9 jogos da Liga Portugal e 290 jogos de quatro ligas da OpenLigaDB, com referência à licença ODbL 1.0. Fonte e SHA‑256 por liga registados. O modelo internacional treina apenas com a época atual nesta edição; futuros calendários da fonte são provisórios. Não se indica um desfecho para um horizonte superior a 21 dias, mesmo que a distribuição pareça desequilibrada. O JSON usa milésimos; a soma dos três resultados regulamentares é exatamente 1000 por jogo. Não foram instalados serviços de apostas ou odds.

Validação futura deve comparar a previsão congelada com resultados homologados, mantendo resultados e prognósticos em campos/artefactos separados. Esta edição não constitui previsões automaticamente renovadas.
