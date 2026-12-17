# IANAL 5.0 · Extensão de 220 para 300 capacidades

Estas 80 propostas incluem as 50 ideias pedidas na versão anterior. São incrementos para o catálogo conceptual, não 80 serviços independentes nem alegações de novidade universal. A implementação usa os mesmos pipelines, evitando criar motores duplicados. A última coluna define o teste que separa uma ideia de uma funcionalidade. Todos os itens abaixo continuam por implementar, salvo quando o código e o relatório de versão indicarem explicitamente o contrário.

| ID | Capacidade | Prova de utilidade |
|---:|---|---|
| 221 | Verificador de fuso e mudança da hora | Casos reais de hora repetida e hora inexistente passam sem deslocar o jogo. |
| 222 | Estabilidade do ID face a adiamentos | Adiar uma partida preserva a identidade e invalida a edição anterior sem perder histórico. |
| 223 | Vigência de nomes e identidades | Um nome histórico resolve para o clube certo na data relevante. |
| 224 | Registo oficial de campo neutro | Um jogo em estádio neutro não recebe automaticamente vantagem caseira. |
| 225 | Verificação de jogo anulado ou abandonado | Não pontua resultados retirados, parciais ou por concluir. |
| 226 | Exclusão de sanções administrativas | Um resultado administrativo é separado dos golos efetivamente marcados. |
| 227 | Reconstrução de alterações retroativas | Uma correção de fornecedor não altera o que se sabia na data original. |
| 228 | Disponibilidade por campo | Distingue a hora em que surgiram data, resultado, onze e estatísticas. |
| 229 | Idempotência de notificações | Reentrega do mesmo evento produz uma única revisão. |
| 230 | Adiamentos com mapeamento um-para-um | Partida repetida por erro de fonte não é confundida com um replay oficial. |
| 231 | Testes de contrato com gravações | Alterações de esquema disparam falhas com exemplos reproduzíveis. |
| 232 | Identificação de fontes que reciclam a mesma recolha | Três espelhos do mesmo feed não contam como três confirmações. |
| 233 | Inventário de retenção e redistribuição | Teste bloqueia exportações de campos cuja licença não as permite. |
| 234 | Assinatura dos manifestos de distribuição | Verificação avisa se o manifesto publicado não corresponder ao artefacto. |
| 235 | Prova de continuidade das versões | Uma edição não pode substituir silenciosamente uma previsão anterior. |
| 236 | Índice de versões por partida | Consultar um jogo mostra quais as edições anteriores e o motivo da revisão. |
| 237 | Depósito independente de previsões | Um terceiro pode provar a existência da edição antes do início. |
| 238 | Tempo de vida por feature | Uma informação expirada não é tratada como observação atual. |
| 239 | Filas por proximidade do apito | A atualização prioritária cumpre o prazo mais curto sem duplicar recolha. |
| 240 | Limite de alterações por edição | Alterações inesperadas em lote bloqueiam a publicação até diagnóstico. |
| 241 | Atribuição do erro por horizonte | Avalia 2 horas, 1 dia e 1 semana em conjuntos comparáveis. |
| 242 | Calibração por diferença esperada | Valida separadamente jogos equilibrados e candidatos a favoritos fortes. |
| 243 | Penalização por excesso de certezas | Mede um subconjunto de erros em que o modelo atribuiu baixa probabilidade ao resultado real. |
| 244 | Análise de correlações entre erros de equipas | Deteta previsões coletivamente erradas que o erro global oculta. |
| 245 | Curvas de aprendizagem por liga | Testa se mais épocas melhoram ou degradam o modelo ao controlar o período de teste. |
| 246 | Limite do valor do erro residual | Compara se métodos mais complexos explicam previsivelmente os erros do modelo simples. |
| 247 | Cobertura por casa, empate e fora | Revela se a regra de seleção elimina sistematicamente empates. |
| 248 | Separação de confiabilidade e discriminação | Decompõe o Brier em componentes explicáveis por competição. |
| 249 | Perda máxima por jornada | Relata os piores períodos além da média global. |
| 250 | Sensibilidade à unidade de reamostragem | Compara bootstrap de jornadas, semanas e blocos maiores. |
| 251 | Score energético para resultados conjuntos | Avalia a previsão simultânea de golos da casa e de fora. |
| 252 | Teste PIT aleatorizado para contagens | Verifica dispersão prevista quando os golos são discretos. |
| 253 | Cobertura condicionada ao nível competitivo | Mede diferenças entre equipas estreantes e equipas com histórico amplo. |
| 254 | Calibração por época do calendário | Compara início de época, inverno e fim, sem escolher o período depois. |
| 255 | Taxa de reversão do favorito por revisão | Mede o custo e benefício de rever previsões pré-jogo. |
| 256 | Comparação com baseline de vantagem caseira fixa | Mede valor acrescentado sem depender de fornecedores de mercado. |
| 257 | Benchmark de aleatoriedade por blocos | Verifica se ganhos excedem a variação produzida por permutações válidas. |
| 258 | Registo de decisões estatísticas antes de testes | Guarda hipótese, efeito mínimo, população e política de paragem antes do ensaio. |
| 259 | Teste de equivalência de modelo mais barato | Aceita a versão rápida só se a deterioração ficar dentro de margem pré-definida. |
| 260 | Auditoria de subgrupos pequenos | Agrupa ou oculta rankings sem suporte em vez de mostrar extremos por ruído. |
| 261 | Correção de dependência entre duas voltas | Testa quanto do ganho provém de repetir adversários semelhantes no treino. |
| 262 | Balanço de jogadores com minutos incertos | Distingue jogadores em dúvida de ausências confirmadas, propagando cenários. |
| 263 | Compatibilidade de posições substitutas | Uma ausência conta de forma diferente quando a equipa tem substituto natural. |
| 264 | Medição do retorno após pausa de seleções | Compara descanso real com simplesmente dias sem clube. |
| 265 | Cartões acumulados com regras da competição | Calcula elegibilidade sem misturar limiares ou transferir suspensões indevidamente. |
| 266 | Penalização estatística de jogos com prorrogação recente | Separa 120 de 90 minutos ao estimar recuperação. |
| 267 | Continuidade do onze por pares centrais | Testa se a estabilidade específica da dupla defensiva acrescenta valor além da rotação global. |
| 268 | Normalização de posses interrompidas | Distingue velocidade real de jogo da frequência de interrupções. |
| 269 | Baseline de cartões por posição e função | Evita atribuir automaticamente risco ofensivo igual ao defensivo. |
| 270 | União segura de perfis de atletas homónimos | Exige confirmação por clube, época e outra chave antes de fundir registos. |
| 271 | Indicador de equipa em estádio de empréstimo | Identifica deslocamento temporário, distinto de jogos neutros formais. |
| 272 | Variação da distância pelo itinerário | Mede sensibilidade ao modo de deslocação quando existe evidência, sem inferir rotas pessoais. |
| 273 | Recortes regulamentares por época | Testa se mudanças de regras impedem comparar diretamente épocas antigas. |
| 274 | Efeito diferencial de jogo duplo eliminatório | Distingue incentivos da segunda mão do jogo único em campo neutro. |
| 275 | Verificação de contexto de desempate | Separação de 90 minutos, prolongamento e penáltis em todos os resultados. |
| 276 | Orçamento de incerteza por fonte | Identifica o contributo da discordância entre fornecedores independentemente da divergência entre modelos. |
| 277 | Desempenho em jogos alterados à última hora | Audita a degradação específica causada por alterações confirmadas ao calendário. |
| 278 | Verificador de pontos e golos agregados | Confronta a soma do histórico com a classificação publicada antes do treino. |
| 279 | Cobertura de primeiras épocas pós-promoção | Testa como melhorar a fase em que ainda há pouca informação de uma equipa na nova divisão. |
| 280 | Teste de extremos de disponibilidade de dados | Simula feeds parcial e totalmente indisponíveis e exige abstenção apropriada. |
| 281 | Explicações acessíveis em linguagem simples | Teste com leitores comprova que entendem probabilidade vs. confiança. |
| 282 | Diferenças legíveis entre revisões | A interface mostra o que mudou em valores, fontes e datas sem depender de cor. |
| 283 | Navegação por versão fixada | O link partilhado reabre a edição correta, não a previsão atual do jogo. |
| 284 | Alertas apenas por alteração material | Notifica apenas mudanças acima do limiar registado, sem repetir o mesmo acontecimento. |
| 285 | Separação de agenda e hora ainda provisória | O utilizador distingue data genérica de hora confirmada por texto, não por cor. |
| 286 | Exportação de evidência por jogo | Produz um relatório com apenas as fontes e métricas verificadas para o jogo selecionado. |
| 287 | Pausa automática de liga por qualidade de feed | Uma liga indisponível não derruba as restantes e não deixa probabilidades antigas mascaradas de novas. |
| 288 | Catálogo de artefactos com validade | Distingue treino, candidato, edição pública e arquivo expirado. |
| 289 | Decisão de retirada com rasto público | Uma edição inválida é marcada como retirada em vez de desaparecer. |
| 290 | Relatório de reconstituição numa máquina limpa | Reproduz métricas declaradas a partir de dependências fixadas com tolerância documentada. |
| 291 | Alerta de coerência entre interface e artefacto | Teste compara percentagens exibidas com o JSON e a regra de arredondamento. |
| 292 | Testes metamórficos de troca de etiquetas | Renomear consistentemente IDs não altera probabilidades. |
| 293 | Testes de simetria em campo neutro | Trocar equipas em encontro declarado neutro troca a massa de vitória sem alterar empate. |
| 294 | Prova de conservação de massa numérica | Bloqueia NaN, probabilidades negativas e deltas acima da tolerância. |
| 295 | Inventário de zero vs. ausente | Um zero observado nunca é transformado em «sem dados», nem o inverso. |
| 296 | Observabilidade da adaptação a nomes novos | Quando aumenta o número de equipas desconhecidas, o painel mostra a redução da cobertura. |
| 297 | Verificação cruzada de versões das regras de abstenção | Uma melhoria aparente não pode resultar de trocar a regra a meio do período. |
| 298 | Comparação entre cobertura solicitada e verificável | Mostra quantos calendários passaram os critérios e por que ficaram outros de fora. |
| 299 | Reavaliação de resultados após homologação | Corrige indicadores de avaliação sem mudar a previsão original. |
| 300 | Plano de desativação segura por componente | Retira um motor experimental com teste de que as referências e o arquivo permanecem acessíveis. |

**Ordem sugerida:** integridade temporal (221–240), avaliação e testes prospetivos (241–260), gates de dados (278–280 e 291–300); só depois enriquecer modelos com informação contextual autorizada.
