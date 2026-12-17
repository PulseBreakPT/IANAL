# IANAL — Plano científico e técnico
**17 de dezembro de 2026 · futebol pré-jogo, depois expansão por evidência**

## 1. Decisão inicial e estado real

Começar na **Primeira Liga**, nos mercados **1X2, mais/menos de 2,5 golos e ambas marcam**. Uma distribuição conjunta de golos permite comparar os três mercados sem montar três sistemas inconsistentes. Separar **previsão desportiva** (medida probabilística mesmo sem preços) de **comparação com mercado** (só com odds autorizadas, completas e contemporâneas). Uma boa previsão não implica vantagem comercial. IANAL analisa e simula; não liga a contas de operadores nem coloca apostas.

**Nesta entrega:** adaptador local OpenFootball, replay por data com política conservadora de disponibilidade, frequência histórica, Elo-Davidson, Poisson independente regularizado e métricas separadas; cálculo de margem proporcional e EV binário; testes sem rede. Os ficheiros públicos do painel continuam a servir apenas dados fictícios. Não há odds reais integradas, previsões contínuas, modelo campeão aprovado ou 50 motores operacionais.

**Teste exploratório efectuado:** OpenFootball Primeira Liga 25/26, revisão 254520874b77d916d77ce64888e7889963b4efc6; ficheiro SHA-256 c35c7b249ce7f3eb21c543d89ca32a3654cb218ed79c22ce6a9765fead5334da. Corte de avaliação: 1 de fevereiro de 2026 (UTC); 121 jogos avaliados; 19 entradas sem resultado final ignoradas no ficheiro. Sem odds, sem calibração ajustada, sem seleção de apostas. Disponibilidade por aproximação diária, não snapshots observados.

| Modelo | Log loss 1X2 | Brier 1X2 |
|---|---:|---:|
| Frequência histórica suavizada | 1,0590 | 0,6398 |
| Elo-Davidson | 0,9713 | 0,5755 |
| Poisson regularizado | 0,9619 | 0,5691 |

Estes resultados são um teste funcional num recorte, **não um teste final independente**. A diferença entre os dois últimos é pequena, sem intervalo de confiança neste ensaio, e não autoriza escolher campeão ou afirmar precisão universal. A classificação SSS exige reprodução, calibração fora da amostra, validação por segmento, proveniência e capacidade de abstenção.

## 2. Evidência científica e modelos

[Maher (1982)](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-9574.1982.tb00782.x) estudou Poisson em futebol; [Dixon e Coles (1997)](https://doi.org/10.1111/1467-9876.00065) trataram dependência em placares baixos e força dinâmica das equipas. A experiência histórica não garante superar preços atuais. [Hvattum e Arntzen (2010)](https://www.sciencedirect.com/science/article/pii/S0169207009001708) estudaram Elo como informação de força; [Baio e Blangiardo](https://doi.org/10.1080/02664760802684177) fundamentam modelos hierárquicos, úteis para equipas com poucas partidas, com atenção ao encolhimento excessivo.

[Gneiting e Raftery (2007)](https://doi.org/10.1198/016214506000001437) sustentam o uso de pontuações próprias: recompensam probabilidades honestas. [Walsh e Joshi (2024)](https://www.sciencedirect.com/science/article/pii/S266682702400015X) comparam seleção por acerto e calibração num caso NBA. O resultado motiva testar calibração; não transfere o desempenho para outra liga. Um modelo de frequência constante pode calibrar e ainda assim discriminar mal.

| Mercado | Referência e concorrentes | Limite decisivo |
|---|---|---|
| Futebol 1X2 | Frequências, Elo-Davidson, logística multinomial e Poisson; Dixon–Coles e CatBoost como concorrentes | Medir empate, equipas promovidas, jogos neutros e horizonte preciso; comparar com consenso contemporâneo sem margem. |
| Total de golos, ambas marcam e resultado exato | Grelha de golos Poisson, Dixon–Coles e Poisson bivariado hierárquico | Controlar cauda, dependência nos placares baixos e coerência de todas as marginais. Modelo direto só é candidato se melhorar sem contradições. |
| Cantos/cartões | Poisson; binomial negativa se houver sobredispersão; boosting com árbitro e estilos | Disponibilidade do árbitro, consistência das regras de contagem e qualidade da cobertura. |
| Marcadores/props | Minutos esperados + Poisson hierárquico; mistura titular/substituto/ausente | Probabilidade condicional a jogar não é a marginal. Sem escalação fiável, mostrar cenários ou abster. |
| Basquetebol: vencedor, spread, total | Posses e eficiência ajustadas; placar conjunto; LightGBM com resíduos correlacionados | Separar previsão de 48 minutos de regra de prolongamento. [Cervone et al.](https://arxiv.org/abs/1408.0777) estudaram valor de posses com tracking, que não é pressuposto do MVP. |
| Ténis: vencedor, sets e jogos | Elo por superfície com regressão à média; Markov ponto→jogo→set | Testar hipótese de independência dos pontos ([Klaassen e Magnus](https://doi.org/10.1198/016214501753168217)); modelar serviço, desempates, formato e abandono. |
| Hóquei | Taxas de golos e Elo; segmentos por efetivos, guarda-redes e baliza vazia | Tempo regulamentar, prolongamento e penáltis são alvos diferentes. |
| Basebol | Corridas por equipa/lançador e Markov de bases e outs ([Bukiet et al.](https://doi.org/10.1287/opre.45.1.14)); hierarquia para estádio e bullpen | Verificar tags temporais de lançador/lineup e regra de jogos encurtados. |
| Futebol americano | Distribuição por posses e placar conjunto; CatBoost como desafiante | Pontos discretos, ritmo, turnovers e regras de prolongamento; consultar [nflfastR](https://github.com/nflverse/nflfastR). |

**Árvores e redes.** [XGBoost](https://arxiv.org/abs/1603.02754), [LightGBM](https://papers.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html) e [CatBoost](https://papers.neurips.cc/paper_files/paper/2018/hash/14491b756b3a51daac41c24863285549-Abstract.html) competem com o mesmo conjunto de features, cortes e orçamento. A codificação ordenada não substitui validação cronológica. Em dados tabulares, [Grinsztajn et al.](https://papers.neurips.cc/paper_files/paper/2022/hash/0378c7692da36807bdec87ab043cdadc-Abstract-Datasets_and_Benchmarks.html) mostram por que árvores são uma referência forte. Só testar redes densas, LSTM e [TFT](https://research.google/pubs/temporal-fusion-transformers-for-interpretable-multi-horizon-time-series-forecasting/) depois de provar a necessidade de sequências longas e cobertura. [TabPFN](https://www.nature.com/articles/s41586-024-08328-6) é um desafiante de dados pequenos: verificar licença de pesos, custo e possível contaminação. [RL offline](https://arxiv.org/abs/2005.01643) não é necessário para prever uma partida; só faz sentido para políticas sequenciais em simulador, com suporte no histórico e validação independente.

**Matemática e combinação.** Ajustar taxas de ataque/defesa, casa e competição com regularização. Em Dixon–Coles ajustar a correção dos quatro placares baixos e restringir parâmetros que dariam massas negativas. Enumerar até limitar a cauda e derivar mercados da mesma grelha. Uma binomial cabe quando há um número conhecido de tentativas; beta-binomial se variar a taxa; binomial negativa é candidata para contagens sobredispersas. Monte Carlo é um método de inferência/simulação: simular parâmetros, escalação, clima e estados, com semente, erro Monte Carlo e comparador exato quando existir. Para ensemble começar com média convexa; depois estimar pesos não negativos em previsões out-of-fold cronológicas, com regularização. Ajustar o calibrador num bloco posterior separado e comparar com o melhor componente.

## 3. Fontes, direitos e orçamento

| Fonte | Uso | Restrição operacional |
|---|---|---|
| [OpenFootball Europe](https://github.com/openfootball/europe) / [football.json CC0](https://github.com/openfootball/football.json/blob/master/LICENSE.md) | Resultados e calendários; [Primeira Liga](https://github.com/openfootball/football.json/blob/master/2025-26/pt.1.json) | Fixar revisão e hash. Datas retrospectivas não são timestamps de publicação nem de preço. |
| [Hudl StatsBomb Open Data](https://github.com/hudl/open-data) e [termos do conjunto](https://github.com/hudl/open-data/blob/master/LICENSE.pdf) | Eventos, escalações e xG em competições selecionadas. [Socceraction](https://github.com/ML-KULeuven/socceraction) para SPADL, xT/VAEP. | Confirmar época, atribuição, armazenamento, treino e redistribuição; não assumir cobertura da Primeira Liga nem feed ao vivo. |
| [Football-Data.org](https://www.football-data.org/pricing) | Jogos, resultados e equipas | Plano anunciado com 12 competições, 10 pedidos/min e resultados com atraso. Confirmar política e endpoints. |
| [Football-Data.co.uk](https://football-data.co.uk/contact.php) | Apenas documentação, sem ingestão | O fornecedor restringe treino automatizado; **não integrar sem autorização**. [Alerta do próprio fornecedor](https://football-data.co.uk/data.php): odds Pinnacle desatualizadas desde 23/07/2025. Não é o mesmo que Football-Data.org. |
| [API-Football](https://www.api-football.com/pricing) | Piloto para contexto e escalações | 100 pedidos/dia anunciados no plano grátis, épocas limitadas; confirmar cobertura e direitos de armazenamento/exibição. |
| [The Odds API](https://the-odds-api.com/) | Snapshots autorizados daqui para a frente | Plano grátis anunciado de 500 créditos/mês, [histórico pago](https://the-odds-api.com/historical-odds-data/). A um crédito por consulta, 15 em 15 minutos consome 96/dia e esgotaria 500 em cerca de cinco dias. Agrupar por liga e janela real. |
| [Open-Meteo](https://open-meteo.com/en/pricing) | Previsão meteorológica no estádio | API alojada grátis para uso não comercial sujeito aos termos. Usar [runs de previsão](https://open-meteo.com/en/docs/previous-runs-api) emitidos antes do corte, não reanálise posterior. |
| [Match Charting Project](https://github.com/JeffSackmann/tennis_MatchChartingProject) e [Statcast](https://baseballsavant.mlb.com/csv-docs) | Investigação posterior de pontos em ténis e lançamentos | Não misturar direito de consultar com permissão de uso comercial, treino ou redistribuição; rever pacote a pacote. |
| [Opta Analyst](https://www.statsperform.com/about/opta-analyst/), [Sportradar](https://docs.sportradar.com/resources/unified-odds-feed/docs/introduction/overview), [Betfair Historical Data](https://support.developer.betfair.com/hc/en-us/articles/360002407732-What-data-is-provided-by-the-Historical-Data-service) | Referências para apresentação, latência e qualidade de feeds | Produtos e pacotes profissionais não equivalem a APIs grátis ou a métodos que o IANAL possa reproduzir. |

Understat, ClubElo e Sportmonks ficam em diligência, não em uso implícito. Registar para cada origem: direitos de armazenamento, treino e redistribuição, versão dos termos, limites, atribuição, competição/época e frequência real. Lesões, suspensões e escalações exigem canal autorizado e hora conhecida; separar confirmado, provável e desconhecido. Não deduzir disponibilidade pela ausência de notícia. Forma, tática, confrontos, xG, descanso, viagens, árbitro e clima entram por ablação, com amostra mínima e sinais pré-jogo; confrontos antigos não recebem peso especial por intuição.

## 4. Arquitetura, contratos e 50 motores

**Fontes → snapshots privados imutáveis → identidades/qualidade → features as-of → modelos → calibração → avaliação e risco → publicação autorizada.**

| Departamento | Cinco motores previstos | Saída verificável |
|---|---|---|
| Dados | Histórico, vivo, adaptadores, limpeza, verificação | Contrato mínimo: versão, hash, latência e cobertura |
| Equipas | Força, forma, casa/fora, estilo, confrontos | Features por competição e data |
| Jogadores | Desempenho, lesão, suspensão, escalação, fadiga | Cenários de disponibilidade/minutos, proveniência |
| Contexto | Meteorologia, árbitro, congestionamento, viagens, competição | Estado conhecido no corte, não após o jogo |
| Matemática | Poisson, Dixon–Coles, Elo, Bayes, Monte Carlo | Rating, grelha, intervalo e erro de truncagem/simulação |
| ML | XGBoost, LightGBM, CatBoost, rede, Transformer | Interface fit/predict, modelo versionado |
| Mercado | Recolha, movimento, margem, consenso, anomalias | Horizonte, linha, validade e preços comparáveis |
| Previsão | Ensemble, calibração, incerteza, EV, explicação | Probabilidades coerentes e motivo de abstenção |
| Risco | Exposição, Kelly simulado, correlação, drawdown, classificação | Relatórios em unidades simuladas; nenhum comando externo |
| Governação | Backtest, fuga, drift, treino candidato, promoção/rollback | Métricas versionadas e trilho da decisão |

Cada motor deve ter entrada/saída tipada, testes, métricas e falha explícita, não um bot por nome. Agentes opcionais podem resumir fontes, detetar discrepâncias e redigir explicações com evidência, mas não alteram probabilidades, não promovem modelos sozinhos, nem executam apostas. Coordenar com uma DAG simples e operações idempotentes antes de adicionar orquestradores.

Guardar jogadores/equipas/competições canónicas, partidas e mudanças de calendário, resultados versionados, odds por operador/mercado/linha/período/regras, escalações, contexto e prognósticos. Conservar event_time, published_at quando existe, observed_at e available_at; apenas dados efetivamente utilizáveis no corte podem entrar. Join por evento e chave do mercado, ordenar por available_at/observed_at/ingest_id, escolher o último com ambos os timestamps ≤ cutoff. Não substituir passado por revisão posterior. Fixar UTC e conservar fuso do estádio; distinguir T–24 h, T–60 min e ao vivo. Para preços, exigir pacote completo do mesmo operador, mesma linha e regras, idade máxima e dispersão de captura aceitáveis.

Python, Polars/Pandas, SciPy, DuckDB/Parquet, Pandera/Pytest e scikit-learn primeiro. PyMC para modelos hierárquicos com diagnósticos; Optuna apenas nos folds internos; River para experiência incremental; MLflow quando houver vários candidatos; FastAPI/PostgreSQL só para necessidade real de serviço. Manter o HTML responsivo existente: React não é pré-requisito para consumir JSON versionado.

## 5. Probabilidades, EV e risco

- Odds decimais: q = 1/odd; overround = soma(q) − 1. Normalização proporcional: p = q/soma(q). Comparar proporcional, Shin e power por mercado e horizonte com resultado observado ([Clarke et al.](https://doi.org/10.11648/j.ajss.20170506.12)). Consenso deve usar snapshots sincronizados; não extrair margem juntando os melhores preços de casas diferentes.
- EV binário líquido por unidade sem devolução: p × odd − 1. Exemplo fictício: 52% e 2,10 dão +9,2%; com 46%, −3,4%. O exemplo de 99% e 1,90 dá +88,1% na aritmética, mas num feed real é motivo para verificar fuga, mercado errado, preço ou sobreconfiança. Em push, EV = p(ganha) × (odd−1) − p(perde). Em handicap asiático e linhas fracionadas, somar os payoffs por estado, incluindo meia vitória/perda, devolução e comissões. Nada disto garante lucro.
- Registar preços e movimentos; não confundir mudança de linha com mudança de preço. Para CLV, fixar definição (por exemplo log(odd entrada / odd fecho) na mesma linha ou preço de fecho sem margem). Fecho posterior serve para avaliação, não como input a T–60. Excluir odds vencidas ou suspensas, e mostrar sem dados se o par completo não existir.
- Separar **qualidade da fonte**, **calibração histórica**, **incerteza do p** e **exposição simulada**. Intervalos por bootstrap em blocos ou posterior, não números de confiança inventados. Sinal robusto exige preço ainda válido e sensibilidade a erro no p e custos.
- [Kelly](https://doi.org/10.1002/j.1538-7305.1956.tb03809.x) binário teórico: f* = (p×odd−1)/(odd−1) quando positivo. Comparar unidades fixas e Kelly fracionado com limites **apenas num laboratório sem dinheiro**. Simular probabilidade mal estimada, exposição correlacionada, perdas e drawdown; um f teórico não é recomendação de montante.

## 6. Protocolo científico e aprendizagem

1. **Pré-registar** ligas, horizonte, mercados, features, referências, regras de liquidação e métrica primária. Depois separar blocos cronológicos de treino, ajuste, calibração e teste final selado. Folds internos para otimizar. Partidas simultâneas não se informam; revisões usam timestamp. [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) inspira a ordem; num calendário irregular, usar blocos por data/jornada em vez de assumir intervalos iguais.
2. **Comparar** frequência, Elo, Poisson e mercado sem margem no mesmo corte. Testar versões com e sem odds; não usar o próprio preço-alvo como prova de vantagem sobre ele. Avaliar universo comum e cobertura total para não parecer melhor apenas porque se abstém de casos difíceis.
3. **Medir** log loss e Brier multiclass (somatório por classe, convenção registada) como principais; curvas de fiabilidade e contagens por bin, ECE e RPS complementares, accuracy secundária. [Guo et al.](https://proceedings.mlr.press/v70/guo17a.html) justificam temperatura como candidato em redes; testar sigmoid/temperatura/isotónica conforme a amostra, nunca calibrar no mesmo teste final. [Documentação de calibração](https://scikit-learn.org/stable/modules/calibration.html).
4. **Quantificar incerteza** com diferenças emparelhadas e bootstrap por blocos de datas/jornadas; [Diebold–Mariano](https://doi.org/10.1080/07350015.1995.10524599) é alternativa sob hipóteses adequadas de dependência. Controlar procura em múltiplos mercados e hiperparâmetros. ROI simulado, CLV e drawdown só se houver preços autorizados, executáveis no horizonte, e uma simulação de custos e regras. Reportar intervalos, volume, abstensões e períodos desfavoráveis.
5. **Champion/challenger:** ingestão→validação→previsão imutável→resultado→métrica→candidato. Monitorizar drift em features, cobertura, calibração e erros por liga. Recalibrar ou treinar quando houver dados/razão, sem promoção automática pelo calendário. Comparar em sombra, exigir ganho predefinido, estabilidade e rollback documentado. [MLflow](https://mlflow.org/docs/latest/ml/model-registry/workflow/) pode gerir versões e aliases, não substituir aprovação.
6. **Testes de fuga e produção:** mudar resultados futuros não muda previsões anteriores; versões corrigidas não reescrevem as-of; hora de fecho não entra a T–60; xG/lesões/escalações têm versão disponível; dados ausentes, linhas envelhecidas e seleção duplicada falham explicitamente; gates de coerência e liquidação; reproducibilidade por hash e semente. Faltas ou sinais contraditórios: abster, não preencher zeros.

## 7. Implementação e GitHub Actions

| Fase | Entrega e condição para avançar |
|---|---|
| 1 — fundação (iniciada) | Repositório com baselines sóbrias, validação local/CI e replay autorizado. Nenhuma previsão real é publicada por este núcleo. |
| 2 — matemática | Ajustar Dixon–Coles, hierarquia e Elo por competição; validar grelha exata, cauda, mercado e coerência. |
| 3 — ML | Competição controlada entre XGBoost/CatBoost/LightGBM, ablações de contexto, calibração e logs de treino. |
| 4 — ensemble | Stacking temporal e incerteza; métricas por liga e teste selado. |
| 5 — mercado e risco | Ingestão de preços autorizados e liquidação; apenas paper, validação de preços e custos. |
| 6 — autonomia | Dados incrementais, monitorização, challenger em sombra, promoção/rollback; validação humana no primeiro lançamento real. |
| 7 — expansão | Outro desporto apenas com acesso e definições comprovadas; benchmark separado. |

Executar:

    python -m unittest discover -s tests -v
    mkdir -p local-data local-reports
    # Guardar local-data/pt.1.json a partir de uma revisão OpenFootball CC0.
    python -m intelligence --input local-data/pt.1.json --competition PT1 --season 2025-26 --test-start 2026-02-01T00:00:00+00:00 --output local-reports/replay.json

O adaptador histórico usa meia-noite da data local como corte e disponibiliza o resultado só após dois dias de calendário. É um proxy conservador para jogos da mesma data, **não prova quando o fornecedor publicou o resultado**; o JSON declara a limitação. As previsões acompanhadas de resultados existem só no replay privado/local; nunca copiar esse ficheiro para o feed público.

**Automatização.** CI offline por PR/push e configuração manual inicialmente. Com dados autorizados: ingerir por janela e quota, avaliar diariamente jogos resolvidos, recalibrar/treinar se drift confirmado ou numa revisão semanal; preservar snapshots e manifestos, backoff por limites, concorrência por fonte e rollback. [O GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) pode atrasar workflows agendados; [Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) serve ficheiros estáticos, não executa Python permanente. Para live com SLA usar trabalhador e fila próprios. Não publicar chaves, odds restritas, dados brutos ou relatório interno no Pages. Exportar só JSON autorizado com schema_version, event_id, market, cutoff, versão do modelo, probabilidades, intervalo, qualidade e motivo de abstenção. Em falha, manter última versão válida marcada como desatualizada.

**Projetos para adoção seletiva:** [XGBoost](https://github.com/dmlc/xgboost), [LightGBM](https://github.com/lightgbm-org/LightGBM), [CatBoost](https://github.com/catboost/catboost), [Optuna](https://github.com/optuna/optuna), [River](https://github.com/online-ml/river), [PyMC](https://github.com/pymc-devs/pymc), [DuckDB](https://github.com/duckdb/duckdb), [MLflow](https://github.com/mlflow/mlflow), [Socceraction](https://github.com/ML-KULeuven/socceraction). Verificar licença do código, dos pesos e dos dados separadamente.
