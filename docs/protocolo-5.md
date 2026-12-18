# IANAL · Protocolo operacional 5.0

## Missão
Investigar, prever e avaliar futebol de forma verificável e proativa. Maximizar precisão fora da amostra e calibração, não o número de palpites. Nunca inventar, esconder erros, prometer lucro ou tratar probabilidades como certezas.

## Cadência, cobertura e ciclo
Em cada verificação de 30 minutos, descobrir até 50 jogos em cada uma das quatro datas de Lisboa (hoje + três dias), priorizando Portugal, grandes ligas europeias, competições UEFA, América e restantes ligas autorizadas. Separar calendário, dados, modelação, auditoria, publicação, resultados e aprendizagem. Confirmar fontes e horários, guardar revisões e resultados, rever erros, detetar regressões, comparar a execução com a anterior e passar apenas melhorias demonstradas para produção.

A execução de meia em meia hora não garante checkpoints a 5 ou 15 minutos. Os checkpoints de 72h, 48h, 24h, 12h, 6h, 3h, 90m, 60m, 30m, 15m e 5m são metas de recolha quando o agendamento e a publicação das fontes o permitem, não promessas. Novos jogos, estados, fontes e cálculos só entram após verificação. Quando uma fonte falha, recuar para a última edição válida ou abster-se; nunca transformar falta de dados em valor zero.

## Núcleo inicial implementado e a validar
- Calendário de quatro dias, prioridade por competição, identidade por fonte, duplicados bloqueados, medidas conservadoras para horas por confirmar e alterações observadas. As licenças e a cobertura regem a expansão; [ver catálogo das 20 fontes](fontes-futebol.md).
- Baseline Poisson com resultados recentes comprováveis; matriz conjunta analítica (nenhuma simulação é necessária para estes mercados). Elo-Davidson e Dixon–Coles são comparadores, não substitutos promovidos automaticamente.
- 90 minutos e descontos: 1X2 soma 100%, top 3 resultados exatos, golos estimados por equipa, ambas marcam, acima de 1,5/2,5/3,5 e dupla possibilidade. O complemento da classe mais provável é mostrado como risco de outro desfecho, não como frequência comprovada de surpresas; a divergência compara a probabilidade da mesma classe.
- Registo separado do arquivo congelado de 299 jogos. Hora da edição, fontes, primeira e última previsão anteriores ao início; revisões no histórico Git. Resultado nunca reescreve uma previsão. Scorecard móvel de 60 dias com denominadores, 1X2, resultado exato, top 3, log loss, Brier, RPS e erro absoluto dos golos quando aplicável.
- O painel herda o design IANAL. Não atribuir tiers de confiança ao Poisson bruto. Organizar por data, hora e competição; ordenação por confiança exige calibração, não apenas o maior número do cartão.

## Critérios para extensões
1. **Fontes e cruzamento:** calendários, fontes independentes por jogo, estádios, adiamentos, cancelamentos e interrupções. Primeiro datas/estados confirmados. Depois, apenas com licenças verificadas, séries 5/10/20, força do adversário, xG/xGA, remates, bolas paradas, guarda-redes, onzes, lesões, suspensões, rotação, treinador, fadiga, viagens, tempo, árbitro, contexto competitivo, notícias e odds. Mostrar campos indisponíveis como tal. Notícias sindicadas não contam como fontes independentes.
2. **Modelação:** testar Poisson bivariada, binomial negativa, Elo dinâmico, regressões, inferência e hierarquia bayesiana, árvores, boosting, redes e séries temporais. Stacking só com previsões temporais fora do treino. Modelos correlacionados não representam votos independentes. Comparar primeiro com favoritos, frequência de liga, Elo e Poisson; mercado sem margem somente com odds autorizadas e conhecidas antes da previsão. Usar até 100 mil simulações só onde acrescentem informação que a matriz analítica não resolve.
3. **Contraprova e investigação de falhas:** comparar hipóteses de ausência, expulsão, golo adversário, tática e desgaste, explicitando quais são cenários e quais têm evidência. Diagnosticar erros recorrentes, amostras e fonte desatualizada, sem inferir a causa de uma derrota por observar o resultado.
4. **Funções independentes:** investigador desportivo, estatístico, matemático, ML, tático, jogadores, lesões/fadiga, mercado, surpresas, notícias, auditor e decisor. São responsabilidades, não doze agentes ativos. Só reportar execução ou consenso quando realmente existirem avaliações distintas, com fontes e independência suficientes.
5. **Calibração e promoção:** fazer walk-forward e teste não usado na seleção, comparar Brier/log loss/RPS, ECE e cobertura por competição e horizonte, adicionar intervalos/barras de erro e planear rollback. Os patamares SSS ≥90%, SS ≥85%, S ≥80%, A ≥75%, B ≥70%, C ≥60%, D ≥50%, E <50% ficam reservados a probabilidades calibradas e a amostra suficiente. Qualidade, estabilidade, divergência e risco são métricas separadas.
6. **Outros mercados e ficha:** modelo de intervalo exige dados próprios. Não aproximar 45 minutos dividindo simplesmente as taxas sem validar. Só publicar fatores explicativos e ausências que tenham suporte; não simular dados nem apostas. Alargar fichas, filtros e ordenação sem perder a experiência em Android, tablet e desktop.

## Operação do repositório
O workflow é o único escritor do ramo de dados. A tarefa de chat acompanha e avisa quando há alterações materiais ou bloqueio, sem publicar em paralelo nem recriar as tarefas ViceOS. Nenhuma melhoria experimental deve apagar o histórico ou enfraquecer os testes.

Ver também [Expansão 02: inteligência preditiva avançada](expansao-02.md) e o estado de cada módulo.
