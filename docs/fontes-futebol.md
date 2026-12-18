# Fontes de futebol do IANAL

O publicador do IANAL está agendado para dez arranques por hora, sem garantia de pontualidade pelo GitHub. Nem todas as fontes publicam novidades com essa frequência e não há razão para interrogar vinte fornecedores em cada ronda. As três listas têm funções distintas, não são um ranking de precisão ou uma licença conjunta.

## Operação: calendários, resultados, onzes e eventos

| # | Fonte primária | Utilização recomendada |
|---|----------------|------------------------|
| 1 | [Football-Data.org](https://www.football-data.org/pricing) · [competições](https://www.football-data.org/coverage) · [termos](https://www.football-data.org/client/register) | Candidato principal para calendários/resultados das grandes ligas e Champions League. Plano gratuito: 12 competições, 10 pedidos/minuto, resultados/horários com atraso. Requer chave e cumprimento dos termos de atribuição e conservação. |
| 2 | [API-Football](https://www.api-football.com/documentation-v3) · [preços](https://www.api-football.com/pricing) · [termos](https://www.api-football.com/terms) | Onzes, lesões, eventos e estatísticas quando a competição oferece cobertura. Gratuito: 100 pedidos/dia e temporadas limitadas. O acesso à API não concede por si direitos de publicação. |
| 3 | [OpenLigaDB](https://www.openligadb.de/en/terms-of-use) · [ODbL](https://www.openligadb.de/en/license) | Ativo para Premier League, Eredivisie e três escalões alemães (incluindo os identificadores persistentes do fornecedor). Fonte comunitária sem garantia de disponibilidade; usar o indicador de alteração antes de nova descarga, guardar cache e citar a origem. |
| 4 | [Sportmonks](https://www.sportmonks.com/football-api/plans-pricing/) · [FAQ](https://www.sportmonks.com/faq/) | Candidato comercial para cobertura de grandes ligas e enriquecimento com dados por jogo; [xG](https://www.sportmonks.com/football-api/xg-data/) depende do pacote. A opção gratuita oferece ligas da Dinamarca e Escócia, não serve como base para todas as prioridades. |
| 5 | [Sportradar Soccer](https://developer.sportradar.com/soccer/reference/soccer-overview) · [frequência](https://developer.sportradar.com/soccer/docs/soccer-ig-update-frequencies) | Fonte comercial de grande cobertura, com frequência documentada por endpoint. Verificar níveis de cobertura e termos antes de integrar. |
| 6 | [Stats Perform / Opta](https://developers.statsperform.com/what-is-stats-perform) | Fonte empresarial para eventos, xG e outras estatísticas avançadas; confirmar pacote, acesso e direitos. |
| 7 | [Goalserve](https://www.goalserve.com/en/sport-data-feeds/soccer-api/prices) | Oferta comercial de calendários, resultados e dados de jogadores; exigir amostra e matriz por liga. |
| 8 | [Genius Sports / Football DataCo](https://www.geniussports.com/newsroom/genius-sports-and-football-dataco-extend-exclusive-official-data-partnership-through-2029/) | Fonte comercial especializada em dados oficiais do futebol britânico; não é uma alternativa gratuita de cobertura mundial. |

## Confirmação oficial de horários, resultados e divergências

| # | Fonte primária | Utilização recomendada |
|---|----------------|------------------------|
| 9 | [Liga Portugal](https://www.ligaportugal.pt/competicao/liga-portugal-betclic/calendario) | Calendário e alterações oficiais em Portugal. |
| 10 | [UEFA Champions League](https://www.uefa.com/uefachampionsleague/statistics/) | Resultados e estatísticas da competição com referência oficial. |
| 11 | [Premier League](https://www.premierleague.com/en/matches/premier-league/2026-27) | Jogos, alterações e confirmação da competição inglesa. |
| 12 | [LALIGA](https://www.laliga.com/en-US/laliga-easports/results) | Confirmação de jornadas e resultados espanhóis. |
| 13 | [Lega Serie A](https://en.legaseriea.it/serie-a/fixtures-results) | Confirmação de jornadas e resultados italianos. |
| 14 | [Bundesliga](https://www.bundesliga.com/en/bundesliga/matchday) | Confirmação de jornada, jogos e resultados alemães. |
| 15 | [LFP / Ligue 1](https://www.lfp.fr/article/ligue-1-mc-donald-s-le-calendrier-de-la-saison-2026-2027) | Calendário francês; cruzar com revisões oficiais publicadas depois. |

Os sete sites oficiais ajudam a resolver conflitos, mas consulta pública não significa autorização para recolha massiva nem republicação.

## Investigação, treino ou teste de métodos

| # | Fonte primária | Utilização recomendada |
|---|----------------|------------------------|
| 16 | [OpenFootball](https://github.com/openfootball/football.json) | Calendários/resultados CC0; o upstream gera o ficheiro atual diariamente, mas a completude varia. Ativo como catálogo complementar. Não é um feed em direto. |
| 17 | [Hudl StatsBomb Open Data](https://github.com/hudl/open-data) | Eventos detalhados de competições selecionadas. Cumprir licença e regras de atribuição do projeto. |
| 18 | [Wyscout / Pappalardo et al.](https://www.nature.com/articles/s41597-019-0247-7) | Eventos espácio-temporais históricos, CC BY 4.0, para testar novos indicadores. |
| 19 | [SkillCorner Open Data](https://github.com/SkillCorner/opendata/) | Amostras de tracking para testar métricas posicionais; não confundir com cobertura diária. |
| 20 | [Metrica Sports](https://github.com/metrica-sports/sample-data) | Amostras de tracking e eventos para prototipagem e testes. |

Não usar Football-Data.co.uk neste fluxo de 30 minutos: [as regras de uso](https://football-data.co.uk/contact.php) restringem a frequência de automação.

## Política operacional

- O produtor atual não compra serviços, não precisa de chaves, não recolhe odds, onzes ou lesões e não copia logótipos. As restantes fontes acima são alternativas ou referências, não integrações ativas.
- A atualização do painel é independente da frequência de cada fornecedor: OpenFootball é consultado uma vez no seu ciclo diário; OpenLigaDB usa cache por liga, verificações de alteração junto aos jogos e atualização de calendário off-peak a cada seis horas. Uma falha individual fica assinalada; uma falha total não substitui o último estado válido.
- Guardar o identificador do jogo, fonte, hora conhecida, versão do modelo, primeira e última previsão anteriores ao início e o resultado. Saturação máxima: 50 jogos por data local (hoje e os próximos três dias). Registos efetivamente exibidos, não volume de chamadas, determinam a cobertura.
- Publicação: o site em GitHub Pages lê a edição do ramo dedicado. O workflow não escreve na main e não altera as 299 previsões congeladas. O painel mostra a hora da execução e cada fonte conserva a sua hora de recolha. O GitHub pode atrasar arranques.
- Avaliação prospetiva do lote móvel: resultado após 90 minutos, precisão da classe mais provável, log loss e Brier multiclasse; o denominador só inclui previsões emitidas antes do jogo com resultado associado. A janela operacional do registo tem 60 dias. A série anterior permanece auditável no histórico Git. Probabilidades não são garantias nem recomendações de aposta.
- A previsão publicada é o baseline Poisson independente; o Elo-Davidson e Dixon–Coles são comparadores, não pesos de um ensemble validado. As estatísticas das fontes mais avançadas só devem afetar a produção quando os direitos, a qualidade temporal e os ganhos fora da amostra estiverem confirmados. Sem hora ou histórico recente suficiente, mostrar o jogo sem previsão.
- OpenLigaDB é atribuído sob ODbL 1.0; os registos de origem derivados desse fornecedor no ramo de dados são disponibilizados sob ODbL 1.0, e a edição identifica a fonte. OpenFootball é CC0. As probabilidades calculadas são resultado do modelo do IANAL.
