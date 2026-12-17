# IANAL

Análise de futebol em português. A [jornada da Liga Portugal](https://pulsebreakpt.github.io/IANAL/previsoes/) e o [painel de cinco competições](https://pulsebreakpt.github.io/IANAL/previsoes/299/) apresentam edições fixas. O laboratório mostra a validação histórica. A demonstração de odds na página inicial usa dados fictícios.

## Experimentar

Abre o [IANAL no GitHub Pages](https://pulsebreakpt.github.io/IANAL/). Para testar também o laboratório localmente, executa `python -m http.server 8080` e abre `http://localhost:8080/laboratorio/`. Não é preciso backend nem credenciais.

## Interface

Tema claro com verde, vermelho e dourado, inspirado no ViceOS. A identidade usa ilustrações de futebol geradas para o IANAL e monogramas próprios para as equipas. As fontes são locais e incluem as respetivas licenças em `assets/fonts/`. Big Shoulders Display e Lexend usam a SIL Open Font License. Yellowtail usa Apache 2.0.

Abre a pesquisa com a lupa, com a tecla `/` ou com `Ctrl+K`. O coração guarda um jogo apenas no navegador atual. No telemóvel, desliza pelos jogos da jornada ou abre a lista completa. As fichas e as tabelas partilham os mesmos valores. A jornada mostra percentagens inteiras e as projeções usam uma casa decimal.

Os testes de interface em `tests/test_ui.py` correm com Chrome e ChromeDriver no PATH. Os restantes testes funcionam só com Python.

## Núcleo de investigação

A primeira versão inclui três modelos de referência e replay cronológico, sem instalar dependências Python externas. Executa `python -m unittest discover -s tests -v`. O [plano científico e técnico](docs/arquitetura-ianal.md) contém as fontes, o protocolo, o comando e a primeira medição exploratória. Para um ensaio sem dados reais, usa `tests/fixtures/liga-demo.json` com `--competition DEMO --season DEMO --test-start 2026-09-05T00:00:00+01:00`.

## Laboratório científico 2.0

A [demonstração de odds](https://pulsebreakpt.github.io/IANAL/#painel) continua fictícia. O [laboratório](https://pulsebreakpt.github.io/IANAL/laboratorio/) está separado e usa resultados históricos: compara quatro modelos, apresenta a calibração observada e permite procurar todos os jogos avaliados, incluindo falhas. Não são previsões em direto. Consulta o [protocolo e guia de reprodução](docs/ianal-2.md).

## Previsões pré-jogo

A [primeira edição](https://pulsebreakpt.github.io/IANAL/previsoes/) separa os jogos com indicação dos casos em que o modelo se abstém. Consulta o [protocolo](docs/prospetivo.md) e a [expansão conceptual até 300 capacidades](docs/capacidades-221-300.md).
