# IANAL 2.0 — Laboratório científico

## O que já funciona

- [Laboratório público](https://pulsebreakpt.github.io/IANAL/laboratorio/): quatro modelos, 1X2 e, para os modelos de golos, Mais de 2,5 e Ambas marcam. Calibração observada por intervalos, opções por modelo, arquivo pesquisável de 121 jogos e filtro de falhas (a classe 1X2 mais provável não coincide com o resultado; empates entre probabilidades usam a ordem casa, empate, fora e são assinalados).
- Dixon–Coles: Poisson de ataque/defesa, vantagem da casa, ajuste dos quatro resultados baixos, penalização L2, decaimento com meia-vida de 180 dias e treino semanal determinístico. Os valores fixos são escolhas de engenharia; não foram otimizados para o período publicado. Equipas sem histórico recebem efeitos neutros. Ver [artigo original](https://doi.org/10.1111/1467-9876.00065).
- Arquivo de estimativas com SHA‑256 encadeado: resultado e estimativa são mantidos em campos distintos. Não é um registo de previsões publicadas em tempo real. Um hash só é uma referência de integridade se for guardado numa versão conhecida; não impede a regeneração do histórico.
- Comparação emparelhada Dixon–Coles menos Poisson com 1.000 reamostragens de semanas, semente 2601. O intervalo percentil é exploratório: há apenas 15 blocos, e reamostrar semanas não elimina dependências entre semanas. Mede a variação da diferença de log loss, não a incerteza de cada previsão.

## Protocolo de dados

Fonte: [OpenFootball / football.json](https://github.com/openfootball/football.json), CC0, revisão fixa. Não usa ou redistribui conteúdo dos concorrentes. Só avalia jogos com resultado FT; partidas sem resultado na revisão estão fora e são contabilizadas no painel. As partidas são ordenadas por data local aproximada, não pela hora real. Um resultado só entra no treino se a sua disponibilidade aproximada (meia-noite local dois dias depois) for estritamente anterior ao corte; não é a disponibilidade histórica verificada. O modelo Dixon–Coles é congelado para o resto da semana ISO após o primeiro corte dessa semana; as referências são atualizadas em cada corte. O período começa a 1 de fevereiro de 2026 UTC. Inclui mais uma época de aprendizagem do que o ensaio da primeira versão; os números não são diretamente comparáveis entre versões. Não foram efetuadas apostas.

## Reprodução local

```bash
revision=254520874b77d916d77ce64888e7889963b4efc6
for season in 2024-25 2025-26; do
  curl -fsSLo "pt-${season}.json" \
    "https://raw.githubusercontent.com/openfootball/football.json/${revision}/${season}/pt.1.json"
done
python -m intelligence.lab --season-2024 pt-2024-25.json --season-2025 pt-2025-26.json \
  --output /tmp/ianal-lab.json
cmp /tmp/ianal-lab.json data/lab-pt.json
python -m unittest discover -s tests -v
python -m http.server 8080
```

O gerador rejeita ficheiros cuja soma SHA‑256 não corresponde à revisão declarada. O Pages serve apenas o resultado estático. O CI não precisa de dados externos nem de credenciais.

## Decisão de modelo e próximos limites

Dixon–Coles tem o melhor acerto 1X2 nesta amostra, mas o Poisson independente tem melhor log loss e Brier 1X2. A diferença emparelhada de log loss é aproximadamente +0,0064, com intervalo de −0,0179 a +0,0310. Não promover Dixon–Coles; os dados já tinham sido usados como avaliação exploratória na primeira versão, não podem servir de teste final independente. Os intervalos de calibração do painel medem calibração observada; não alteram probabilidades.

| Área 2.0 | Estado e critério para avançar |
|---|---|
| Matemática/Temporal | Dixon–Coles, Poisson, Elo e decaimento operacionais. Bivariados, hierárquicos, cartões/cantos e efeitos de transição ficam para quando houver dados por modalidade. |
| Validação | Replay, Brier, log loss, calibração por faixas e bootstrap semanal operacionais. Próximo: janelas de treino/calibração/teste independentes, ablações pré-registadas, ML em modo challenger, estabilidade por época e liga. |
| Mercado | Método proporcional e cálculo EV unitário para demonstração; sem odds reais de abertura/fecho. Exigir histórico com hora, licença e mercado comparável antes de avaliar contra odds. |
| Governação | Revisão e hashes dos ficheiros de origem, corte temporal simulado e integridade de estimativas operacionais. Próximo: ingestão autorizada com horas de primeira observação e publicação a tempo, armazenamento append-only e auditoria de correções. |
| Experiência | Demonstração, arena, calibração, arquivo e fontes disponíveis. Calendário futuro, centro em direto, simuladores de competição, jogadores e comparador de equipas não estão publicados. |
| Explicabilidade | Comparação direta de modelos e resultados; sem SHAP/contrafactuais. Adiar até existir modelo validado que os justifique. |
| Operação | Testes no GitHub Actions e publicação estática; sem treino ou recolha contínuos. |

O catálogo de 100 motores e 21 páginas é um objetivo de projeto, não uma contagem de funcionalidades disponíveis. A classificação «SSS» não foi atribuída.
