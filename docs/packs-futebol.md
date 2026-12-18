# Packs de futebol: integração, laboratório e fontes vetadas

As bibliotecas não conferem direitos nos dados de terceiros. O publicador de previsões continua independente; este laboratório lê ficheiros locais e não altera as probabilidades, arquivos congelados ou horários de produção.

## Laboratório de eventos históricos

- **[Wyscout / Pappalardo et al.](https://www.nature.com/articles/s41597-019-0247-7)**, CC BY 4.0: após extrair o JSON autorizado da [coleção original](https://doi.org/10.6084/m9.figshare.c.4415000.v5), usar `python -m intelligence.event_packs wyscout events_England.json --output auditoria.json`. Conta eventos por família e cria uma grelha 4×4 das origens dos eventos de remate (família 10, não inclui automaticamente todas as tentativas de bola parada). Não é xG nem xT.
- **[SkillCorner](https://github.com/SkillCorner/opendata)**, MIT: usar `python -m intelligence.event_packs skillcorner 1874553_phases_of_play.csv --output auditoria.json`. Valida chaves e fases, resume classes e soma a duração das linhas sem as interpretar como posse exclusiva. [Relatório reproduzível da amostra 1874553](../research/skillcorner-phase-1874553.json), 423 fases. [CSV original, revisão fixa](https://github.com/SkillCorner/opendata/blob/4340d274572876239c154c90bc507a9b3250a656/data/matches/1874553/1874553_phases_of_play.csv); a cópia do CSV não é republicada pelo IANAL.
- **[StatsBomb](https://github.com/hudl/open-data)**: não copiar eventos, onzes ou logótipos para o site por omissão. O repositório documenta termos próprios e atribuição para análises. Validar o uso específico antes de uma integração pública.
- **[Kloppy](https://github.com/PySport/kloppy)** e **[socceraction](https://github.com/ML-KULeuven/socceraction)**: candidatos a normalizar mais fornecedores e a experimentar xT/VAEP. Avaliar com dados permitidos e posteriores ao treino; nenhuma métrica desta experiência entra nas previsões atuais.
- **[d3-soccer](https://github.com/probberechts/d3-soccer)** e **[mplsoccer](https://github.com/andrewRowlinson/mplsoccer)**: representar unicamente partidas com coordenadas autorizadas e indicar a amostra. Não colocar mapas genéricos nas fichas como se fossem observados. **[Observable Plot](https://github.com/observablehq/plot)** é candidato para visualizações adicionais; o laboratório já tem gráficos e análise de calibração.

## Aprovação de fontes, modelos e componentes

- Os repositórios Football.TXT do OpenFootball são fontes candidatas CC0. Para admissão, verificar calendário, última partida concluída, duplicação, associação de equipas e prova de que a informação existia antes do início. Uma reconstrução diária de ficheiros não significa que os resultados internos estejam atualizados.
- **[Open Matchday](https://github.com/oladeeayo/open-matchday)** e agregadores de odds/mercados não entram automaticamente. Respeitar termos do pack e dos fornecedores, inclusive restrições comerciais, de automação e de treino.
- **[penaltyblog](https://github.com/martineastwood/penaltyblog)** e **[footBayes](https://cran.r-project.org/web/packages/footBayes/)**: não importar scrapers nem introduzir dependências para produção. Poisson bivariado, modelos hierárquicos e calibração só substituem a referência se melhorarem em dados temporais independentes; comparar perda logarítmica, Brier, cobertura e calibração.
- **[Pandera](https://github.com/unionai-oss/pandera)**, **[Hypothesis](https://github.com/HypothesisWorks/hypothesis)**, **[Playwright](https://github.com/microsoft/playwright)** e **[axe-core](https://github.com/dequelabs/axe-core)**: candidatos para ampliar validações. Não substituir nem replicar a suíte Chrome só para aumentar dependências. Os testes novos desta entrega usam a suíte já instalada no repositório.
- **[Lucide](https://github.com/lucide-icons/lucide/blob/main/LICENSE)**: usar apenas ícones que faltem; a biblioteca não é motivo para redesenhar. A licença de um catálogo de logótipos não abrange necessariamente os escudos dos clubes. Não copiar packs de escudos indiscriminadamente.
- Estrelas medem interesse, não atualidade, direitos, qualidade dos dados ou qualidade preditiva. O ranking abaixo é uma seleção de repositórios verificados, a 18-12-2026; não é um ranking global de todo o GitHub.

| Repositório | Estrelas | Uso sugerido |
|---|---:|---|
| [roboflow/sports](https://github.com/roboflow/sports) | 5 552 | Visão computacional em investigação com vídeo licenciado; não é fonte de resultados. |
| [hudl/open-data](https://github.com/hudl/open-data) | 3 894 | Eventos e onzes históricos, sob termos próprios. |
| [google-research/football](https://github.com/google-research/football) | 3 673 | Simulador arquivado; não fornece jogos reais, nem valida previsões. |
| [eddwebster/football_analytics](https://github.com/eddwebster/football_analytics) | 2 894 | Ideias e recursos; não importar código ou dados sem confirmar direitos individuais. |
| [probberechts/soccerdata](https://github.com/probberechts/soccerdata) | 2 159 | Referência de adaptadores/cache; licenças diferentes em cada fornecedor. |
| [openfootball/football.json](https://github.com/openfootball/football.json) | 1 089 | Calendários e históricos CC0; verificar frescura por liga. |
| [ML-KULeuven/socceraction](https://github.com/ML-KULeuven/socceraction) | 836 | SPADL, xT e VAEP com eventos autorizados. |
| [PySport/kloppy](https://github.com/PySport/kloppy) | 579 | Unificação de eventos e tracking; software BSD-3-Clause. |
| [andrewRowlinson/mplsoccer](https://github.com/andrewRowlinson/mplsoccer) | 563 | Visualizações táticas, MIT. |
| [martineastwood/penaltyblog](https://github.com/martineastwood/penaltyblog) | 261 | Modelos concorrentes, MIT; sem ativar scrapers. |
| [openfootball/clubs](https://github.com/openfootball/clubs) | 70 | Identidade de clubes e variantes, CC0; prioridade operacional apesar do menor número de estrelas. |
